import json
import requests
from django.core.files.storage import default_storage
from django.http import StreamingHttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login, get_user_model
from django.urls import reverse_lazy
from .models import Chat, Message, UserSettings, MessageVersion  # <-- import UserSettings
from django.core.files.uploadedfile import UploadedFile
from django.conf import settings

OLLAMA_BASE = "http://127.0.0.1:11434"
User = get_user_model()

# ── Custom registration form using custom user model ──
class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("username",)

# ── Authentication pages ──
class CustomLoginView(LoginView):
    template_name = 'chat/login.html'
    redirect_authenticated_user = True

class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('login')

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('index')
    else:
        form = CustomUserCreationForm()
    return render(request, 'chat/register.html', {'form': form})

@login_required
def index(request):
    return render(request, 'chat/index.html', {
        'username': request.user.username,
        'user': request.user
    })

# ── Ollama model list ──
@login_required
def list_models(request):
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=2)
        data = r.json()
        models = [m['name'] for m in data.get('models', [])]
    except Exception:
        models = []
    return JsonResponse({'models': models})

# ── Unload model from GPU ──
@login_required
@csrf_exempt
@require_POST
def unload_model(request):
    body = json.loads(request.body)
    model = body.get('model')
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

# ── File upload (extract text) ──
@login_required
@csrf_exempt
@require_POST
def upload_file(request):
    file_obj: UploadedFile = request.FILES.get('file')
    if not file_obj:
        return JsonResponse({'error': 'No file provided'}, status=400)

    if file_obj.size > 10 * 1024 * 1024:
        return JsonResponse({'error': 'File too large (max 10 MB)'}, status=400)

    name = file_obj.name.lower()
    text = ''
    try:
        if name.endswith(('.txt', '.md', '.py', '.js', '.html', '.css')):
            text = file_obj.read().decode('utf-8', errors='replace')
        elif name.endswith('.pdf'):
            from PyPDF2 import PdfReader
            reader = PdfReader(file_obj)
            for page in reader.pages:
                text += page.extract_text() or ''
        elif name.endswith('.docx'):
            from docx import Document
            doc = Document(file_obj)
            text = '\n'.join([para.text for para in doc.paragraphs])
        else:
            return JsonResponse({'error': 'Unsupported file format. Only TXT, PDF, DOCX, and code files are supported.'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Failed to read file: {str(e)}'}, status=500)

    return JsonResponse({
        'filename': file_obj.name,
        'text': text[:50000]
    })

# ── Chat streaming ──
@login_required
@csrf_exempt
@require_POST
def chat_stream(request):
    body = json.loads(request.body)
    body['stream'] = True
    body.setdefault('options', {})['num_keep'] = -1
    r = requests.post(f"{OLLAMA_BASE}/api/chat", json=body, stream=True)
    def generate():
        for chunk in r.iter_lines():
            if chunk:
                yield chunk + b'\n'
    return StreamingHttpResponse(
        generate(),
        content_type='application/x-ndjson'
    )

# ── Chat & Message API ──
@login_required
def chat_list(request):
    if request.method == 'GET':
        chats = request.user.chats.all().order_by('-created_at')
        data = [{'id': c.id, 'title': c.title, 'created_at': c.created_at.isoformat()} for c in chats]
        return JsonResponse(data, safe=False)
    elif request.method == 'POST':
        body = json.loads(request.body)
        title = body.get('title', 'New Chat')
        chat = Chat.objects.create(user=request.user, title=title)
        return JsonResponse({'id': chat.id, 'title': chat.title, 'created_at': chat.created_at.isoformat()}, status=201)

# Inside views.py, replace the chat_detail function with this:

@login_required
def chat_detail(request, chat_id):
    chat = get_object_or_404(Chat, id=chat_id, user=request.user)
    if request.method == 'GET':
        messages = chat.messages.all()
        msg_list = [{'id': m.id, 'role': m.role, 'content': m.content} for m in messages]
        return JsonResponse({
            'id': chat.id,
            'title': chat.title,
            'pinned': chat.is_pinned,
            'created_at': chat.created_at.isoformat(),
            'messages': msg_list
        })
    elif request.method == 'PATCH':
        data = json.loads(request.body)
        if 'title' in data:
            chat.title = data['title']
        if 'pinned' in data:
            chat.is_pinned = data['pinned']
        chat.save()
        return JsonResponse({'id': chat.id, 'title': chat.title, 'pinned': chat.is_pinned})
    elif request.method == 'DELETE':
        chat.delete()
        return JsonResponse({}, status=204)
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
@csrf_exempt
@require_POST
def add_message(request, chat_id):
    chat = get_object_or_404(Chat, id=chat_id, user=request.user)
    body = json.loads(request.body)
    role = body.get('role')
    content = body.get('content')
    if not role or not content:
        return JsonResponse({'error': 'role and content required'}, status=400)
    msg = Message.objects.create(chat=chat, role=role, content=content)
    if role == 'user' and chat.title == 'New Chat':
        chat.title = content[:50] + ('...' if len(content) > 50 else '')
        chat.save()
    return JsonResponse({'id': msg.id}, status=201)

# ── Profile API (display name + avatar) ──
@login_required
@csrf_exempt
def profile_api(request):
    user = request.user
    if request.method == 'GET':
        avatar_url = user.avatar.url if user.avatar else '/media/avatars/default.png'
        return JsonResponse({
            'display_name': user.display_name or user.username,
            'avatar_url': avatar_url
        })
    elif request.method == 'POST':
        display_name = request.POST.get('display_name', '')
        if display_name:
            user.display_name = display_name

        if 'avatar' in request.FILES:
            if user.avatar and 'default' not in user.avatar.name:
                default_storage.delete(user.avatar.name)
            user.avatar = request.FILES['avatar']

        user.save()
        avatar_url = user.avatar.url if user.avatar else '/media/avatars/default.png'
        return JsonResponse({
            'display_name': user.display_name or user.username,
            'avatar_url': avatar_url
        })

# ── User Settings API (theme, last_model, model_settings) ──
@login_required
@csrf_exempt
def user_settings_api(request):
    user = request.user
    settings_obj, created = UserSettings.objects.get_or_create(user=user)

    if request.method == 'GET':
        return JsonResponse({
            'theme': settings_obj.theme,
            'last_model': settings_obj.last_model,
            'model_settings': settings_obj.model_settings,
        })

    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)

        if 'theme' in data:
            settings_obj.theme = data['theme']
        if 'last_model' in data:
            settings_obj.last_model = data['last_model']
        if 'model_settings' in data and isinstance(data['model_settings'], dict):
            settings_obj.model_settings = data['model_settings']

        settings_obj.save()
        return JsonResponse({'status': 'saved'})

    return JsonResponse({'error': 'Method not allowed'}, status=405)


# ================== NEW ENDPOINTS ==================

@login_required
@csrf_exempt
def edit_chat(request, chat_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    chat = get_object_or_404(Chat, id=chat_id, user=request.user)
    data = json.loads(request.body)
    new_title = data.get('title')
    if new_title:
        chat.title = new_title
        chat.save()
        return JsonResponse({'status': 'ok', 'title': chat.title})
    return JsonResponse({'error': 'No title provided'}, status=400)

@login_required
@csrf_exempt
def toggle_pin_chat(request, chat_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    chat = get_object_or_404(Chat, id=chat_id, user=request.user)
    chat.is_pinned = not chat.is_pinned
    chat.save()
    return JsonResponse({'status': 'ok', 'is_pinned': chat.is_pinned})

@login_required
@csrf_exempt
def delete_message(request, message_id):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    message = get_object_or_404(Message, id=message_id, chat__user=request.user)
    message.delete()
    return JsonResponse({'status': 'deleted'})

@login_required
@csrf_exempt
def edit_message(request, message_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    message = get_object_or_404(Message, id=message_id, chat__user=request.user)
    data = json.loads(request.body)
    new_content = data.get('content')
    if new_content is not None:
        message.content = new_content
        message.save()
        return JsonResponse({'status': 'ok', 'content': message.content})
    return JsonResponse({'error': 'No content'}, status=400)

@login_required
@csrf_exempt
def regenerate_assistant(request, message_id):
    """Regenerate an assistant message: creates a new version, replaces current content"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    original_msg = get_object_or_404(Message, id=message_id, chat__user=request.user)
    if original_msg.role != 'assistant':
        return JsonResponse({'error': 'Only assistant messages can be regenerated'}, status=400)

    # Save current content as a version
    MessageVersion.objects.create(message=original_msg, content=original_msg.content)

    # Now call Ollama to generate new response
    # Build conversation history up to this message
    messages_list = list(original_msg.chat.messages.filter(created_at__lte=original_msg.created_at).order_by('created_at'))
    # Replace the assistant's content with a dummy – we'll let the model generate fresh
    # Actually we need to regenerate from the user message that preceded it.
    # Find the user message right before this assistant message
    user_msg = None
    for i, m in enumerate(messages_list):
        if m.id == original_msg.id and i > 0 and messages_list[i-1].role == 'user':
            user_msg = messages_list[i-1]
            break
    if not user_msg:
        return JsonResponse({'error': 'Cannot regenerate: no user message found before this response'}, status=400)

    # Build prompt with all messages up to that user message
    history = []
    for m in messages_list:
        if m.id == original_msg.id:
            break
        history.append({'role': m.role, 'content': m.content})

    # Add the user message (the one we need to respond to)
    # (It is already in history if we break before assistant)

    # Get model settings
    from .models import UserSettings
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    model_settings = settings_obj.model_settings.get(request.session.get('last_model', 'llama2'), {})
    #from .views import DEFAULT_MODEL_SETTINGS  # you need to expose this constant or copy it
    # Actually we already have DEFAULT_MODEL_SETTINGS in views – we'll use it.

    options = {
        'temperature': model_settings.get('temperature', 0.8),
        'top_p': model_settings.get('top_p', 0.9),
        'top_k': model_settings.get('top_k', 40),
        'repeat_penalty': model_settings.get('repeat_penalty', 1.1),
        'seed': model_settings.get('seed', 0),
        'num_predict': model_settings.get('num_predict', -1),
        'num_ctx': model_settings.get('num_ctx', 2048),
        'mirostat': model_settings.get('mirostat', 0),
        'mirostat_eta': model_settings.get('mirostat_eta', 0.1),
        'mirostat_tau': model_settings.get('mirostat_tau', 5.0),
    }
    if model_settings.get('stop'):
        options['stop'] = [s.strip() for s in model_settings['stop'].split(',') if s.strip()]

    # Call Ollama
    payload = {
        'model': request.session.get('last_model', 'llama2'),
        'messages': history,
        'stream': False,
        'options': options
    }
    try:
        r = requests.post(f"{OLLAMA_BASE}/api/chat", json=payload, timeout=60)
        r.raise_for_status()
        new_content = r.json()['message']['content']
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

    # Update the original message content
    original_msg.content = new_content
    original_msg.save()
    return JsonResponse({'status': 'ok', 'new_content': new_content})


@login_required
@csrf_exempt
def regenerate_after_edit(request, user_message_id):
    """Regenerate the assistant message after an edited user message."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    user_msg = get_object_or_404(Message, id=user_message_id, chat__user=request.user)
    if user_msg.role != 'user':
        return JsonResponse({'error': 'Only user messages can trigger regeneration'}, status=400)

    # Mark as edited
    user_msg.is_edited = True
    user_msg.save()

    # Delete the immediate next assistant message (if any)
    next_assistant = user_msg.chat.messages.filter(
        created_at__gt=user_msg.created_at, role='assistant'
    ).order_by('created_at').first()
    if next_assistant:
        next_assistant.delete()

    # Build conversation history up to this user message (including it)
    history = list(user_msg.chat.messages.filter(
        created_at__lte=user_msg.created_at
    ).order_by('created_at'))
    messages_for_ollama = [{'role': m.role, 'content': m.content} for m in history]

    # Get model and settings
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    model_name = settings_obj.last_model
    if not model_name:
        return JsonResponse({'error': 'No model selected'}, status=400)

    model_settings = settings_obj.model_settings.get(model_name, {})
    options = {
        'temperature': model_settings.get('temperature', 0.8),
        'top_p': model_settings.get('top_p', 0.9),
        'top_k': model_settings.get('top_k', 40),
        'repeat_penalty': model_settings.get('repeat_penalty', 1.1),
        'seed': model_settings.get('seed', 0),
        'num_predict': model_settings.get('num_predict', -1),
        'num_ctx': model_settings.get('num_ctx', 2048),
        'mirostat': model_settings.get('mirostat', 0),
        'mirostat_eta': model_settings.get('mirostat_eta', 0.1),
        'mirostat_tau': model_settings.get('mirostat_tau', 5.0),
    }
    if model_settings.get('stop'):
        options['stop'] = [s.strip() for s in model_settings['stop'].split(',') if s.strip()]

    # Add system prompt
    system_prompt = model_settings.get('system_prompt', '')
    if system_prompt:
        messages_for_ollama.insert(0, {'role': 'system', 'content': system_prompt})

    # Optional: get roleplay state from request (frontend will send it)
    data = json.loads(request.body)
    roleplay_active = data.get('roleplay_active', False)
    persona = model_settings.get('persona', '')
    if roleplay_active and persona:
        messages_for_ollama.insert(0, {'role': 'system',
                                       'content': f"You are now playing the character of: {persona}. Stay in character."})

    # Call Ollama (streaming)
    payload = {
        'model': model_name,
        'messages': messages_for_ollama,
        'stream': True,
        'options': options
    }
    r = requests.post(f"{OLLAMA_BASE}/api/chat", json=payload, stream=True)

    def generate():
        for chunk in r.iter_lines():
            if chunk:
                yield chunk + b'\n'

    return StreamingHttpResponse(generate(), content_type='application/x-ndjson')


@login_required
def get_message_versions(request, message_id):
    """Return all alternative versions for an assistant message"""
    message = get_object_or_404(Message, id=message_id, chat__user=request.user)
    if message.role != 'assistant':
        return JsonResponse({'versions': []})
    versions = list(message.versions.values('id', 'content', 'created_at'))
    # Also include the current content as a version? The frontend can treat current as index 0.
    return JsonResponse({'current_content': message.content, 'versions': versions})

@login_required
@csrf_exempt
def switch_version(request, message_id, version_id):
    """Switch the active assistant message to a previous version"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    message = get_object_or_404(Message, id=message_id, chat__user=request.user)
    version = get_object_or_404(MessageVersion, id=version_id, message=message)
    # Swap: save current content as a new version? Or just overwrite? We'll save current as a version before switching.
    MessageVersion.objects.create(message=message, content=message.content)
    message.content = version.content
    message.save()
    # Optionally delete the version we switched to, to avoid duplicates? No, keep history.
    return JsonResponse({'status': 'ok', 'new_content': message.content})

@login_required
def message_detail(request, message_id):
    msg = get_object_or_404(Message, id=message_id, chat__user=request.user)
    if request.method == 'DELETE':
        msg.delete()
        return JsonResponse({'status': 'deleted'})
    elif request.method == 'PATCH':
        data = json.loads(request.body)
        if 'content' in data:
            msg.content = data['content']
            msg.save()
        return JsonResponse({'id': msg.id, 'content': msg.content})
    return JsonResponse({'error': 'Method not allowed'}, status=405)