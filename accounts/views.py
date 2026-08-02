from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.contrib import messages
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.conf import settings
from django.http import JsonResponse
import logging

logger = logging.getLogger(__name__)

from .forms import (
    RegistrationForm,
    LoginForm,
    ForgotPasswordForm,
    ResetPasswordForm,
    ChangePasswordForm,
    EditProfileForm,
)
from .tokens import email_verification_token
from .decorators import unauthenticated_required, email_verified_required, admin_required
from .google_auth import verify_google_token, get_or_create_google_user
from django.views.decorators.csrf import csrf_exempt

User = get_user_model()


# ─── Registration ────────────────────────────────────────────────────────────

@unauthenticated_required
def register_view(request):
    """Handle user registration."""
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            _send_verification_email(request, user)
            messages.success(
                request,
                'Account created successfully! Please check your email to verify your account.'
            )
            return redirect('accounts:login')
    else:
        form = RegistrationForm()
    
    context = {
        'form': form,
        'google_client_id': settings.GOOGLE_OAUTH2_CLIENT_ID,
        'site_url': settings.SITE_URL,
    }
    return render(request, 'accounts/register.html', context)


# ─── Login ───────────────────────────────────────────────────────────────────

@unauthenticated_required
def login_view(request):
    """Handle user login with email."""
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.full_name}!')
            next_url = request.GET.get('next', 'accounts:dashboard')
            return redirect(next_url)
    else:
        form = LoginForm()
        
    context = {
        'form': form,
        'google_client_id': settings.GOOGLE_OAUTH2_CLIENT_ID,
        'site_url': settings.SITE_URL,
    }
    return render(request, 'accounts/login.html', context)

@csrf_exempt
@unauthenticated_required
def google_login_view(request):
    """Handle Google Login callback for Web UI."""
    if request.method == 'POST':
        # Google library can send data as form data (credential) or we can send it via JSON
        token = request.POST.get('credential') or request.POST.get('id_token')
        
        # If the request is JSON
        if not token:
            import json
            try:
                data = json.loads(request.body)
                token = data.get('credential') or data.get('id_token')
            except Exception:
                pass
                
        if not token:
            messages.error(request, 'No Google token provided.')
            return redirect('accounts:login')

        user_info = verify_google_token(token)
        if not user_info:
            messages.error(request, 'Invalid or expired Google token.')
            return redirect('accounts:login')

        user = get_or_create_google_user(user_info)
        if not user:
            messages.error(request, 'Failed to create user from Google token.')
            return redirect('accounts:login')

        login(request, user)
        messages.success(request, f'Welcome, {user.full_name}!')
        return redirect('accounts:dashboard')
        
    return redirect('accounts:login')


# ─── Logout ──────────────────────────────────────────────────────────────────

@login_required
def logout_view(request):
    """Handle user logout."""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('accounts:login')


# ─── Email Verification ─────────────────────────────────────────────────────

def _send_verification_email(request, user):
    """Send email verification link to user."""
    token = email_verification_token.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    verification_url = f"{settings.SITE_URL}/accounts/verify-email/{uid}/{token}/"

    subject = 'Verify Your Email - Django Auth'
    message = render_to_string('emails/verification_email.html', {
        'user': user,
        'verification_url': verification_url,
    })

    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], html_message=message)
    except Exception as e:
        messages.warning(request, 'Could not send verification email. Please try again later.')


def verify_email_view(request, uidb64, token):
    """Verify user's email address."""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and email_verification_token.check_token(user, token):
        user.is_email_verified = True
        user.save()
        messages.success(request, 'Your email has been verified successfully!')
        return render(request, 'accounts/email_verified.html')
    else:
        messages.error(request, 'The verification link is invalid or has expired.')
        return render(request, 'accounts/email_verified.html', {'error': True})


@login_required
def resend_verification_view(request):
    """Resend verification email."""
    if request.user.is_email_verified:
        messages.info(request, 'Your email is already verified.')
    else:
        _send_verification_email(request, request.user)
        messages.success(request, 'Verification email has been resent. Please check your inbox.')
    return redirect('accounts:dashboard')


# ─── Forgot Password ────────────────────────────────────────────────────────

@unauthenticated_required
def forgot_password_view(request):
    """Handle forgot password request."""
    if request.method == 'POST':
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].strip()
            user = User.objects.get(email__iexact=email)
            success = _send_password_reset_email(request, user)
            if success:
                messages.success(
                    request,
                    'Password reset link has been sent to your email address.'
                )
            return redirect('accounts:login')
    else:
        form = ForgotPasswordForm()
    return render(request, 'accounts/forgot_password.html', {'form': form})


def _send_password_reset_email(request, user):
    """Send password reset link to user."""
    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    reset_url = f"{settings.SITE_URL}/accounts/reset-password/{uid}/{token}/"

    subject = 'Reset Your Password - Django Auth'
    message = render_to_string('emails/password_reset_email.html', {
        'user': user,
        'reset_url': reset_url,
    })

    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], html_message=message)
        return True
    except Exception as e:
        logger.error(f"Failed to send password reset email to {user.email}: {str(e)}")
        messages.warning(request, 'Could not send reset email. Please try again later.')
        return False


# ─── Reset Password ─────────────────────────────────────────────────────────

def reset_password_view(request, uidb64, token):
    """Handle password reset with token."""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is None or not default_token_generator.check_token(user, token):
        messages.error(request, 'The password reset link is invalid or has expired.')
        return redirect('accounts:forgot_password')

    if request.method == 'POST':
        form = ResetPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your password has been reset successfully! Please login.')
            return redirect('accounts:login')
    else:
        form = ResetPasswordForm(user)

    return render(request, 'accounts/reset_password.html', {'form': form})


# ─── Change Password ────────────────────────────────────────────────────────

@login_required
def change_password_view(request):
    """Handle password change for logged-in users."""
    if request.method == 'POST':
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password has been changed successfully!')
            return redirect('accounts:profile')
    else:
        form = ChangePasswordForm(request.user)
    return render(request, 'accounts/change_password.html', {'form': form})


# ─── Dashboard ───────────────────────────────────────────────────────────────

@login_required
def dashboard_view(request):
    """User dashboard — main authenticated landing page."""
    context = {
        'total_users': User.objects.count() if request.user.is_admin else None,
        'verified_users': User.objects.filter(is_email_verified=True).count() if request.user.is_admin else None,
    }
    return render(request, 'accounts/dashboard.html', context)


# ─── Profile ────────────────────────────────────────────────────────────────

@login_required
def profile_view(request):
    """Display user profile."""
    return render(request, 'accounts/profile.html', {'profile_user': request.user})


@login_required
def edit_profile_view(request):
    """Edit user profile information."""
    if request.method == 'POST':
        form = EditProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('accounts:profile')
    else:
        form = EditProfileForm(instance=request.user)
    return render(request, 'accounts/edit_profile.html', {'form': form})


# ─── Protected Pages ────────────────────────────────────────────────────────

@login_required
@email_verified_required
def protected_page_view(request):
    """Example protected page requiring email verification."""
    return render(request, 'accounts/protected.html')


@login_required
@admin_required
def admin_panel_view(request):
    """Admin panel with user management."""
    users = User.objects.all()
    context = {
        'users': users,
        'total_users': users.count(),
        'verified_users': users.filter(is_email_verified=True).count(),
        'admin_users': users.filter(role=User.Role.ADMIN).count(),
        'regular_users': users.filter(role=User.Role.USER).count(),
    }
    return render(request, 'accounts/admin_panel.html', context)


@login_required
@admin_required
def admin_toggle_role(request, user_id):
    """Toggle user role between admin and user."""
    user = get_object_or_404(User, pk=user_id)
    if user == request.user:
        messages.error(request, 'You cannot change your own role.')
    else:
        user.role = User.Role.USER if user.role == User.Role.ADMIN else User.Role.ADMIN
        user.save()
        messages.success(request, f"Role for {user.full_name} changed to {user.get_role_display()}.")
    return redirect('accounts:admin_panel')


@login_required
@admin_required
def admin_toggle_active(request, user_id):
    """Toggle user active status."""
    user = get_object_or_404(User, pk=user_id)
    if user == request.user:
        messages.error(request, 'You cannot deactivate your own account.')
    else:
        user.is_active = not user.is_active
        user.save()
        status = 'activated' if user.is_active else 'deactivated'
        messages.success(request, f"Account for {user.full_name} has been {status}.")
    return redirect('accounts:admin_panel')


@login_required
@admin_required
def admin_delete_user(request, user_id):
    """Delete a user account."""
    user = get_object_or_404(User, pk=user_id)
    if user == request.user:
        messages.error(request, 'You cannot delete your own account.')
    else:
        name = user.full_name
        user.delete()
        messages.success(request, f"User {name} has been deleted.")
    return redirect('accounts:admin_panel')


# ─── API Endpoint ────────────────────────────────────────────────────────────

def check_username(request):
    """AJAX endpoint to check username availability."""
    username = request.GET.get('username', '')
    is_taken = User.objects.filter(username=username).exists()
    return JsonResponse({'is_taken': is_taken})


def check_email(request):
    """AJAX endpoint to check email availability."""
    email = request.GET.get('email', '').lower()
    is_taken = User.objects.filter(email=email).exists()
    return JsonResponse({'is_taken': is_taken})


# ─── Error Handlers ─────────────────────────────────────────────────────────

def error_404(request, exception):
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    return render(request, 'errors/500.html', status=500)


def error_403(request, exception):
    return render(request, 'errors/403.html', status=403)
