from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def email_verified_required(view_func):
    """Decorator that requires the user to have a verified email."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_email_verified:
            messages.warning(request, 'Please verify your email address to access this page.')
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def admin_required(view_func):
    """Decorator that restricts access to admin users only."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_admin:
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def unauthenticated_required(view_func):
    """Decorator that redirects authenticated users away from auth pages."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper
