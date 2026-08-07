from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

User = get_user_model()


class EmailBackend(ModelBackend):
    """Authenticate using email address or username."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        login_id = username or kwargs.get('email')
        if not login_id:
            return None

        # Use filter() to support multiple accounts per email/username
        users = User.objects.filter(Q(email__iexact=login_id) | Q(username__iexact=login_id))
        for user in users:
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
