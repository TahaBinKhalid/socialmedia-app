from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User
from .models import Post, Like, Comment, UserProfile
from .serializers import PostSerializer, CommentSerializer, UserProfileSerializer, UserSerializer
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.core.files.storage import default_storage
import json

class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        # Return all posts (for feed) or filter as needed
        return Post.objects.all().order_by('-created_at')
    
    def perform_create(self, serializer):
        # Important: Assign the current user to the post
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def like(self, request, pk=None):
        post = self.get_object()
        like, created = Like.objects.get_or_create(
            user=request.user,
            post=post
        )
        
        if not created:
            like.delete()
            return Response({'status': 'unliked', 'liked': False})
        
        return Response({'status': 'liked', 'liked': True})
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def comment(self, request, pk=None):
        post = self.get_object()
        comment = Comment.objects.create(
            user=request.user,
            post=post,
            content=request.data.get('content', '')
        )
        serializer = CommentSerializer(comment)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def feed(self, request):
        # Get users that the current user follows
        following_users = request.user.profile.followers.all()
        
        # Get posts from followed users and current user
        posts = Post.objects.filter(
            user__in=following_users
        ) | Post.objects.filter(
            user=request.user
        )
        
        posts = posts.distinct().order_by('-created_at')
        page = self.paginate_queryset(posts)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(posts, many=True, context={'request': request})
        return Response(serializer.data)

class UserProfileViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        return UserProfile.objects.all()
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def follow(self, request, pk=None):
        profile = self.get_object()
        
        if profile.user == request.user:
            return Response(
                {'error': 'You cannot follow yourself'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if request.user in profile.followers.all():
            profile.followers.remove(request.user)
            return Response({'status': 'unfollowed', 'following': False})
        else:
            profile.followers.add(request.user)
            return Response({'status': 'followed', 'following': True})
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my_profile(self, request):
        profile = request.user.profile
        serializer = self.get_serializer(profile)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def posts(self, request, pk=None):
        profile = self.get_object()
        posts = Post.objects.filter(user=profile.user).order_by('-created_at')
        page = self.paginate_queryset(posts)
        
        if page is not None:
            serializer = PostSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        
        serializer = PostSerializer(posts, many=True, context={'request': request})
        return Response(serializer.data)

class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def follow_user(request, username):
    try:
        user_to_follow = User.objects.get(username=username)
        
        if user_to_follow == request.user:
            return Response({'success': False, 'error': 'Cannot follow yourself'}, status=400)
        
        profile = user_to_follow.profile
        
        # Check if already following
        is_following = request.user in profile.followers.all()
        
        if is_following:
            # Unfollow
            profile.followers.remove(request.user)
            following = False
        else:
            # Follow
            profile.followers.add(request.user)
            following = True
        
        follower_count = profile.followers.count()
        
        return Response({
            'success': True,
            'following': following,
            'follower_count': follower_count,
            'message': f'You are now {"following" if following else "not following"} {username}'
        })
        
    except User.DoesNotExist:
        return Response({'success': False, 'error': 'User not found'}, status=404)    
    


# In backend/posts/views.py
@api_view(['GET'])
def test_follow(request, username):
    user = User.objects.get(username=username)
    profile = user.profile
    
    return Response({
        'username': user.username,
        'follower_count': profile.followers.count(),
        'followers': [u.username for u in profile.followers.all()],
        'is_followed_by_current_user': request.user in profile.followers.all() if request.user.is_authenticated else False
    })    


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def edit_profile(request):
    """Update user profile"""
    try:
        profile = request.user.profile
        
        # Handle JSON data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
            bio = data.get('bio', profile.bio)
            
            # Update bio
            profile.bio = bio
            profile.save()
            
            return Response({
                'success': True,
                'message': 'Profile updated successfully',
                'profile': {
                    'bio': profile.bio,
                    'profile_picture': profile.profile_picture.url if profile.profile_picture else None
                }
            })
        
        # Handle form data (for file uploads)
        elif 'multipart/form-data' in request.content_type:
            bio = request.POST.get('bio', profile.bio)
            profile_picture = request.FILES.get('profile_picture')
            
            # Update bio
            profile.bio = bio
            
            # Update profile picture if provided
            if profile_picture:
                # Delete old picture if not default
                if profile.profile_picture and 'default.png' not in profile.profile_picture.name:
                    default_storage.delete(profile.profile_picture.path)
                profile.profile_picture = profile_picture
            
            profile.save()
            
            return Response({
                'success': True,
                'message': 'Profile updated successfully',
                'profile': {
                    'bio': profile.bio,
                    'profile_picture': profile.profile_picture.url
                }
            })
        
        else:
            return Response({
                'success': False,
                'error': 'Unsupported content type'
            }, status=400)
            
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=400)
    

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required

@login_required
def get_profile_picture(request):
    """API endpoint to get the current user's profile picture"""
    user = request.user
    profile = user.profile
    
    if profile.profile_picture:
        # Return absolute URL
        profile_picture_url = profile.profile_picture.url
        if not profile_picture_url.startswith('http'):
            # Make it an absolute URL
            profile_picture_url = request.build_absolute_uri(profile_picture_url)
        
        return JsonResponse({
            'profile_picture': profile_picture_url
        })
    else:
        return JsonResponse({
            'profile_picture': None
        }, status=200)   