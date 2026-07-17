from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom admin configuration for the User model."""

    list_display = (
        'email', 'username', 'first_name', 'last_name',
        'role', 'is_email_verified', 'is_active', 'created_at'
    )
    list_filter = ('role', 'is_email_verified', 'is_active', 'is_staff', 'created_at')
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering = ('-created_at',)
    list_editable = ('role', 'is_email_verified', 'is_active')

    fieldsets = (
        (None, {'fields': ('email', 'username', 'password')}),
        ('Personal Info', {
            'fields': (
                'first_name', 'last_name', 'bio', 'phone_number',
                'date_of_birth', 'profile_picture', 'address', 'city', 'country'
            )
        }),
        ('Roles & Permissions', {
            'fields': ('role', 'is_email_verified', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
        ('Important Dates', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email', 'username', 'first_name', 'last_name',
                'password1', 'password2', 'role', 'is_email_verified'
            ),
        }),
    )

    list_per_page = 25
