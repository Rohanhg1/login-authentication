/**
 * Django Auth - Main JavaScript
 * Handles form validation, password strength, toggle visibility, and toast auto-dismiss
 */

document.addEventListener('DOMContentLoaded', function () {

    // ── Toast Auto-Dismiss ───────────────────────────────────────────────────
    const toasts = document.querySelectorAll('.toast');
    toasts.forEach(toast => {
        setTimeout(() => {
            toast.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(100%)';
            setTimeout(() => toast.remove(), 500);
        }, 5000);
    });

    // ── Toggle Password Visibility ───────────────────────────────────────────
    document.querySelectorAll('.toggle-password').forEach(btn => {
        btn.addEventListener('click', function () {
            const targetId = this.getAttribute('data-target');
            const input = document.getElementById(targetId);
            const icon = this.querySelector('i');

            if (input) {
                if (input.type === 'password') {
                    input.type = 'text';
                    icon.classList.replace('bi-eye', 'bi-eye-slash');
                } else {
                    input.type = 'password';
                    icon.classList.replace('bi-eye-slash', 'bi-eye');
                }
            }
        });
    });

    // ── Password Strength Meter ──────────────────────────────────────────────
    const passwordInput = document.getElementById('id_password1');
    const strengthBar = document.getElementById('strengthBar');
    const strengthText = document.getElementById('strengthText');

    if (passwordInput && strengthBar && strengthText) {
        passwordInput.addEventListener('input', function () {
            const password = this.value;
            const result = evaluatePasswordStrength(password);

            strengthBar.style.width = result.percent + '%';
            strengthBar.className = 'progress-bar ' + result.colorClass;
            strengthText.textContent = result.label;
            strengthText.className = 'form-text ' + result.textClass;
        });
    }

    function evaluatePasswordStrength(password) {
        if (!password) return { percent: 0, colorClass: '', label: '', textClass: '' };

        let score = 0;
        if (password.length >= 8) score++;
        if (password.length >= 12) score++;
        if (/[A-Z]/.test(password)) score++;
        if (/[a-z]/.test(password)) score++;
        if (/[0-9]/.test(password)) score++;
        if (/[!@#$%^&*(),.?":{}|<>]/.test(password)) score++;

        const levels = [
            { min: 0, max: 1, percent: 15, colorClass: 'bg-danger', label: 'Very Weak', textClass: 'text-danger' },
            { min: 2, max: 2, percent: 30, colorClass: 'bg-danger', label: 'Weak', textClass: 'text-danger' },
            { min: 3, max: 3, percent: 50, colorClass: 'bg-warning', label: 'Fair', textClass: 'text-warning' },
            { min: 4, max: 4, percent: 70, colorClass: 'bg-info', label: 'Good', textClass: 'text-info' },
            { min: 5, max: 5, percent: 85, colorClass: 'bg-success', label: 'Strong', textClass: 'text-success' },
            { min: 6, max: 99, percent: 100, colorClass: 'bg-success', label: 'Very Strong', textClass: 'text-success' },
        ];

        return levels.find(l => score >= l.min && score <= l.max) || levels[0];
    }

    // ── Password Match Check ─────────────────────────────────────────────────
    const password2Input = document.getElementById('id_password2');
    const matchFeedback = document.getElementById('password-match-feedback');

    if (password2Input && matchFeedback && passwordInput) {
        password2Input.addEventListener('input', function () {
            if (this.value && passwordInput.value) {
                if (this.value === passwordInput.value) {
                    matchFeedback.textContent = '✓ Passwords match';
                    matchFeedback.className = 'form-text text-success';
                } else {
                    matchFeedback.textContent = '✗ Passwords do not match';
                    matchFeedback.className = 'form-text text-danger';
                }
            } else {
                matchFeedback.textContent = '';
            }
        });
    }

    // ── Username Availability Check ──────────────────────────────────────────
    const usernameInput = document.getElementById('id_username');
    const usernameFeedback = document.getElementById('username-feedback');
    let usernameTimeout;

    if (usernameInput && usernameFeedback) {
        usernameInput.addEventListener('input', function () {
            clearTimeout(usernameTimeout);
            const username = this.value.trim();

            if (username.length < 3) {
                usernameFeedback.textContent = username.length > 0 ? 'Username must be at least 3 characters' : '';
                usernameFeedback.className = 'form-text text-warning';
                return;
            }

            usernameTimeout = setTimeout(() => {
                fetch(`/accounts/api/check-username/?username=${encodeURIComponent(username)}`)
                    .then(res => res.json())
                    .then(data => {
                        if (data.is_taken) {
                            usernameFeedback.textContent = '✗ Username is already taken';
                            usernameFeedback.className = 'form-text text-danger';
                        } else {
                            usernameFeedback.textContent = '✓ Username is available';
                            usernameFeedback.className = 'form-text text-success';
                        }
                    })
                    .catch(() => {
                        usernameFeedback.textContent = '';
                    });
            }, 500);
        });
    }

    // ── Email Availability Check ─────────────────────────────────────────────
    const emailInput = document.getElementById('id_email');
    const emailFeedback = document.getElementById('email-feedback');
    let emailTimeout;

    if (emailInput && emailFeedback) {
        emailInput.addEventListener('input', function () {
            clearTimeout(emailTimeout);
            const email = this.value.trim();

            if (!email || !email.includes('@')) {
                emailFeedback.textContent = '';
                return;
            }

            emailTimeout = setTimeout(() => {
                fetch(`/accounts/api/check-email/?email=${encodeURIComponent(email)}`)
                    .then(res => res.json())
                    .then(data => {
                        if (data.is_taken) {
                            emailFeedback.textContent = '✗ Email is already registered';
                            emailFeedback.className = 'form-text text-danger';
                        } else {
                            emailFeedback.textContent = '✓ Email is available';
                            emailFeedback.className = 'form-text text-success';
                        }
                    })
                    .catch(() => {
                        emailFeedback.textContent = '';
                    });
            }, 500);
        });
    }

    // ── Fade-in Animation on Cards ───────────────────────────────────────────
    const cards = document.querySelectorAll('.card-glass, .stat-card, .action-card');
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        setTimeout(() => {
            card.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, 100 + index * 80);
    });

    // ── Form Submit Loading State ────────────────────────────────────────────
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function () {
            const btn = this.querySelector('button[type="submit"]');
            if (btn) {
                btn.disabled = true;
                const originalHTML = btn.innerHTML;
                btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Processing...';

                // Re-enable after 10 seconds (fallback)
                setTimeout(() => {
                    btn.disabled = false;
                    btn.innerHTML = originalHTML;
                }, 10000);
            }
        });
    });

});
