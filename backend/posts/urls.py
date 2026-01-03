from django import views
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from . import views, api
from .views import CreatePostView, PostFeedView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('posts.urls')),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('', include('users.urls')),
    path('test-follow/<str:username>/', views.test_follow, name='test_follow'),
    path('api/get-profile-picture/', api.get_profile_picture, name='get_profile_picture'),
    path('api/edit-profile/', api.edit_profile, name='edit_profile'),
    path('api/follow/<str:username>/', api.follow_user_api, name='follow_user_api'),
    path('api/users/', api.UserListView.as_view(), name='user_list_api'),
    path('api/posts/', CreatePostView.as_view(), name='create_post_api'),
    path('api/posts/feed/', PostFeedView.as_view(), name='post_feed_api'),
    path('api/posts/<int:pk>/like/', api.like_post_api, name='like_post_api'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)