from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('chat/stream/', views.chat_stream, name='chat_stream'),
    path('api/models/', views.list_models, name='list_models'),

    path('api/chats/', views.chat_list, name='chat_list'),
    path('api/chats/<int:chat_id>/', views.chat_detail, name='chat_detail'),
    path('api/chats/<int:chat_id>/messages/', views.add_message, name='add_message'),
    path('api/unload/', views.unload_model, name='unload_model'),
    path('api/upload/', views.upload_file, name='upload_file'),

    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),
    path('api/profile/', views.profile_api, name='profile_api'),
    path('api/user-settings/', views.user_settings_api, name='user_settings_api'),
    path('api/chats/<int:chat_id>/edit/', views.edit_chat, name='edit_chat'),
    path('api/chats/<int:chat_id>/pin/', views.toggle_pin_chat, name='toggle_pin_chat'),
    path('api/messages/<int:message_id>/delete/', views.delete_message, name='delete_message'),
    path('api/messages/<int:message_id>/edit/', views.edit_message, name='edit_message'),
    path('api/messages/<int:message_id>/regenerate/', views.regenerate_assistant, name='regenerate_assistant'),
    path('api/messages/<int:message_id>/versions/', views.get_message_versions, name='get_message_versions'),
    path('api/messages/<int:message_id>/switch/<int:version_id>/', views.switch_version, name='switch_version'),
    path('api/chats/<int:chat_id>/', views.chat_detail, name='chat_detail'),
    path('api/messages/<int:message_id>/', views.message_detail, name='message_detail'),
    path('api/messages/<int:user_message_id>/regenerate_after_edit/', views.regenerate_after_edit, name='regenerate_after_edit'),
]