from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views
from . import social_views

app_name = 'api'

urlpatterns = [
    # ─── Auth ────────────────────────────────────────────────────────────────
    path('auth/register/', views.RegisterAPIView.as_view(), name='register'),
    path('auth/login/', views.LoginAPIView.as_view(), name='login'),
    
    # ─── Social Auth ─────────────────────────────────────────────────────────
    path('auth/social/google/', social_views.GoogleLogin.as_view(), name='google_login'),
    path('auth/social/github/', social_views.GitHubLogin.as_view(), name='github_login'),
    path('auth/social/apple/', social_views.AppleLogin.as_view(), name='apple_login'),

    path('auth/logout/', views.LogoutAPIView.as_view(), name='logout'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # ─── Email Verification ──────────────────────────────────────────────────
    path('auth/resend-verification/', views.ResendVerificationAPIView.as_view(), name='resend_verification'),

    # ─── Password Management ─────────────────────────────────────────────────
    path('auth/forgot-password/', views.ForgotPasswordAPIView.as_view(), name='forgot_password'),
    path('auth/reset-password/', views.ResetPasswordAPIView.as_view(), name='reset_password'),
    path('auth/change-password/', views.ChangePasswordAPIView.as_view(), name='change_password'),

    # ─── Profile ─────────────────────────────────────────────────────────────
    path('users/me/', views.MeAPIView.as_view(), name='me'),

    # ─── Admin: User Management ──────────────────────────────────────────────
    path('admin/users/', views.AdminUserListAPIView.as_view(), name='admin_user_list'),
    path('admin/users/<uuid:user_id>/', views.AdminUserDetailAPIView.as_view(), name='admin_user_detail'),
    path('admin/users/<uuid:user_id>/toggle-role/', views.AdminToggleRoleAPIView.as_view(), name='admin_toggle_role'),
    path('admin/users/<uuid:user_id>/toggle-active/', views.AdminToggleActiveAPIView.as_view(), name='admin_toggle_active'),
]
