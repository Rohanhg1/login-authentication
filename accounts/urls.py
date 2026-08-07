from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('login-2fa/', views.login_2fa_verify_view, name='login_2fa_verify'),
    path('login-2fa-resend/', views.login_2fa_resend_view, name='login_2fa_resend'),
    path('otp-verify/', views.otp_verify_view, name='otp_verify'),
    path('otp-resend/', views.otp_resend_view, name='otp_resend'),

    path('logout/', views.logout_view, name='logout'),

    # Email Verification
    path('verify-email/<str:uidb64>/<str:token>/', views.verify_email_view, name='verify_email'),
    path('resend-verification/', views.resend_verification_view, name='resend_verification'),

    # Password Management
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('reset-password/<str:uidb64>/<str:token>/', views.reset_password_view, name='reset_password'),
    path('change-password/', views.change_password_view, name='change_password'),

    # Dashboard & Profile
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),

    # Protected & Admin
    path('protected/', views.protected_page_view, name='protected'),
    path('admin-panel/', views.admin_panel_view, name='admin_panel'),
    path('admin-panel/toggle-role/<uuid:user_id>/', views.admin_toggle_role, name='admin_toggle_role'),
    path('admin-panel/toggle-active/<uuid:user_id>/', views.admin_toggle_active, name='admin_toggle_active'),
    path('admin-panel/delete-user/<uuid:user_id>/', views.admin_delete_user, name='admin_delete_user'),

    # AJAX API
    path('api/check-username/', views.check_username, name='check_username'),
    path('api/check-email/', views.check_email, name='check_email'),
]
