from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView


def home_redirect(request):
    """Redirect root URL to dashboard if authenticated, else to login."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    return redirect('accounts:login')


urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('accounts/', include('allauth.urls')),

    # ─── REST API ────────────────────────────────────────────────────────────
    path('api/v1/', include('accounts.api.urls', namespace='api')),
    path('api-auth/', include('rest_framework.urls')),

    # ─── API Documentation (Swagger) ─────────────────────────────────────────
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    path('', home_redirect, name='home'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom error handlers
handler404 = 'accounts.views.error_404'
handler500 = 'accounts.views.error_500'
handler403 = 'accounts.views.error_403'
