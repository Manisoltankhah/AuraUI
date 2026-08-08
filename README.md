# Aura 🚀

**Aura** is a modern, full-featured Django web application that seamlessly integrates with Ollama to deliver two immersive AI interaction modes:

- 💼 **Professional Chat** – A clean, productivity-focused interface with real-time streaming, file processing, message editing, regeneration history, and granular model controls.
- 🎭 **Role-Play Characters** – Design, customize, and converse with AI personas, each with unique personalities, avatars, background themes, and dedicated system prompts.

All conversations are securely stored per user, streamed in real time, and fully customizable through an intuitive settings dashboard.

---

# 🛠️ Prerequisites

Before getting started, ensure your environment meets the following requirements:

- Python 3.10 or higher
- Ollama installed and running locally or on a reachable server
  - Download: https://ollama.ai
  - Pull at least one model:
    ollama pull llama3
- Basic command-line familiarity
- (Recommended) "git", "pip", and a virtual environment manager

---

🚀 Quick Start (5 Minutes)

Follow these steps to get Aura running locally:

# 1. Clone the Repository

```bash
git clone https://github.com/Manisoltankhah/aura.git
cd aura
```
---

# 2. Set Up a Virtual Environment

```bash
python -m venv venv
```
### Windows
```bash
venv\Scripts\activate
```
### Linux / macOS
```bash
source venv/bin/activate
```
---

# 3. Install Dependencies

#### Create a "requirements.txt" with the following (or use the provided one):
```txt
annotated-types==0.7.0
anyio==4.13.0
asgiref==3.11.1
certifi==2026.2.25
charset-normalizer==3.4.7
Django==4.2.30
gunicorn==25.3.0
h11==0.16.0
httpcore==1.0.9
httpx==0.28.1
idna==3.11
lxml==6.1.0
ollama==0.6.1
packaging==26.2
pillow==12.2.0
pydantic==2.13.2
pydantic_core==2.46.2
PyPDF2==3.0.1
python-docx==1.2.0
requests==2.33.1
sqlparse==0.5.5
typing-inspection==0.4.2
typing_extensions==4.15.0
tzdata==2026.1
urllib3==2.6.3
```

#### the minimum requirements
```txt
Django>=4.2,<5.0
requests>=2.33
Pillow>=12.0
PyPDF2>=3.0
python-docx>=1.2
gunicorn>=25.0
```
Install packages:
```bash
pip install -r requirements.txt
```
---

4. Initialize the Database
```bash
python manage.py makemigrations
python manage.py migrate
```
---

5. Collect Static Assets
```bash
python manage.py collectstatic
```
---

6. Create an Admin Account (Optional)
```bash
python manage.py createsuperuser
```
---

7. Launch the Development Server
```bash
python manage.py runserver
```
#### Open your browser and navigate to:

##### **http://127.0.0.1:8000/**

---

# 🔧 Configuration & Ollama Integration

#### By default, Aura connects to Ollama at:
```bash
http://127.0.0.1:11434
```
## Customizing the Endpoint

#### Option 1

**Update the "OLLAMA_BASE" constant in:**
```txt
chat/views.py
characters/views.py
```
#### Option 2 (Recommended for Production)

Set an environment variable in "settings.py" or a ".env" file:
```python
import os

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://127.0.0.1:11434"
)
```
---

#### 🌍 Environment Variables (Optional but Recommended)
```txt
Variable| Default| Description
"OLLAMA_BASE_URL"| "http://127.0.0.1:11434"| Ollama API endpoint
"DEBUG"| "True"| Toggle Django debug mode
"SECRET_KEY"| Required for production| Django security key
"ALLOWED_HOSTS"| "['127.0.0.1', 'localhost']"| Host whitelist
```

# 🗄️ Database Setup

Aura uses SQLite by default, which requires no additional configuration. The file db.sqlite3 will be created automatically when you run migrations.

**Option 1:** SQLite (Default – Recommended for testing)
No extra steps needed. Simply run:

```bash
python manage.py migrate
The database file will appear in your project root.
```

**Option 2:** PostgreSQL (Recommended for production)
Install PostgreSQL and create a database and user:

```sql
CREATE DATABASE aura_db;
CREATE USER aura_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE aura_db TO aura_user;
Install the PostgreSQL adapter:
```

```bash
pip install psycopg2-binary
Update settings.py – replace the default DATABASES configuration:
```
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'aura_db',
        'USER': 'aura_user',
        'PASSWORD': 'your_secure_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```
Run migrations again after changing the database:

```bash
python manage.py migrate
```

---
# 📖 Feature Guide

💼 Professional Chat (Default Mode)

Once logged in, you'll land on the main chat dashboard.

Features

- #### 🔍 Model Selection
  
  - Use the top-bar dropdown to switch between available Ollama models (auto-fetched).

- #### 💬 Real-Time Streaming
  
  - Type a message and press Enter (or click Send). Responses stream word-by-word.

- #### 📎 File Attachments
  
  - Upload ".txt", ".md", ".docx".
  - Content is automatically extracted and appended to your prompt.

- #### ✏️ Message Editing
  
  - Click any message bubble to edit.
  - Editing a user message clears subsequent assistant replies and triggers regeneration.

- #### 🔄 Regeneration
  
  - Click the ⟳ button on any assistant response to generate a fresh reply.

- #### 📌 Pin Conversations
  
  - Use the pin icon in the sidebar to keep important chats at the top.

- #### ⚙️ Advanced Model Controls
  
  - Navigate to:
    Avatar → Settings → Model Settings
  
  Adjustable settings include:
  
  - "temperature"
  - "top_p"
  - "top_k"
  - "repeat_penalty"
  - "seed"
  - "context_length"
  - "mirostat"
  - "stop_sequences"
  
  Plus:
  
  - Custom system prompts
  - Persona overrides

- #### 🎨 Theme Customization
  
  - Choose from 13 built-in themes such as:
    - Midnight Galaxy
    - Neon Nights
  - Or upload your own custom ".css" theme.

- 🗑️ Unload Models
  
  - Free up GPU/RAM using the Unload button in the toolbar.

---

# 🎭 Role-Play Characters

Access via the 🎭 icon in the top navigation bar.

➕ Create a Character

Fields include:

- Name (Required)
- Avatar (Optional image upload)
- Background Image (Optional)
- Greeting Message
- System Prompt
- Choose a Model

Example system prompt:

You are a cynical, 500-year-old vampire who loves sarcasm.

---

#### 💬 Start a Chat

Click any character card.

Aura automatically:

- Creates a new conversation thread
- Displays the greeting message
- Loads the assigned model

---

#### 🔄 Switch Conversations

All active chats appear in the left panel under:

Your Chats

Click any conversation to resume.

---

#### 🆕 New Chat

Inside a character view, click:

New Chat

This starts a fresh conversation while preserving history.

---

#### ⚙️ Manage Characters

Navigate to:

My Characters

#### You can:

- Edit characters
- Delete characters
- Change visibility
- Update prompts or themes

---

#### 📉 Unload Character Models

Use the Unload Model button at the top of the character chat page.

---

# 📌 Key Endpoints

Method| Endpoint| Description
"GET"| "/api/chats/"| List all user chats
"POST"| "/api/chats/<id>/messages/"| Send a message & stream response
"POST"| "/api/messages/<id>/regenerate/"| Regenerate an assistant reply
"POST"| "/api/upload/"| Upload & process a file
"GET"| "/characters/api/character/<id>/chat/"| Get latest character chat
"POST"| "/characters/api/character/<id>/stream/"| Stream character response
"POST"| "/characters/api/character/<id>/new_chat/"| Create new character conversation
"GET"| "/characters/api/models/"| Fetch available Ollama models

💡 See:

chat/urls.py
characters/urls.py

for the complete route map, authentication requirements, and payload schemas.

---

# ❗ Troubleshooting

Issue| Likely Cause & Fix
Connection refused to Ollama| Ollama isn't running. Execute "ollama serve" and verify the endpoint.
Empty model dropdown| No models pulled locally. Run "ollama pull <model_name>".
File upload fails| Max size is 10 MB. Verify supported file formats.
CSRF token missing error| Session expired. Hard-refresh the browser.
Background images not loading| Static files weren't collected. Run "collectstatic".
Assistant doesn't regenerate after edit| Only user messages auto-trigger regeneration.
Slow responses / latency| Reduce "context_length" or use a lighter model.

---

# 🌍 Production Deployment (Recommended)

For production environments:

- Use "gunicorn" or "uvicorn"
- Set:
  DEBUG = False
- Configure a secure "SECRET_KEY"
- Use PostgreSQL or MySQL instead of SQLite
- Serve static/media files with:
  - Nginx
  - Caddy
  - CDN
- Restrict Ollama to:
  127.0.0.1
- Enable HTTPS

Example "gunicorn" command:

gunicorn aura.wsgi:application

---

# 🤝 Contributing

Contributions are welcome!

Steps

1. Fork the repository

2. Create a feature branch:

git checkout -b feat/your-feature

3. Commit your changes:

git commit -m "feat: add awesome feature"

4. Push to your fork and open a Pull Request

5. Ensure:

- Tests pass
- Code follows PEP 8
- Django conventions are respected

---

# 📄 License

This project is licensed under the MIT License.

You are free to:

- Use
- Modify
- Distribute
- Commercialize

See the "LICENSE" file for full terms.

---

## ✨ Final Notes

Enjoy building, chatting, and role-playing with Aura! 🚀🎭

Need deeper architecture insights, code walkthroughs, or custom integrations?

Feel free to send your source files 5 at a time, and I’ll help you refine, document, or optimize them step-by-step.
