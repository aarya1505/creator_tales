function saveSmartCalendar() {
    if (!calendarData || !calendarData.calendar || calendarData.calendar.length === 0) {
        showNotification('No calendar data to save', 'error');
        return;
    }

    const titleInput = prompt('Enter a name for this calendar:', 'My LinkedIn Calendar');
    if (!titleInput) return;

    const payload = {
        title: titleInput,
        goal: formData.goal,
        industry: formData.industry,
        experience_level: formData.experience_level,
        tone: formData.tone,
        posts_per_week: formData.posts_per_week,
        duration: formData.duration,
        calendar: calendarData.calendar,
        email_templates: calendarData.email_templates,
        missed_post_recovery: calendarData.missed_post_recovery
    };

    fetch('/save-smart-calendar', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Calendar saved successfully!', 'success');
            setTimeout(() => {
                window.location.href = `/view-smart-calendar/${data.calendar_id}`;
            }, 1500);
        } else {
            showNotification(data.message || 'Failed to save calendar', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while saving', 'error');
    });
}

function downloadCalendar() {
    if (!calendarData || !calendarData.calendar) {
        showNotification('No calendar data to download', 'error');
        return;
    }

    const dataStr = JSON.stringify(calendarData, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `linkedin-calendar-${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    
    showNotification('Calendar downloaded!', 'success');
}

function deleteCalendar(calendarId) {
    if (!confirm('Are you sure you want to delete this calendar? This action cannot be undone.')) {
        return;
    }

    fetch(`/delete-smart-calendar/${calendarId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Calendar deleted successfully!', 'success');
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            showNotification(data.message || 'Failed to delete calendar', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while deleting', 'error');
    });
}

function markAsPosted(postId) {
    updatePostStatus(postId, 'completed');
}

function markAsMissed(postId) {
    if (!confirm('Mark this post as missed?')) {
        return;
    }
    updatePostStatus(postId, 'missed');
}

function updatePostStatus(postId, status) {
    fetch(`/update-post-status/${postId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ status: status })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message, 'success');
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            showNotification(data.message || 'Failed to update status', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred', 'error');
    });
}

function generateRecoveryPost(postId) {
    fetch(`/generate-recovery-post/${postId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showRecoveryModal(data.post_content, data.topic, data.idea);
        } else {
            showNotification(data.message || 'Failed to generate recovery post', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred', 'error');
    });
}

function showRecoveryModal(postContent, topic, idea) {
    const modal = document.getElementById('recoveryModal');
    const contentDiv = document.getElementById('recoveryPostContent');
    
    contentDiv.innerHTML = `
        <div style="margin-bottom: 15px; padding-bottom: 15px; border-bottom: 1px solid var(--border-color);">
            <strong>Topic:</strong> ${topic}<br>
            <strong>Idea:</strong> ${idea}
        </div>
        <div style="white-space: pre-wrap; line-height: 1.8;">${postContent}</div>
    `;
    
    modal.style.display = 'flex';
}

function closeRecoveryModal() {
    document.getElementById('recoveryModal').style.display = 'none';
}

function copyRecoveryPost() {
    const content = document.getElementById('recoveryPostContent').innerText;
    copyToClipboard(content);
    closeRecoveryModal();
}

function copyToClipboard(text) {

    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    
    textarea.select();
    textarea.setSelectionRange(0, 99999); 
    
    try {
        document.execCommand('copy');
        showNotification('Copied to clipboard!', 'success');
    } catch (err) {
        console.error('Failed to copy:', err);
        showNotification('Failed to copy to clipboard', 'error');
    }
    
    document.body.removeChild(textarea);
}

function showNotification(message, type = 'success') {
    const existing = document.querySelector('.notification');
    if (existing) {
        existing.remove();
    }

    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    
    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}

const style = document.createElement('style');
style.textContent = `
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

function exportToCSV() {
    if (!calendarData || !calendarData.calendar) {
        showNotification('No calendar data to export', 'error');
        return;
    }

    let csv = 'Date,Day,Time,Post Type,Topic,Idea\n';
    
    calendarData.calendar.forEach(post => {
        const row = [
            post.date,
            post.day,
            post.time,
            post.post_type,
            `"${post.topic.replace(/"/g, '""')}"`,
            `"${post.idea.replace(/"/g, '""')}"`
        ].join(',');
        csv += row + '\n';
    });

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `linkedin-calendar-${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    
    showNotification('Calendar exported to CSV!', 'success');
}

function printCalendar() {
    window.print();
}

document.addEventListener('DOMContentLoaded', function() {
    const modal = document.getElementById('recoveryModal');
    if (modal) {
        modal.addEventListener('click', function(e) {
            if (e.target === modal) {
                closeRecoveryModal();
            }
        });
    }
});

const form = document.getElementById('smartCalendarForm');
if (form) {
    form.addEventListener('submit', function(e) {
        const goal = document.getElementById('goal').value;
        const industry = document.getElementById('industry').value;
        const experienceLevel = document.getElementById('experience_level').value;

        if (!goal || !industry || !experienceLevel) {
            e.preventDefault();
            showNotification('Please fill in all required fields', 'error');
            return false;
        }
    });
}

let autoSaveTimer;
function enableAutoSave() {
    const form = document.getElementById('smartCalendarForm');
    if (form) {
        form.addEventListener('input', function() {
            clearTimeout(autoSaveTimer);
            autoSaveTimer = setTimeout(() => {
                const formData = new FormData(form);
                const data = Object.fromEntries(formData);
                localStorage.setItem('smartCalendarDraft', JSON.stringify(data));
            }, 2000);
        });

        const savedData = localStorage.getItem('smartCalendarDraft');
        if (savedData) {
            const data = JSON.parse(savedData);
            Object.keys(data).forEach(key => {
                const input = form.elements[key];
                if (input) {
                    input.value = data[key];
                }
            });
        }
    }
}

document.addEventListener('DOMContentLoaded', enableAutoSave);

if (form) {
    form.addEventListener('submit', function() {
        localStorage.removeItem('smartCalendarDraft');
    });
}

function trackEvent(category, action, label) {
    if (typeof gtag !== 'undefined') {
        gtag('event', action, {
            'event_category': category,
            'event_label': label
        });
    }
}

if (form) {
    form.addEventListener('submit', function() {
        trackEvent('Smart Calendar', 'Generate', 'Calendar Generated');
    });
}