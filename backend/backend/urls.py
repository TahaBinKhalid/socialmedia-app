from users import views as user_views
from django import views
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from rest_framework.routers import DefaultRouter
from posts.views import follow_user
from posts.views import PostViewSet, UserProfileViewSet, UserViewSet, follow_user, edit_profile  
from posts.views import get_profile_picture
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required

router = DefaultRouter()
router.register(r'posts', PostViewSet, basename='post')
router.register(r'profiles', UserProfileViewSet, basename='profile')
router.register(r'users', UserViewSet, basename='user')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('', include('users.urls')),
    path('api/follow/<str:username>/', follow_user, name='api_follow_user'),
    path('api/edit-profile/', edit_profile, name='edit_profile'),
    path('home/', user_views.home, name='home'),
    path('api/get-profile-picture/', get_profile_picture, name='get_profile_picture'),
    
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
