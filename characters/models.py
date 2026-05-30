from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Character(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='characters')
    name = models.CharField(max_length=100)
    avatar = models.ImageField(upload_to='character_avatars/', blank=True, null=True)
    greeting = models.CharField(max_length=255, blank=True, default='Hello!')
    system_prompt = models.TextField(help_text="System prompt that defines the character's personality.")
    model_name = models.CharField(max_length=100, default='llama2', help_text="Ollama model to use for this character")
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    background_image = models.ImageField(upload_to='character_bg/', blank=True, null=True,
                                         help_text="Background image for the chat page")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class CharacterChat(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='character_chats')
    character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name='chats')
    title = models.CharField(max_length=255, default='New Chat')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.character.name} - {self.title}"


class CharacterMessage(models.Model):
    chat = models.ForeignKey(CharacterChat, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=10)  # 'user' or 'assistant'
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.role}: {self.content[:30]}"