from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from posts.models import Post, UserProfile
import json

# def home(request):
#     if request.user.is_authenticated:
#         return redirect('feed')
#     return render(request, 'home.html')

def home(request):
    return render(request, 'home.html')

# custom form with email:
def register_view(request):
    if request.method == 'POST':
        # Get data from form
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        
        # Validation
        errors = []
        
        if not username:
            errors.append('Username is required')
        elif User.objects.filter(username=username).exists():
            errors.append('Username already exists')
        
        if not email:
            errors.append('Email is required')
        elif User.objects.filter(email=email).exists():
            errors.append('Email already exists')
        
        if not password1:
            errors.append('Password is required')
        elif len(password1) < 8:
            errors.append('Password must be at least 8 characters')
        
        if password1 != password2:
            errors.append('Passwords do not match')
        
        if not errors:
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1
            )
            
            # Log the user in
            login(request, user)
            
            # Redirect to feed
            return redirect('feed')
        
        # If there are errors, show them
        return render(request, 'register.html', {
            'errors': errors,
            'username': username,
            'email': email
        })
    
    # GET request
    return render(request, 'register.html')

@login_required
def feed(request):
    # Get posts from users that the current user follows PLUS current user's own posts
    following_users = request.user.profile.followers.all()
    
    # Include current user in the list
    all_users_to_show = list(following_users) + [request.user]
    
    # Get posts from these users
    posts = Post.objects.filter(user__in=all_users_to_show).order_by('-created_at')
    
    return render(request, 'feed.html', {
        'user': request.user,
        'posts': posts
    })

@login_required
def profile(request, username):
    try:
        # Get the specific user whose profile we're viewing
        profile_user = User.objects.get(username=username)
        profile = profile_user.profile
        
        # Get ONLY posts by this specific user
        user_posts = Post.objects.filter(user=profile_user).order_by('-created_at')
        
        # Check if current user follows this profile
        is_following = False
        if request.user.is_authenticated:
            is_following = request.user in profile.followers.all()
        
        return render(request, 'profile.html', {
            'profile_user': profile_user,  # The user whose profile we're viewing
            'profile': profile,
            'posts': user_posts,  # Only this user's posts
            'post_count': user_posts.count(),
            'is_following': is_following,
            'current_user': request.user  # Add current user to context
        })
    except User.DoesNotExist:
        return render(request, '404.html', {'message': f'User {username} not found'})

@login_required
def create_post_view(request):
    return render(request, 'create_post.html')


