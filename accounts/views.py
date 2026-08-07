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
from django.utils import timezone
import logging
import random
import string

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

from django.views.decorators.csrf import csrf_exempt

User = get_user_model()


# ─── Registration ────────────────────────────────────────────────────────────

@unauthenticated_required
def register_view(request):
    """Handle user registration — send OTP to email for verification."""
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Generate OTP and store in session for email verification
            otp = _generate_otp()
            request.session['otp_user_id'] = str(user.pk)
            request.session['otp_code'] = otp
            request.session['otp_created_at'] = timezone.now().isoformat()
            request.session['otp_purpose'] = 'registration'
            _send_otp_email(user, otp)
            messages.success(
                request,
                'Account created! Please check your email for the OTP to verify your account.'
            )
            return redirect('accounts:otp_verify')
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
    """Handle user login with 3-credentials — trigger 2FA email OTP."""
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            
            # Generate 2FA OTP
            otp = _generate_otp()
            request.session['login_2fa_user_id'] = str(user.pk)
            request.session['login_2fa_otp'] = otp
            request.session['login_2fa_created_at'] = timezone.now().isoformat()
            
            # Save the 'next' URL if present to redirect after 2FA
            next_url = request.GET.get('next', '')
            if next_url:
                request.session['login_2fa_next_url'] = next_url
                
            _send_otp_email(user, otp)
            
            messages.info(request, 'Please enter the 2FA code sent to your email.')
            return redirect('accounts:login_2fa_verify')
    else:
        form = LoginForm()
        
    context = {
        'form': form,
        'google_client_id': settings.GOOGLE_OAUTH2_CLIENT_ID,
        'site_url': settings.SITE_URL,
    }
    return render(request, 'accounts/login.html', context)


@unauthenticated_required
def login_2fa_verify_view(request):
    """Verify the 2FA OTP code entered by the user during login."""
    user_id = request.session.get('login_2fa_user_id')
    if not user_id:
        messages.error(request, 'Session expired. Please log in again.')
        return redirect('accounts:login')

    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        messages.error(request, 'User not found. Please log in again.')
        return redirect('accounts:login')

    if request.method == 'POST':
        entered_otp = request.POST.get('otp', '').strip()
        stored_otp = request.session.get('login_2fa_otp', '')
        created_at_str = request.session.get('login_2fa_created_at', '')

        # Check expiry (5 minutes)
        expired = False
        if created_at_str:
            created_at = timezone.datetime.fromisoformat(created_at_str)
            if timezone.is_naive(created_at):
                created_at = timezone.make_aware(created_at)
            expired = (timezone.now() - created_at).total_seconds() > 300

        if expired:
            messages.error(request, 'Your 2FA code has expired. Please request a new one.')
        elif entered_otp == stored_otp:
            # Clear OTP session data
            request.session.pop('login_2fa_otp', None)
            request.session.pop('login_2fa_user_id', None)
            request.session.pop('login_2fa_created_at', None)
            next_url = request.session.pop('login_2fa_next_url', '')

            # Log the user in
            login(request, user, backend='accounts.backends.EmailBackend')
            messages.success(request, f'Welcome back, {user.full_name}!')
            
            return redirect(next_url if next_url else 'accounts:dashboard')
        else:
            messages.error(request, 'Invalid 2FA code. Please try again.')

    context = {
        'masked_email': _mask_email(user.email),
    }
    return render(request, 'accounts/login_2fa.html', context)


@unauthenticated_required
def login_2fa_resend_view(request):
    """Resend a fresh 2FA OTP to the user's email during login."""
    if request.method == 'POST':
        user_id = request.session.get('login_2fa_user_id')
        if not user_id:
            messages.error(request, 'Session expired. Please log in again.')
            return redirect('accounts:login')
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return redirect('accounts:login')

        otp = _generate_otp()
        request.session['login_2fa_otp'] = otp
        request.session['login_2fa_created_at'] = timezone.now().isoformat()
        _send_otp_email(user, otp)
        messages.success(request, 'A new 2FA code has been sent to your email.')

    return redirect('accounts:login_2fa_verify')


# ─── OTP Helpers ─────────────────────────────────────────────────────────────

def _generate_otp():
    """Generate a secure 6-digit numeric OTP."""
    return ''.join(random.choices(string.digits, k=6))


def _send_otp_email(user, otp):
    """Send the OTP code to the user's email for account verification."""
    subject = 'Your Account Verification Code - Django Auth'
    message = render_to_string('emails/otp_email.html', {
        'user': user,
        'otp': otp,
    })
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], html_message=message)
    except Exception as e:
        logger.error(f'Failed to send OTP email to {user.email}: {e}')


def _mask_email(email):
    """Mask email for display, e.g. r***@gmail.com."""
    local, domain = email.split('@', 1)
    masked_local = local[0] + '***' if len(local) > 1 else '***'
    return f'{masked_local}@{domain}'


# ─── OTP Verify ──────────────────────────────────────────────────────────────

def otp_verify_view(request):
    """Verify the OTP code entered by the user during registration."""
    user_id = request.session.get('otp_user_id')
    if not user_id:
        messages.error(request, 'Session expired. Please register again.')
        return redirect('accounts:register')

    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        messages.error(request, 'User not found. Please register again.')
        return redirect('accounts:register')

    if request.method == 'POST':
        entered_otp = request.POST.get('otp', '').strip()
        stored_otp = request.session.get('otp_code', '')
        created_at_str = request.session.get('otp_created_at', '')

        # Check expiry (5 minutes)
        expired = False
        if created_at_str:
            created_at = timezone.datetime.fromisoformat(created_at_str)
            if timezone.is_naive(created_at):
                created_at = timezone.make_aware(created_at)
            expired = (timezone.now() - created_at).total_seconds() > 300

        if expired:
            messages.error(request, 'Your OTP has expired. Please request a new one.')
        elif entered_otp == stored_otp:
            # Clear OTP session data
            request.session.pop('otp_code', None)
            request.session.pop('otp_user_id', None)
            request.session.pop('otp_created_at', None)
            request.session.pop('otp_purpose', None)
            # Mark email as verified
            user.is_email_verified = True
            user.save()
            messages.success(request, 'Your email has been verified successfully! Please log in.')
            return redirect('accounts:login')
        else:
            messages.error(request, 'Invalid OTP code. Please try again.')

    context = {
        'masked_email': _mask_email(user.email),
    }
    return render(request, 'accounts/otp_verify.html', context)


def otp_resend_view(request):
    """Resend a fresh OTP to the user's email during registration."""
    if request.method == 'POST':
        user_id = request.session.get('otp_user_id')
        if not user_id:
            messages.error(request, 'Session expired. Please register again.')
            return redirect('accounts:register')
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return redirect('accounts:register')

        otp = _generate_otp()
        request.session['otp_code'] = otp
        request.session['otp_created_at'] = timezone.now().isoformat()
        _send_otp_email(user, otp)
        messages.success(request, 'A new OTP has been sent to your email.')

    return redirect('accounts:otp_verify')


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
    """AJAX endpoint to check email availability (max 3 accounts per email)."""
    email = request.GET.get('email', '').lower()
    count = User.objects.filter(email=email).count()
    is_taken = count >= 3
    return JsonResponse({'is_taken': is_taken, 'count': count, 'remaining': max(0, 3 - count)})


# ─── Error Handlers ─────────────────────────────────────────────────────────

def error_404(request, exception):
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    return render(request, 'errors/500.html', status=500)


def error_403(request, exception):
    return render(request, 'errors/403.html', status=403)
