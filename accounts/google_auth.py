from google.oauth2 import id_token
from google.auth.transport import requests
from django.conf import settings
from django.contrib.auth import get_user_model
import uuid
import requests as http_requests
from django.core.files.base import ContentFile

User = get_user_model()

def verify_google_token(token):
    """
    Verifies a Google ID token and returns the user info if valid.
    """
    try:
        idinfo = id_token.verify_oauth2_token(
            token, 
            requests.Request(), 
            settings.GOOGLE_OAUTH2_CLIENT_ID
        )
        return idinfo
    except ValueError:
        # Invalid token
        return None

def get_or_create_google_user(user_info):
    """
    Gets or creates a user based on Google user info.
    """
    email = user_info.get('email')
    if not email:
        return None
        
    first_name = user_info.get('given_name', '')
    last_name = user_info.get('family_name', '')
    picture_url = user_info.get('picture', '')

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        # Create a new user
        username_base = email.split('@')[0]
        username = f"{username_base}_{str(uuid.uuid4())[:8]}"
        
        user = User(
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            is_email_verified=True, # Google already verified it
        )
        # Set an unusable password since they login via Google
        user.set_unusable_password()
        
        # Download and save profile picture if available
        if picture_url:
            try:
                response = http_requests.get(picture_url)
                if response.status_code == 200:
                    user.profile_picture.save(
                        f"{username}_profile.jpg",
                        ContentFile(response.content),
                        save=False
                    )
            except Exception:
                pass # If picture download fails, just skip it
                
        user.save()
        
    return user
