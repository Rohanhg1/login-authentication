from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

User = get_user_model()


class EmailBackend(ModelBackend):
    """Authenticate using username, email, and password."""

    def authenticate(self, request, username=None, email=None, password=None, **kwargs):
        if not username or not email:
            return None

        # Query for user matching BOTH username and email
        try:
            user = User.objects.get(username__iexact=username, email__iexact=email)
        except User.DoesNotExist:
            return None
        except User.MultipleObjectsReturned:
            # Should not happen since username is unique, but just in case
            user = User.objects.filter(username__iexact=username, email__iexact=email).first()

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
