from django.urls import path
from . import views

app_name = 'characters'

urlpatterns = [
    path('', views.index, name='index'),
    path('character/<int:character_id>/', views.character_detail, name='character_detail'),
    path('my-characters/', views.my_characters, name='my_characters'),
    path('character/create/', views.create_character, name='create_character'),
    path('character/<int:character_id>/edit/', views.edit_character, name='edit_character'),
    path('character/<int:character_id>/delete/', views.delete_character, name='delete_character'),
    path('settings/', views.settings, name='settings'),

    # API endpoints
    path('api/character/<int:character_id>/chat/', views.character_chat_api, name='chat_api'),
    path('api/character/<int:character_id>/chat/<int:chat_id>/', views.character_chat_api, name='chat_api_with_id'),
    path('api/character/<int:character_id>/stream/', views.character_chat_stream, name='chat_stream'),
    path('api/models/', views.list_ollama_models, name='list_models'),
    path('api/unload/', views.unload_ollama_model, name='unload_model'),
    path('api/character/<int:character_id>/new_chat/', views.new_character_chat, name='new_chat'),
]