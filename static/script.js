// ─── Update script.js: improve typing indicator & notification styling ──────

// ─── DOM Elements ────────────────────────────────────────────────────────────
const chatContainer = document.getElementById('chat-box');
const inputField    = document.getElementById('chat-input');
const btnSend       = document.getElementById('send-btn');
const userSelect    = document.getElementById('user-select');
const userInfoBar   = document.getElementById('user-info-bar');

// ─── Fetch and display user info ──────────────────────────────────────────────
async function loadUserInfo(userId) {
    try {
        const res = await fetch(`/api/user/${userId}`);
        if (!res.ok) throw new Error('User not found');
        const user = await res.json();

        const lb = user.leave_balance;
        userInfoBar.innerHTML = `
            Logged in as: <span>${user.name}</span> &nbsp;|&nbsp;
            ${user.role} · ${user.department} &nbsp;|&nbsp;
            <span class="leave-chip">🤒 Sick: ${lb.sick}d</span>
            <span class="leave-chip">🏖 Vacation: ${lb.vacation}d</span>
            <span class="leave-chip">🙋 Personal: ${lb.personal}d</span>
        `;

        // Show Admin Panel link only for HR Manager
        const adminContainer = document.getElementById('admin-link-container');
        adminContainer.style.display = user.role.includes('HR') ? 'inline' : 'none';
    } catch (e) {
        userInfoBar.textContent = 'Could not load profile info.';
    }
}

// ─── Toast notifications ──────────────────────────────────────────────────────
function showToast(message) {
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = `🔔 ${message}`;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 5100);
}

// ─── Poll for new notifications every 3 s ───────────────────────────────────
async function fetchNotifications() {
    const userId = userSelect?.value;
    if (!userId) return;
    try {
        const res  = await fetch(`/api/user/${userId}/notifications`);
        const data = await res.json();
        data.notifications.forEach(note => {
            showToast(note.message);
            renderMessage(`📣 ${note.message}`, false, true); // isNotification = true
            loadUserInfo(userId); // refresh leave balance chips
        });
    } catch { /* silent fail — background polling */ }
}
setInterval(fetchNotifications, 3000);

// ─── Render a chat message ────────────────────────────────────────────────────
function renderMessage(text, isUser, isNotification = false) {
    if (!text) return;
    const msgDiv = document.createElement('div');
    msgDiv.classList.add('message');

    if (isNotification) {
        msgDiv.classList.add('notification-message');
    } else {
        msgDiv.classList.add(isUser ? 'user-message' : 'bot-message');
    }

    // Support **bold** markdown in bot messages only
    if (!isUser && !isNotification) {
        msgDiv.innerHTML = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    } else {
        msgDiv.textContent = text;
    }

    chatContainer.appendChild(msgDiv);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// ─── Animated typing indicator ───────────────────────────────────────────────
function showTypingIndicator() {
    const div = document.createElement('div');
    div.classList.add('message', 'bot-message', 'typing-indicator');
    div.id = 'typing-indicator';
    div.innerHTML = '<span></span><span></span><span></span>';
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function removeTypingIndicator() {
    document.getElementById('typing-indicator')?.remove();
}

// ─── Send message to backend ──────────────────────────────────────────────────
async function handleSendMessage() {
    const msg = inputField.value.trim();
    if (!msg) return;

    renderMessage(msg, true);
    inputField.value = '';
    btnSend.disabled = true;

    showTypingIndicator();

    try {
        const userId = userSelect?.value ?? null;
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: msg, user_id: userId })
        });

        removeTypingIndicator();
        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const data = await response.json();
        renderMessage(data.reply, false);

    } catch (error) {
        removeTypingIndicator();
        console.error('Error:', error);
        renderMessage("Sorry, I'm having trouble connecting to the server. Please try again.", false);
    } finally {
        btnSend.disabled = false;
        inputField.focus();
    }
}

// ─── Event Listeners ──────────────────────────────────────────────────────────
btnSend.addEventListener('click', handleSendMessage);
inputField.addEventListener('keypress', e => { if (e.key === 'Enter') handleSendMessage(); });
userSelect.addEventListener('change', function () { loadUserInfo(this.value); });

// ─── Init ─────────────────────────────────────────────────────────────────────
window.onload = () => {
    inputField.focus();
    loadUserInfo(userSelect.value);
};
