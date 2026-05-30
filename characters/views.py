import json
import requests
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import StreamingHttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.core.files.storage import default_storage
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from .models import Character, CharacterChat, CharacterMessage

OLLAMA_BASE = "http://127.0.0.1:11434"


def index(request):
    characters = Character.objects.filter(is_public=True)
    if request.user.is_authenticated:
        characters = characters | Character.objects.filter(user=request.user)
    characters = characters.distinct()
    return render(request, 'characters/index.html', {'characters': characters})


def character_detail(request, character_id):
    character = get_object_or_404(Character, id=character_id)
    return render(request, 'characters/chat.html', {'character': character})


@login_required
def my_characters(request):
    characters = Character.objects.filter(user=request.user)
    return render(request, 'characters/my_characters.html', {'characters': characters})


@login_required
def create_character(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        greeting = request.POST.get('greeting', 'Hello!')
        system_prompt = request.POST.get('system_prompt')
        model_name = request.POST.get('model_name', 'llama2')
        is_public = request.POST.get('is_public') == 'on'

        character = Character.objects.create(
            user=request.user,
            name=name,
            greeting=greeting,
            system_prompt=system_prompt,
            model_name=model_name,
            is_public=is_public
        )
        if 'avatar' in request.FILES:
            character.avatar = request.FILES['avatar']
            character.save()
        if 'background_image' in request.FILES:
            character.background_image = request.FILES['background_image']
            character.save()
        return redirect('characters:character_detail', character_id=character.id)

    # Fetch available models for dropdown
    models = []
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=2)
        models = [m['name'] for m in r.json().get('models', [])]
    except Exception:
        pass
    return render(request, 'characters/create_character.html', {'models': models})


@login_required
def edit_character(request, character_id):
    character = get_object_or_404(Character, id=character_id, user=request.user)
    if request.method == 'POST':
        character.name = request.POST.get('name')
        character.greeting = request.POST.get('greeting', 'Hello!')
        character.system_prompt = request.POST.get('system_prompt')
        character.model_name = request.POST.get('model_name', 'llama2')
        character.is_public = request.POST.get('is_public') == 'on'
        if 'avatar' in request.FILES:
            if character.avatar:
                character.avatar.delete()
            character.avatar = request.FILES['avatar']
        character.save()
        return redirect('characters:character_detail', character_id=character.id)

    models = []
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=2)
        models = [m['name'] for m in r.json().get('models', [])]
    except Exception:
        pass
    return render(request, 'characters/edit_character.html', {'character': character, 'models': models})


@login_required
def delete_character(request, character_id):
    character = get_object_or_404(Character, id=character_id, user=request.user)
    if request.method == 'POST':
        character.delete()
        return redirect('characters:my_characters')
    return render(request, 'characters/delete_character.html', {'character': character})


@login_required
def settings(request):
    if request.method == 'POST':
        # Update display name
        display_name = request.POST.get('display_name')
        if display_name:
            request.user.display_name = display_name
            request.user.save()

        # Avatar upload
        if 'avatar' in request.FILES:
            if request.user.avatar:
                request.user.avatar.delete()
            request.user.avatar = request.FILES['avatar']
            request.user.save()

        # Password change
        if request.POST.get('password1') and request.POST.get('password2'):
            form = PasswordChangeForm(request.user, request.POST)
            if form.is_valid():
                user = form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Password changed successfully.')

        # Default model (store in session)
        default_model = request.POST.get('default_model')
        if default_model:
            request.session['default_chat_model'] = default_model

        messages.success(request, 'Settings updated.')
        return redirect('characters:settings')

    models = []
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=2)
        models = [m['name'] for m in r.json().get('models', [])]
    except Exception:
        pass

    return render(request, 'characters/settings.html', {
        'models': models,
        'default_model': request.session.get('default_chat_model', 'llama2')
    })


# ==================== API ENDPOINTS ====================

@login_required
# def character_chat_api(request, character_id, chat_id=None):
#     character = get_object_or_404(Character, id=character_id)
#     if chat_id:
#         chat = get_object_or_404(CharacterChat, id=chat_id, character=character, user=request.user)
#     else:
#         chat = CharacterChat.objects.create(user=request.user, character=character, title=f"Chat with {character.name}")
#     messages = chat.messages.all()
#     msg_list = [{'role': m.role, 'content': m.content} for m in messages]
#     return JsonResponse({
#         'chat_id': chat.id,
#         'messages': msg_list,
#         'character': {
#             'name': character.name,
#             'greeting': character.greeting,
#             'avatar': character.avatar.url if character.avatar else None,
#             'system_prompt': character.system_prompt,
#             'model_name': character.model_name
#         }
#     })


@login_required
@csrf_exempt
@require_POST
def character_chat_stream(request, character_id):
    character = get_object_or_404(Character, id=character_id)
    data = json.loads(request.body)
    chat_id = data.get('chat_id')
    user_message = data.get('message')

    if chat_id:
        chat = get_object_or_404(CharacterChat, id=chat_id, character=character, user=request.user)
    else:
        chat = CharacterChat.objects.create(user=request.user, character=character, title=f"Chat with {character.name}")

    # Save user message
    CharacterMessage.objects.create(chat=chat, role='user', content=user_message)

    # Build conversation history
    history = list(chat.messages.values('role', 'content'))
    messages_for_ollama = [
        {'role': 'system', 'content': character.system_prompt},
        {'role': 'assistant', 'content': character.greeting}
    ]
    messages_for_ollama.extend(history)

    # Model options
    options = {
        'temperature': 0.8,
        'top_p': 0.9,
        'repeat_penalty': 1.1,
    }
    payload = {
        'model': character.model_name,
        'messages': messages_for_ollama,
        'stream': True,
        'options': options
    }

    def generate():
        full_response = ''
        r = requests.post(f"{OLLAMA_BASE}/api/chat", json=payload, stream=True)
        for chunk in r.iter_lines():
            if chunk:
                try:
                    data_chunk = json.loads(chunk)
                    if 'message' in data_chunk and 'content' in data_chunk['message']:
                        content_piece = data_chunk['message']['content']
                        full_response += content_piece
                        yield json.dumps({'content': content_piece}) + '\n'
                except:
                    yield chunk + b'\n'
        # Save full assistant message
        CharacterMessage.objects.create(chat=chat, role='assistant', content=full_response)

    return StreamingHttpResponse(generate(), content_type='application/x-ndjson')


@login_required
def list_ollama_models(request):
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=2)
        data = r.json()
        models = [m['name'] for m in data.get('models', [])]
        return JsonResponse({'models': models})
    except Exception as e:
        return JsonResponse({'models': [], 'error': str(e)})


@login_required
@csrf_exempt
@require_POST
def unload_ollama_model(request):
    data = json.loads(request.body)
    model = data.get('model')
    if not model:
        return JsonResponse({'error': 'model required'}, status=400)
    try:
        requests.post(f"{OLLAMA_BASE}/api/generate", json={
            "model": model,
            "keep_alive": 0,
            "prompt": ""
        }, timeout=2)
        return JsonResponse({'status': 'unloaded'})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def character_chat_api(request, character_id, chat_id=None):
    character = get_object_or_404(Character, id=character_id)
    if chat_id:
        chat = get_object_or_404(CharacterChat, id=chat_id, character=character, user=request.user)
    else:
        # Get the most recent chat for this character, or create one if none exists
        chat = CharacterChat.objects.filter(character=character, user=request.user).order_by('-created_at').first()
        if not chat:
            chat = CharacterChat.objects.create(user=request.user, character=character, title=f"Chat with {character.name}")
    messages = chat.messages.all()
    msg_list = [{'role': m.role, 'content': m.content} for m in messages]
    return JsonResponse({
        'chat_id': chat.id,
        'messages': msg_list,
        'character': {
            'name': character.name,
            'greeting': character.greeting,
            'avatar': character.avatar.url if character.avatar else None,
            'system_prompt': character.system_prompt,
            'model_name': character.model_name
        }
    })

@login_required
@require_POST
def new_character_chat(request, character_id):
    """Explicitly create a new chat for this character and user."""
    character = get_object_or_404(Character, id=character_id)
    chat = CharacterChat.objects.create(user=request.user, character=character, title=f"Chat with {character.name}")
    return JsonResponse({'chat_id': chat.id})