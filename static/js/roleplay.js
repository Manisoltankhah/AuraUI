// ======================== UTILITIES ========================
function renderMarkdown(text) {
  if (!text) return '';
  let html = text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) =>
    `<div class="code-block"><div class="code-header"><span>${lang||'code'}</span><button onclick="copyCode(this)">Copy</button></div><pre><code>${code.trim()}</code></pre></div>`);
  html = html.replace(/`([^`]+)`/g, '<code style="background:#333; padding:1px 4px; border-radius:4px; font-family:monospace; color:#f8c555;">$1</code>');
  html = html.replace(/\*\*\*(.+?)\*\*\*/g, '<b><i>$1</i></b>').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\*(.+?)\*/g, '<i>$1</i>');
  html = html.replace(/^### (.+)$/gm, '<h3 style="font-size:16px; margin:8px 0 4px;">$1</h3>');
  html = html.replace(/^## (.+)$/gm, '<h2 style="font-size:18px; margin:10px 0 4px;">$1</h2>');
  html = html.replace(/^# (.+)$/gm, '<h1 style="font-size:20px; margin:12px 0 4px;">$1</h1>');
  html = html.replace(/^\- (.+)$/gm, '<li style="margin-left:20px;">$1</li>');
  html = html.replace(/((?:<li[^>]*>.*<\/li>\n?)+)/g, '<ul style="margin:4px 0;">$1</ul>');
  html = '<p>' + html.replace(/\n\n/g, '</p><p>').replace(/\n/g, '<br>') + '</p>';
  return html;
}

function copyCode(btn) {
  const code = btn.closest('.code-block').querySelector('code').innerText;
  navigator.clipboard.writeText(code).then(() => {
    btn.textContent = 'Copied!';
    setTimeout(() => btn.textContent = 'Copy', 1500);
  });
}

function showToast(msg) {
  const t = document.createElement('div'); t.className='toast'; t.textContent=msg;
  document.body.appendChild(t); setTimeout(()=>t.remove(),3000);
}

function getCSRFToken() {
  const name = 'csrftoken'; let val = null;
  if (document.cookie) {
    document.cookie.split(';').forEach(c => {
      c = c.trim();
      if (c.startsWith(name+'=')) val = decodeURIComponent(c.substring(name.length+1));
    });
  }
  return val;
}

// ======================== STATE ========================
let currentChatId = null;
let currentCharacter = null;        // { id, name, avatar, system_prompt, ... }
let isStreaming = false;
let abortController = null;
let allCharacters = [];

// DOM elements
const modelSelect = document.getElementById('model-select-rp');
const messagesDiv = document.getElementById('rp-messages');
const input = document.getElementById('rp-input');
const sendStopBtn = document.getElementById('rp-send-stop-btn');
const sendIcon = document.getElementById('rp-send-icon');
const stopIcon = document.getElementById('rp-stop-icon');
const charGrid = document.getElementById('char-grid');
const searchInput = document.getElementById('char-search');
const convList = document.getElementById('conv-list');
const charNameTop = document.getElementById('char-name-top');

// Modal elements
const charModal = document.getElementById('char-modal');
const charForm = document.getElementById('char-form');
const charModalTitle = document.getElementById('char-modal-title');
const charIdInput = document.getElementById('char-id');
const charNameInput = document.getElementById('char-name');
const charDescInput = document.getElementById('char-desc');
const charAvatarInput = document.getElementById('char-avatar');
const charAvatarPreview = document.getElementById('char-avatar-preview');
const charPromptInput = document.getElementById('char-prompt');
const charPublicCheck = document.getElementById('char-public');
const closeCharModalBtn = document.getElementById('close-char-modal');

// ======================== LOAD MODELS ========================
async function loadModels() {
  try {
    const res = await fetch('/api/models/');
    const data = await res.json();
    modelSelect.innerHTML = '';
    data.models.forEach(name => {
      const opt = document.createElement('option');
      opt.value = name;
      opt.textContent = name;
      modelSelect.appendChild(opt);
    });
  } catch(e) {
    modelSelect.innerHTML = '<option>Error</option>';
  }
}

// ======================== CHARACTERS ========================
async function fetchCharacters() {
  const res = await fetch('/api/characters/');
  allCharacters = await res.json();
  return allCharacters;
}

function renderCharacters(chars) {
  charGrid.innerHTML = '';
  chars.forEach(c => {
    const card = document.createElement('div');
    card.className = 'char-card';
    if (c.id === currentCharacter?.id) {
      card.style.border = '2px solid var(--accent)';
    }

    const avatarHtml = c.avatar
      ? `<img src="${c.avatar}" alt="${c.name}">`
      : `<div class="avatar-placeholder">${c.name[0]}</div>`;

    // Only creator can edit (double-click)
    const isOwner = c.created_by === '{{ user.username }}'; // will be replaced by template rendering

    card.innerHTML = `
      ${avatarHtml}
      <div class="char-name">${c.name}</div>
      <div class="char-desc">${c.description?.substring(0,50) || ''}</div>
      ${isOwner ? '<div class="char-badge">Yours</div>' : ''}
    `;

    card.addEventListener('click', () => startNewChat(c));

    if (isOwner) {
      card.addEventListener('dblclick', (e) => {
        e.stopPropagation();
        openEditCharacter(c);
      });
    }

    charGrid.appendChild(card);
  });
}

async function loadCharacters() {
  await fetchCharacters();
  renderCharacters(allCharacters);
}

// ======================== CHARACTER CRUD ========================
function resetCharModal() {
  charIdInput.value = '';
  charNameInput.value = '';
  charDescInput.value = '';
  charAvatarInput.value = '';
  charAvatarPreview.style.backgroundImage = '';
  charPromptInput.value = '';
  charPublicCheck.checked = true;
  charModalTitle.textContent = 'Create Character';
}

function openCreateCharacter() {
  resetCharModal();
  charModal.classList.add('open');
}

function openEditCharacter(c) {
  charIdInput.value = c.id;
  charNameInput.value = c.name;
  charDescInput.value = c.description || '';
  charPromptInput.value = c.system_prompt;
  charPublicCheck.checked = c.is_public;
  charAvatarPreview.style.backgroundImage = c.avatar ? `url(${c.avatar})` : '';
  charModalTitle.textContent = 'Edit Character';
  charModal.classList.add('open');
}

closeCharModalBtn.addEventListener('click', () => charModal.classList.remove('open'));
charModal.addEventListener('click', (e) => {
  if (e.target === charModal) charModal.classList.remove('open');
});

// Preview avatar before upload
charAvatarInput.addEventListener('change', (e) => {
  const file = e.target.files[0];
  if (file) {
    const reader = new FileReader();
    reader.onload = ev => { charAvatarPreview.style.backgroundImage = `url(${ev.target.result})`; };
    reader.readAsDataURL(file);
  }
});

// Save character (create or update)
charForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const formData = new FormData();
  formData.append('name', charNameInput.value.trim());
  formData.append('system_prompt', charPromptInput.value.trim());
  formData.append('description', charDescInput.value.trim());
  formData.append('is_public', charPublicCheck.checked);
  if (charAvatarInput.files[0]) {
    formData.append('avatar', charAvatarInput.files[0]);
  }

  const charId = charIdInput.value;
  const url = charId ? `/api/characters/${charId}/` : '/api/characters/';
  const method = charId ? 'PUT' : 'POST';

  try {
    const res = await fetch(url, {
      method,
      headers: { 'X-CSRFToken': getCSRFToken() },
      body: formData
    });
    if (!res.ok) {
      const err = await res.text();
      throw new Error(err);
    }
    showToast(charId ? 'Character updated!' : 'Character created!');
    charModal.classList.remove('open');
    await loadCharacters();
  } catch(err) {
    showToast('Error: ' + err.message);
  }
});

document.getElementById('create-char-btn').addEventListener('click', openCreateCharacter);

// ======================== CHAT LIST (roleplay only) ========================
async function fetchRoleplayChats() {
  const res = await fetch('/api/chats/');
  const all = await res.json();
  return all.filter(c => c.character);   // only chats that have a character assigned
}

async function renderConversations() {
  const chats = await fetchRoleplayChats();
  convList.innerHTML = '';
  chats.forEach(chat => {
    const div = document.createElement('div');
    div.className = 'conv-item' + (chat.id === currentChatId ? ' active' : '');

    const avatarHtml = chat.character?.avatar
      ? `<img class="conv-avatar" src="${chat.character.avatar}" alt="${chat.character.name}">`
      : '<div class="conv-avatar" style="display:flex; align-items:center; justify-content:center;">👤</div>';

    div.innerHTML = `
      ${avatarHtml}
      <span class="conv-title">${chat.title}</span>
      <span class="conv-delete" data-id="${chat.id}">✕</span>
    `;

    div.addEventListener('click', (e) => {
      // Ignore clicks on the delete button
      if (e.target.classList.contains('conv-delete')) return;
      loadChat(chat.id, chat.character);
    });

    div.querySelector('.conv-delete').addEventListener('click', async (e) => {
      e.stopPropagation();
      await fetch(`/api/chats/${chat.id}/`, {
        method: 'DELETE',
        headers: { 'X-CSRFToken': getCSRFToken() }
      });
      if (currentChatId === chat.id) {
        currentChatId = null;
        currentCharacter = null;
        messagesDiv.innerHTML = '<div class="empty-state">Pick a character to start</div>';
        charNameTop.textContent = '';
      }
      renderConversations();
    });

    convList.appendChild(div);
  });
}

// ======================== CHAT MESSAGES ========================
async function loadChat(chatId, character) {
  currentChatId = chatId;
  currentCharacter = character;
  charNameTop.textContent = character?.name || 'Character';

  const res = await fetch(`/api/chats/${chatId}/`);
  const data = await res.json();
  messagesDiv.innerHTML = '';
  data.messages.forEach(msg => {
    appendMessage(msg.role, msg.content);
  });
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
  renderConversations();
  loadCharacters();  // update card highlight
}

async function startNewChat(character) {
  currentCharacter = character;
  charNameTop.textContent = character.name;

  // Create a new chat with this character
  const res = await fetch('/api/chats/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCSRFToken()
    },
    body: JSON.stringify({
      title: `Chat with ${character.name}`,
      character_id: character.id
    })
  });
  const chat = await res.json();
  currentChatId = chat.id;
  messagesDiv.innerHTML = '<div class="empty-state">Start talking!</div>';
  renderConversations();
  loadCharacters();   // highlight card
  input.focus();
}

function appendMessage(role, content, scroll = true) {
  const wrapper = document.createElement('div');
  wrapper.className = 'message ' + role;

  if (role === 'assistant' && currentCharacter?.avatar) {
    const av = document.createElement('img');
    av.src = currentCharacter.avatar;
    av.className = 'assistant-avatar';
    wrapper.appendChild(av);
  }

  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.innerHTML = renderMarkdown(content);
  wrapper.appendChild(bubble);
  messagesDiv.appendChild(wrapper);
  if (scroll) messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

// ======================== STREAMING ========================
function setStreamingState(streaming) {
  isStreaming = streaming;
  if (streaming) {
    sendStopBtn.classList.add('streaming');
    sendStopBtn.title = 'Stop generating';
    sendIcon.style.display = 'none';
    stopIcon.style.display = 'block';
  } else {
    sendStopBtn.classList.remove('streaming');
    sendStopBtn.title = 'Send message';
    sendIcon.style.display = 'block';
    stopIcon.style.display = 'none';
  }
}

async function sendMessage() {
  if (isStreaming) return;
  const msg = input.value.trim();
  if (!msg) return;
  const model = modelSelect.value;
  if (!model || model.startsWith('Loading') || model.startsWith('No models')) {
    showToast('Select a model.');
    return;
  }
  if (!currentChatId || !currentCharacter) {
    showToast('Pick a character first.');
    return;
  }

  // Save user message
  await fetch(`/api/chats/${currentChatId}/messages/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCSRFToken()
    },
    body: JSON.stringify({ role: 'user', content: msg })
  });
  appendMessage('user', msg);
  input.value = '';

  // Get all messages and prepend character's system prompt
  const chatData = await (await fetch(`/api/chats/${currentChatId}/`)).json();
  let messages = chatData.messages.slice();
  messages.unshift({
    role: 'system',
    content: currentCharacter.system_prompt
  });

  // Assistant bubble placeholder
  const wrapper = document.createElement('div');
  wrapper.className = 'message assistant';
  if (currentCharacter.avatar) {
    const av = document.createElement('img');
    av.src = currentCharacter.avatar;
    av.className = 'assistant-avatar';
    wrapper.appendChild(av);
  }
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  wrapper.appendChild(bubble);
  messagesDiv.appendChild(wrapper);

  setStreamingState(true);
  abortController = new AbortController();

  let fullRaw = '';
  try {
    const resp = await fetch('/chat/stream/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCSRFToken()
      },
      body: JSON.stringify({
        model,
        messages,
        stream: true
      }),
      signal: abortController.signal
    });

    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.trim()) continue;
        const chunk = JSON.parse(line);
        if (chunk.message?.content) {
          fullRaw += chunk.message.content;
          bubble.innerHTML = renderMarkdown(fullRaw);
          messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
      }
    }
  } catch (err) {
    if (err.name === 'AbortError') {
      bubble.innerHTML += ' [stopped]';
    } else {
      bubble.innerHTML = '<p>Error: ' + err.message + '</p>';
    }
  } finally {
    if (fullRaw) {
      // Save assistant message
      await fetch(`/api/chats/${currentChatId}/messages/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCSRFToken()
        },
        body: JSON.stringify({ role: 'assistant', content: fullRaw })
      });
      renderConversations();  // update title if needed
    }
    setStreamingState(false);
    abortController = null;
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
  }
}

sendStopBtn.addEventListener('click', () => {
  if (isStreaming) {
    abortController?.abort();
  } else {
    sendMessage();
  }
});

input.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    if (isStreaming) {
      abortController?.abort();
    } else {
      sendMessage();
    }
  }
});

// ======================== SEARCH ========================
searchInput.addEventListener('input', () => {
  const q = searchInput.value.toLowerCase();
  const filtered = allCharacters.filter(c =>
    c.name.toLowerCase().includes(q) ||
    (c.description && c.description.toLowerCase().includes(q))
  );
  renderCharacters(filtered);
});

// ======================== INITIALISATION ========================
async function init() {
  await loadModels();
  await loadCharacters();
  renderConversations();
}
init();