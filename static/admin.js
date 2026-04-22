// admin.js — Admin Dashboard Logic (Day 20: with stats cards)

function showToast(message, type = 'success') {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.style.borderColor = type === 'success'
        ? 'rgba(16,185,129,0.4)' : 'rgba(239,68,68,0.4)';
    toast.style.color = type === 'success' ? '#10b981' : '#ef4444';
    toast.textContent = (type === 'success' ? '✓ ' : '✕ ') + message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3500);
}

// ── Leave type emoji map ────────────────────────────────────────────────────
const leaveEmoji = { sick: '🤒', vacation: '🏖', personal: '🙋' };

// ── Load and render all requests ────────────────────────────────────────────
async function loadRequests() {
    try {
        const response = await fetch('/api/admin/requests');
        const data = await response.json();
        const requests = data.requests || [];
        const tbody = document.getElementById('requests-tbody');

        // ── Update stats cards ──────────────────────────────────────────────
        const total    = requests.length;
        const pending  = requests.filter(r => r.status === 'Pending').length;
        const approved = requests.filter(r => r.status === 'Approved').length;
        const rejected = requests.filter(r => r.status === 'Rejected').length;

        document.getElementById('stat-total').textContent    = total;
        document.getElementById('stat-pending').textContent  = pending;
        document.getElementById('stat-approved').textContent = approved;
        document.getElementById('stat-rejected').textContent = rejected;

        tbody.innerHTML = '';

        if (requests.length === 0) {
            tbody.innerHTML = `
                <tr><td colspan="7">
                    <div class="empty-state">
                        <div class="icon">📭</div>
                        <p>No leave requests yet. They will appear here once submitted.</p>
                    </div>
                </td></tr>`;
            return;
        }

        // Sort: Pending first, then most-recent by ID
        requests.sort((a, b) => {
            if (a.status === 'Pending' && b.status !== 'Pending') return -1;
            if (a.status !== 'Pending' && b.status === 'Pending') return  1;
            return b.id.localeCompare(a.id);
        });

        requests.forEach(req => {
            const emoji = leaveEmoji[req.leave_type] || '📅';
            const actions = req.status === 'Pending'
                ? `<button class="btn btn-approve" onclick="handleAction('${req.id}', 'approve')">✓ Approve</button>
                   <button class="btn btn-reject"  onclick="handleAction('${req.id}', 'reject')">✕ Reject</button>`
                : `<span class="processed-label">Processed</span>`;

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>
                    <div class="employee-cell">${req.name}</div>
                    <div class="employee-id">${req.user_id}</div>
                </td>
                <td><span class="leave-type-badge">${emoji} ${req.leave_type}</span></td>
                <td>${req.start_date}</td>
                <td>${req.end_date}</td>
                <td><strong>${req.days}</strong></td>
                <td><span class="status-badge status-${req.status}">${req.status}</span></td>
                <td>${actions}</td>
            `;
            tbody.appendChild(tr);
        });

    } catch (e) {
        console.error('Error loading requests:', e);
        document.getElementById('requests-tbody').innerHTML =
            `<tr><td colspan="7" style="padding:24px;text-align:center;color:#ef4444;">
                Failed to load requests. Is the server running?
            </td></tr>`;
    }
}

// ── Handle Approve / Reject actions ─────────────────────────────────────────
async function handleAction(reqId, action) {
    const label = action === 'approve' ? 'Approve' : 'Reject';
    if (!confirm(`Are you sure you want to ${label.toLowerCase()} this request?`)) return;

    try {
        const res    = await fetch(`/api/admin/${action}/${reqId}`, { method: 'POST' });
        const result = await res.json();

        if (res.ok && result.status === 'success') {
            showToast(`Request ${action}d successfully.`, 'success');
            await loadRequests();
        } else {
            showToast(result.detail || `Failed to ${action} request.`, 'error');
        }
    } catch (e) {
        showToast('Network error. Please try again.', 'error');
    }
}

// ── Auto-refresh every 15 s ──────────────────────────────────────────────────
loadRequests();
setInterval(loadRequests, 15000);
