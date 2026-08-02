from rest_framework import status, generics, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.conf import settings
import logging
from drf_spectacular.utils import extend_schema, OpenApiParameter, inline_serializer

from .serializers import (
    UserSerializer,
    EditProfileSerializer,
    RegisterSerializer,
    LoginSerializer,
    LogoutSerializer,
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
)
from .permissions import IsAdminUser
from ..tokens import email_verification_token

logger = logging.getLogger(__name__)
User = get_user_model()
from accounts.google_auth import verify_google_token, get_or_create_google_user


# ─── Helper Functions ────────────────────────────────────────────────────────

def _get_tokens_for_user(user):
    """Generate JWT access and refresh tokens for a user."""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def _send_verification_email_api(user):
    """Send email verification link to user (API version)."""
    token = email_verification_token.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    verification_url = f"{settings.SITE_URL}/api/v1/auth/verify-email/{uid}/{token}/"

    subject = 'Verify Your Email - Django Auth'
    message = render_to_string('emails/verification_email.html', {
        'user': user,
        'verification_url': verification_url,
    })

    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], html_message=message)
        return True
    except Exception as e:
        logger.error(f"Failed to send verification email to {user.email}: {str(e)}")
        return False


# ─── Registration ────────────────────────────────────────────────────────────

class RegisterAPIView(APIView):
    """
    Register a new user account.

    POST /api/v1/auth/register/
    Body: { email, username, first_name, last_name, password, password2 }
    """
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer

    @extend_schema(
        summary="Register a new user",
        request=RegisterSerializer,
        responses={
            201: inline_serializer(
                name='RegisterResponse',
                fields={
                    'message': serializers.CharField(),
                    'user': UserSerializer(),
                }
            )
        }
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Send verification email
        _send_verification_email_api(user)

        return Response({
            'message': 'Account created successfully! Please check your email to verify your account.',
            'user': UserSerializer(user).data,
        }, status=status.HTTP_201_CREATED)


# ─── Login ───────────────────────────────────────────────────────────────────

class LoginAPIView(APIView):
    """
    Login with email and password to get JWT tokens.

    POST /api/v1/auth/login/
    Body: { email, password }
    Returns: { access, refresh, user }
    """
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    @extend_schema(
        summary="User login",
        request=LoginSerializer,
        responses={
            200: inline_serializer(
                name='LoginResponse',
                fields={
                    'message': serializers.CharField(),
                    'tokens': inline_serializer(
                        name='TokenPair',
                        fields={
                            'access': serializers.CharField(),
                            'refresh': serializers.CharField(),
                        }
                    ),
                    'user': UserSerializer(),
                }
            )
        }
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        tokens = _get_tokens_for_user(user)

        return Response({
            'message': f'Welcome back, {user.full_name}!',
            'tokens': tokens,
            'user': UserSerializer(user).data,
        }, status=status.HTTP_200_OK)


# ─── Google Login ────────────────────────────────────────────────────────────

class GoogleLoginAPIView(APIView):
    """
    Login with Google ID Token to get JWT tokens.

    POST /api/v1/auth/google/
    Body: { id_token }
    Returns: { access, refresh, user }
    """
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Google Login",
        request=inline_serializer(
            name='GoogleLoginRequest',
            fields={'id_token': serializers.CharField()}
        ),
        responses={
            200: inline_serializer(
                name='GoogleLoginResponse',
                fields={
                    'message': serializers.CharField(),
                    'tokens': inline_serializer(
                        name='GoogleTokenPair',
                        fields={
                            'access': serializers.CharField(),
                            'refresh': serializers.CharField(),
                        }
                    ),
                    'user': UserSerializer(),
                }
            ),
            400: inline_serializer(
                name='GoogleLoginError',
                fields={'error': serializers.CharField()}
            )
        }
    )
    def post(self, request):
        id_token = request.data.get('id_token')
        if not id_token:
            return Response({'error': 'id_token is required'}, status=status.HTTP_400_BAD_REQUEST)

        user_info = verify_google_token(id_token)
        if not user_info:
            return Response({'error': 'Invalid or expired Google token'}, status=status.HTTP_400_BAD_REQUEST)

        user = get_or_create_google_user(user_info)
        if not user:
            return Response({'error': 'Failed to create user from Google token'}, status=status.HTTP_400_BAD_REQUEST)

        tokens = _get_tokens_for_user(user)

        return Response({
            'message': f'Welcome, {user.full_name}!',
            'tokens': tokens,
            'user': UserSerializer(user).data,
        }, status=status.HTTP_200_OK)


# ─── Logout ──────────────────────────────────────────────────────────────────

class LogoutAPIView(APIView):
    """
    Logout by blacklisting the refresh token.

    POST /api/v1/auth/logout/
    Body: { refresh }
    """
    permission_classes = [IsAuthenticated]
    serializer_class = LogoutSerializer

    @extend_schema(
        summary="User logout",
        request=LogoutSerializer,
        responses={
            200: inline_serializer(
                name='LogoutResponse',
                fields={'message': serializers.CharField()}
            ),
            400: inline_serializer(
                name='LogoutErrorResponse',
                fields={'error': serializers.CharField()}
            ),
        }
    )
    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            if not refresh_token:
                return Response(
                    {'error': 'Refresh token is required.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)
        except Exception:
            return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)


# ─── Email Verification ─────────────────────────────────────────────────────

class ResendVerificationAPIView(APIView):
    """
    Resend verification email.

    POST /api/v1/auth/resend-verification/
    """
    permission_classes = [IsAuthenticated]
    serializer_class = serializers.Serializer

    @extend_schema(
        summary="Resend verification email",
        request=None,
        responses={
            200: inline_serializer(
                name='ResendVerificationResponse',
                fields={'message': serializers.CharField()}
            ),
            500: inline_serializer(
                name='ResendVerificationErrorResponse',
                fields={'error': serializers.CharField()}
            ),
        }
    )
    def post(self, request):
        if request.user.is_email_verified:
            return Response(
                {'message': 'Your email is already verified.'},
                status=status.HTTP_200_OK
            )

        success = _send_verification_email_api(request.user)
        if success:
            return Response({
                'message': 'Verification email has been resent. Please check your inbox.',
            }, status=status.HTTP_200_OK)
        return Response(
            {'error': 'Could not send verification email. Please try again later.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ─── Password Management ────────────────────────────────────────────────────

class ForgotPasswordAPIView(APIView):
    """
    Request a password reset email.

    POST /api/v1/auth/forgot-password/
    Body: { email }
    """
    permission_classes = [AllowAny]
    serializer_class = ForgotPasswordSerializer

    @extend_schema(
        summary="Request password reset email",
        request=ForgotPasswordSerializer,
        responses={
            200: inline_serializer(
                name='ForgotPasswordResponse',
                fields={'message': serializers.CharField()}
            )
        }
    )
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email'].lower()

        # Always return success (don't reveal if email exists)
        try:
            user = User.objects.get(email__iexact=email)
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            reset_url = f"{settings.SITE_URL}/accounts/reset-password/{uid}/{token}/"

            subject = 'Reset Your Password - Django Auth'
            message = render_to_string('emails/password_reset_email.html', {
                'user': user,
                'reset_url': reset_url,
            })
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], html_message=message)
        except User.DoesNotExist:
            pass  # Don't reveal if email exists
        except Exception as e:
            logger.error(f"Failed to send password reset email: {str(e)}")

        return Response({
            'message': 'If an account with this email exists, a password reset link has been sent.',
        }, status=status.HTTP_200_OK)


class ResetPasswordAPIView(APIView):
    """
    Reset password using uid and token from email.

    POST /api/v1/auth/reset-password/
    Body: { uid, token, new_password, new_password2 }
    """
    permission_classes = [AllowAny]
    serializer_class = ResetPasswordSerializer

    @extend_schema(
        summary="Reset password with token",
        request=ResetPasswordSerializer,
        responses={
            200: inline_serializer(
                name='ResetPasswordResponse',
                fields={'message': serializers.CharField()}
            )
        }
    )
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'message': 'Your password has been reset successfully! Please login.',
        }, status=status.HTTP_200_OK)


class ChangePasswordAPIView(APIView):
    """
    Change password for logged-in users.

    POST /api/v1/auth/change-password/
    Body: { old_password, new_password, new_password2 }
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    @extend_schema(
        summary="Change password",
        request=ChangePasswordSerializer,
        responses={
            200: inline_serializer(
                name='ChangePasswordResponse',
                fields={'message': serializers.CharField()}
            )
        }
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'message': 'Your password has been changed successfully!',
        }, status=status.HTTP_200_OK)


# ─── Profile ────────────────────────────────────────────────────────────────

class MeAPIView(APIView):
    """
    Get or update the currently logged-in user's profile.

    GET  /api/v1/users/me/   -> returns user data
    PATCH /api/v1/users/me/  -> updates user data
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer

    @extend_schema(
        summary="Get profile of current user",
        responses={200: UserSerializer}
    )
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Update profile of current user",
        request=EditProfileSerializer,
        responses={
            200: inline_serializer(
                name='EditProfileResponse',
                fields={
                    'message': serializers.CharField(),
                    'user': UserSerializer(),
                }
            )
        }
    )
    def patch(self, request):
        serializer = EditProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'message': 'Profile updated successfully!',
            'user': UserSerializer(request.user).data,
        }, status=status.HTTP_200_OK)


# ─── Admin: User Management ─────────────────────────────────────────────────

class AdminUserListAPIView(APIView):
    """
    List all users (admin only).

    GET /api/v1/admin/users/
    """
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = UserSerializer

    @extend_schema(
        operation_id="v1_admin_users_list",
        summary="List all users (Admin only)",
        responses={
            200: inline_serializer(
                name='AdminUserListResponse',
                fields={
                    'total_users': serializers.IntegerField(),
                    'verified_users': serializers.IntegerField(),
                    'admin_users': serializers.IntegerField(),
                    'regular_users': serializers.IntegerField(),
                    'users': UserSerializer(many=True),
                }
            )
        }
    )
    def get(self, request):
        users = User.objects.all()
        serializer = UserSerializer(users, many=True)

        return Response({
            'total_users': users.count(),
            'verified_users': users.filter(is_email_verified=True).count(),
            'admin_users': users.filter(role=User.Role.ADMIN).count(),
            'regular_users': users.filter(role=User.Role.USER).count(),
            'users': serializer.data,
        }, status=status.HTTP_200_OK)


class AdminUserDetailAPIView(APIView):
    """
    Get detail of a specific user (admin only).

    GET /api/v1/admin/users/<id>/
    """
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = UserSerializer

    @extend_schema(
        operation_id="v1_admin_users_retrieve",
        summary="Get user details by ID (Admin only)",
        responses={
            200: UserSerializer,
            404: inline_serializer(
                name='UserNotFoundResponse',
                fields={'error': serializers.CharField()}
            )
        }
    )
    def get(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = UserSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AdminToggleRoleAPIView(APIView):
    """
    Toggle user role between Admin and User (admin only).

    PATCH /api/v1/admin/users/<id>/toggle-role/
    """
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = UserSerializer

    @extend_schema(
        summary="Toggle user role (Admin only)",
        request=None,
        responses={
            200: inline_serializer(
                name='AdminToggleRoleResponse',
                fields={
                    'message': serializers.CharField(),
                    'user': UserSerializer(),
                }
            ),
            400: inline_serializer(
                name='AdminToggleRoleErrorResponse',
                fields={'error': serializers.CharField()}
            ),
            404: inline_serializer(name='UserNotFoundResponse2', fields={'error': serializers.CharField()}),
        }
    )
    def patch(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if user == request.user:
            return Response(
                {'error': 'You cannot change your own role.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.role = User.Role.USER if user.role == User.Role.ADMIN else User.Role.ADMIN
        user.save()

        return Response({
            'message': f'Role for {user.full_name} changed to {user.get_role_display()}.',
            'user': UserSerializer(user).data,
        }, status=status.HTTP_200_OK)


class AdminToggleActiveAPIView(APIView):
    """
    Toggle user active status (admin only).

    PATCH /api/v1/admin/users/<id>/toggle-active/
    """
    permission_classes = [IsAuthenticated, IsAdminUser]
    serializer_class = UserSerializer

    @extend_schema(
        summary="Toggle user active status (Admin only)",
        request=None,
        responses={
            200: inline_serializer(
                name='AdminToggleActiveResponse',
                fields={
                    'message': serializers.CharField(),
                    'user': UserSerializer(),
                }
            ),
            400: inline_serializer(
                name='AdminToggleActiveErrorResponse',
                fields={'error': serializers.CharField()}
            ),
            404: inline_serializer(name='UserNotFoundResponse3', fields={'error': serializers.CharField()}),
        }
    )
    def patch(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if user == request.user:
            return Response(
                {'error': 'You cannot deactivate your own account.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.is_active = not user.is_active
        user.save()
        action = 'activated' if user.is_active else 'deactivated'

        return Response({
            'message': f'Account for {user.full_name} has been {action}.',
            'user': UserSerializer(user).data,
        }, status=status.HTTP_200_OK)


