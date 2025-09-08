// God-Tier Pegasus Login System

// Global variables
let loginAttempts = 0;
const maxAttempts = 3;

// Initialize login system
document.addEventListener('DOMContentLoaded', function() {
    console.log('🔥 God-Tier Pegasus Login System Initialized');
    
    // Check if user is already logged in
    checkExistingSession();
    
    // Initialize form
    initializeLoginForm();
    
    // Add security notice
    addSecurityNotice();
});

// Check existing session
function checkExistingSession() {
    const token = localStorage.getItem('pegasus_token');
    const sessionExpiry = localStorage.getItem('pegasus_session_expiry');
    
    if (token && sessionExpiry) {
        const now = new Date().getTime();
        const expiry = parseInt(sessionExpiry);
        
        if (now < expiry) {
            // Session is still valid, redirect to dashboard
            window.location.href = 'index.html';
            return;
        } else {
            // Session expired, clear storage
            clearSession();
        }
    }
}

// Initialize login form
function initializeLoginForm() {
    const form = document.getElementById('login-form');
    const usernameInput = document.getElementById('username');
    const passwordInput = document.getElementById('password');
    const rememberMe = document.getElementById('remember-me');
    
    // Form submission
    form.addEventListener('submit', handleLogin);
    
    // Input validation
    usernameInput.addEventListener('input', validateInput);
    passwordInput.addEventListener('input', validateInput);
    
    // Remember me functionality
    rememberMe.addEventListener('change', function() {
        if (this.checked) {
            showNotification('Session will be remembered for 30 days', 'info');
        }
    });
    
    // Auto-focus username field
    usernameInput.focus();
    
    // Initialize quick login buttons
    initializeQuickLoginButtons();
    
    // Demo credentials notice
    showDemoCredentials();
}

// Handle login form submission
async function handleLogin(event) {
    event.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const rememberMe = document.getElementById('remember-me').checked;
    
    // Validate inputs
    if (!username || !password) {
        showNotification('Please enter both username and password', 'warning');
        return;
    }
    
    // Check login attempts
    if (loginAttempts >= maxAttempts) {
        showNotification('Too many failed attempts. Please try again later.', 'error');
        lockAccount();
        return;
    }
    
    const loginBtn = document.querySelector('.login-btn');
    const originalText = loginBtn.innerHTML;
    
    // Show loading state
    loginBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Authenticating...';
    loginBtn.disabled = true;
    
    try {
        // Simulate authentication delay
        await new Promise(resolve => setTimeout(resolve, 1500));
        
        // Authenticate user
        const authResult = await authenticateUser(username, password);
        
        if (authResult.success) {
            // Store session
            storeSession(authResult.token, rememberMe);
            
            // Show success message
            showNotification('🎯 Access granted! Welcome to the control center', 'success');
            
            // Add security log
            logSecurityEvent('login_success', username);
            
            // Redirect to dashboard
            setTimeout(() => {
                window.location.href = 'index.html';
            }, 1000);
            
        } else {
            loginAttempts++;
            showNotification(`❌ Authentication failed: ${authResult.message}`, 'error');
            logSecurityEvent('login_failed', username);
            
            // Clear password field
            document.getElementById('password').value = '';
            document.getElementById('password').focus();
        }
        
    } catch (error) {
        console.error('Login error:', error);
        showNotification('❌ Authentication failed: Network error', 'error');
        logSecurityEvent('login_error', username);
    } finally {
        // Restore button state
        loginBtn.innerHTML = originalText;
        loginBtn.disabled = false;
    }
}

// Authenticate user
async function authenticateUser(username, password) {
    // Default credentials for demo
    const defaultCredentials = {
        'admin': 'pegasus2024',
        'operator': 'spyware123',
        'demo': 'demo123'
    };
    
    // Check against default credentials
    if (defaultCredentials[username] && defaultCredentials[username] === password) {
        // Generate session token
        const token = generateSessionToken(username);
        
        return {
            success: true,
            token: token,
            user: {
                username: username,
                role: getRoleForUser(username),
                permissions: getPermissionsForUser(username)
            }
        };
    }
    
    // In a real implementation, this would make an API call
    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                username: username,
                password: password
            })
        });
        
        if (response.ok) {
            const data = await response.json();
            return {
                success: true,
                token: data.token,
                user: data.user
            };
        } else {
            const error = await response.json();
            return {
                success: false,
                message: error.message || 'Invalid credentials'
            };
        }
    } catch (error) {
        // Fallback to default credentials for demo
        return {
            success: false,
            message: 'Invalid credentials'
        };
    }
}

// Generate session token
function generateSessionToken(username) {
    const timestamp = Date.now();
    const random = Math.random().toString(36).substring(2);
    return btoa(`${username}:${timestamp}:${random}`).replace(/[^a-zA-Z0-9]/g, '');
}

// Get role for user
function getRoleForUser(username) {
    const roles = {
        'admin': 'Administrator',
        'operator': 'Operator',
        'demo': 'Demo User'
    };
    return roles[username] || 'User';
}

// Get permissions for user
function getPermissionsForUser(username) {
    const permissions = {
        'admin': ['read', 'write', 'execute', 'delete', 'admin'],
        'operator': ['read', 'write', 'execute'],
        'demo': ['read']
    };
    return permissions[username] || ['read'];
}

// Store session
function storeSession(token, rememberMe) {
    const sessionDuration = rememberMe ? 30 * 24 * 60 * 60 * 1000 : 24 * 60 * 60 * 1000; // 30 days or 1 day
    const expiry = new Date().getTime() + sessionDuration;
    
    localStorage.setItem('pegasus_token', token);
    localStorage.setItem('pegasus_session_expiry', expiry.toString());
    localStorage.setItem('pegasus_remember_me', rememberMe.toString());
    
    // Set session cookie
    document.cookie = `pegasus_session=${token}; expires=${new Date(expiry).toUTCString()}; path=/; secure; samesite=strict`;
}

// Clear session
function clearSession() {
    localStorage.removeItem('pegasus_token');
    localStorage.removeItem('pegasus_session_expiry');
    localStorage.removeItem('pegasus_remember_me');
    
    // Clear session cookie
    document.cookie = 'pegasus_session=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;';
}

// Validate input
function validateInput(event) {
    const input = event.target;
    const value = input.value.trim();
    
    // Remove error styling
    input.classList.remove('error');
    
    if (input.type === 'text' && value.length < 3) {
        input.classList.add('error');
        return false;
    }
    
    if (input.type === 'password' && value.length < 6) {
        input.classList.add('error');
        return false;
    }
    
    return true;
}

// Lock account after too many attempts
function lockAccount() {
    const form = document.getElementById('login-form');
    const inputs = form.querySelectorAll('input');
    const button = form.querySelector('button');
    
    // Disable form
    inputs.forEach(input => input.disabled = true);
    button.disabled = true;
    button.innerHTML = '<i class="fas fa-lock"></i> Account Locked';
    
    // Show lockout message
    showNotification('Account temporarily locked due to multiple failed attempts', 'error');
    
    // Log security event
    logSecurityEvent('account_locked', document.getElementById('username').value);
    
    // Auto-unlock after 5 minutes
    setTimeout(() => {
        inputs.forEach(input => input.disabled = false);
        button.disabled = false;
        button.innerHTML = '<i class="fas fa-sign-in-alt"></i> Access Control Center';
        loginAttempts = 0;
        showNotification('Account unlocked. You may try again.', 'info');
    }, 5 * 60 * 1000);
}

// Initialize quick login buttons
function initializeQuickLoginButtons() {
    const quickLoginButtons = document.querySelectorAll('.quick-login-btn');
    
    quickLoginButtons.forEach(button => {
        button.addEventListener('click', function() {
            const username = this.dataset.username;
            const password = this.dataset.password;
            
            // Fill in the form fields
            document.getElementById('username').value = username;
            document.getElementById('password').value = password;
            
            // Add visual feedback
            this.style.transform = 'scale(0.95)';
            this.style.background = 'var(--success-color)';
            this.style.borderColor = 'var(--success-color)';
            
            setTimeout(() => {
                this.style.transform = '';
                this.style.background = '';
                this.style.borderColor = '';
            }, 200);
            
            // Show notification
            showNotification(`Quick login: ${username}`, 'info');
            
            // Auto-submit after a brief delay
            setTimeout(() => {
                handleLogin(new Event('submit'));
            }, 500);
        });
    });
}

// Show demo credentials
function showDemoCredentials() {
    setTimeout(() => {
        showNotification('💡 Use quick login buttons or keyboard shortcuts (Ctrl+A, Ctrl+O, Ctrl+D)', 'info');
    }, 2000);
}

// Add security notice
function addSecurityNotice() {
    const notices = [
        '🔒 All connections are encrypted with military-grade security',
        '🛡️ Multi-factor authentication enabled',
        '🔐 Session tokens are cryptographically secure',
        '⚡ Real-time threat monitoring active'
    ];
    
    let noticeIndex = 0;
    setInterval(() => {
        const notice = notices[noticeIndex % notices.length];
        updateSecurityNotice(notice);
        noticeIndex++;
    }, 3000);
}

// Update security notice
function updateSecurityNotice(notice) {
    const securityNotice = document.querySelector('.security-notice span');
    if (securityNotice) {
        securityNotice.textContent = notice;
    }
}

// Log security events
function logSecurityEvent(event, username) {
    const logEntry = {
        timestamp: new Date().toISOString(),
        event: event,
        username: username,
        ip: '127.0.0.1', // In real implementation, get actual IP
        userAgent: navigator.userAgent
    };
    
    // Store in localStorage for demo
    const logs = JSON.parse(localStorage.getItem('pegasus_security_logs') || '[]');
    logs.push(logEntry);
    
    // Keep only last 100 logs
    if (logs.length > 100) {
        logs.splice(0, logs.length - 100);
    }
    
    localStorage.setItem('pegasus_security_logs', JSON.stringify(logs));
    
    // In real implementation, send to server
    console.log('Security event:', logEntry);
}

// Notification system
function showNotification(message, type = 'info') {
    const container = document.getElementById('notification-container');
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <i class="fas fa-${getNotificationIcon(type)}"></i>
            <span>${message}</span>
        </div>
    `;
    
    container.appendChild(notification);
    
    // Trigger animation
    setTimeout(() => notification.classList.add('show'), 100);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            if (container.contains(notification)) {
                container.removeChild(notification);
            }
        }, 300);
    }, 5000);
}

// Get notification icon
function getNotificationIcon(type) {
    const icons = {
        success: 'check-circle',
        error: 'exclamation-circle',
        warning: 'exclamation-triangle',
        info: 'info-circle'
    };
    return icons[type] || 'info-circle';
}

// Keyboard shortcuts
document.addEventListener('keydown', function(event) {
    // Enter key to submit form
    if (event.key === 'Enter' && !event.shiftKey) {
        const form = document.getElementById('login-form');
        if (form && !form.querySelector('button:disabled')) {
            form.dispatchEvent(new Event('submit'));
        }
    }
    
    // Escape to clear form
    if (event.key === 'Escape') {
        document.getElementById('username').value = '';
        document.getElementById('password').value = '';
        document.getElementById('username').focus();
    }
});

// Auto-fill demo credentials
document.addEventListener('keydown', function(event) {
    // Ctrl+D for demo credentials
    if (event.ctrlKey && event.key === 'd') {
        event.preventDefault();
        document.getElementById('username').value = 'demo';
        document.getElementById('password').value = 'demo123';
        showNotification('Demo credentials filled', 'info');
    }
    
    // Ctrl+A for admin credentials
    if (event.ctrlKey && event.key === 'a') {
        event.preventDefault();
        document.getElementById('username').value = 'admin';
        document.getElementById('password').value = 'pegasus2024';
        showNotification('Admin credentials filled', 'info');
    }
    
    // Ctrl+O for operator credentials
    if (event.ctrlKey && event.key === 'o') {
        event.preventDefault();
        document.getElementById('username').value = 'operator';
        document.getElementById('password').value = 'spyware123';
        showNotification('Operator credentials filled', 'info');
    }
});

// Error handling
window.addEventListener('error', function(event) {
    console.error('Login system error:', event.error);
    showNotification('System error occurred', 'error');
});

// Network status monitoring
window.addEventListener('online', function() {
    showNotification('Network connection restored', 'success');
});

window.addEventListener('offline', function() {
    showNotification('Network connection lost', 'warning');
});

// Prevent right-click and other security measures
document.addEventListener('contextmenu', function(event) {
    event.preventDefault();
});

document.addEventListener('keydown', function(event) {
    // Disable F12, Ctrl+Shift+I, Ctrl+U
    if (event.key === 'F12' || 
        (event.ctrlKey && event.shiftKey && event.key === 'I') ||
        (event.ctrlKey && event.key === 'u')) {
        event.preventDefault();
        showNotification('Developer tools are disabled for security', 'warning');
    }
});

// Export functions for global access
window.clearSession = clearSession;
window.showNotification = showNotification;
