// ============================================
// CAMPUSCARE - MAIN JAVASCRIPT
// ============================================

// ---------- PASSWORD TOGGLE ----------
function togglePassword(inputId) {
    const input = document.getElementById(inputId);
    if (!input) return;
    
    const type = input.getAttribute('type') === 'password' ? 'text' : 'password';
    input.setAttribute('type', type);
    
    // Update eye icon
    const wrapper = input.closest('.password-wrapper');
    if (wrapper) {
        const eye = wrapper.querySelector('.eye-icon');
        if (eye) {
            eye.textContent = type === 'password' ? '👁️' : '👁️‍🗨️';
        }
    }
}

// ---------- TOAST NOTIFICATION ----------
function showToast(message, type = 'success') {
    // Check if toast container exists, if not create it
    let toast = document.getElementById('toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'toast';
        toast.className = 'toast';
        toast.style.display = 'none';
        document.body.appendChild(toast);
    }
    
    const toastMessage = document.getElementById('toastMessage');
    if (!toastMessage) {
        const messageSpan = document.createElement('span');
        messageSpan.id = 'toastMessage';
        toast.appendChild(messageSpan);
    }
    
    const messageEl = document.getElementById('toastMessage');
    messageEl.textContent = message;
    toast.className = `toast ${type}`;
    toast.style.display = 'block';
    
    // Auto-hide after 3 seconds
    clearTimeout(toast._timeout);
    toast._timeout = setTimeout(() => {
        toast.style.display = 'none';
    }, 3000);
}

// ---------- VOTE FUNCTION ----------
function voteIssue(issueId) {
    if (!issueId) {
        console.error('Issue ID is required');
        return;
    }
    
    fetch(`/vote/${issueId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        const card = document.getElementById(`issue-${issueId}`);
        if (!card) {
            console.error('Issue card not found');
            return;
        }
        
        const voteSpan = card.querySelector('.vote-count');
        const btn = card.querySelector('.vote-btn');
        
        if (voteSpan) {
            voteSpan.textContent = data.votes;
        }
        
        if (btn) {
            if (data.voted) {
                btn.classList.add('voted');
            } else {
                btn.classList.remove('voted');
            }
        }
    })
    .catch(error => {
        console.error('Error voting:', error);
        showToast('Failed to vote. Please try again.', 'error');
    });
}

// ---------- DELETE ISSUE ----------
function deleteIssue(issueId) {
    if (!issueId) {
        console.error('Issue ID is required');
        return;
    }
    
    if (!confirm('Are you sure you want to delete this issue? This action cannot be undone.')) {
        return;
    }
    
    fetch(`/delete_issue/${issueId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            showToast('Issue deleted successfully!', 'success');
            // Remove the issue card from DOM
            const card = document.getElementById(`issue-${issueId}`);
            if (card) {
                card.style.transition = 'all 0.3s';
                card.style.opacity = '0';
                card.style.transform = 'translateX(-20px)';
                setTimeout(() => {
                    card.remove();
                    // Check if there are no more issues
                    const issuesList = document.querySelector('.issues-list');
                    if (issuesList && issuesList.children.length === 0) {
                        // Reload page to show empty state
                        window.location.reload();
                    }
                }, 300);
            }
        } else {
            showToast(data.error || 'Failed to delete issue', 'error');
        }
    })
    .catch(error => {
        console.error('Error deleting issue:', error);
        showToast('Failed to delete issue. Please try again.', 'error');
    });
}

// ---------- MODAL FUNCTIONS ----------
function openModal(modalId) {
    if (!modalId) return;
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.style.display = 'block';
        document.body.style.overflow = 'hidden';
    }
  }