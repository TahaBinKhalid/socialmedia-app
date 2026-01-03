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
    

@csrf_exempt
@login_required
def test_endpoint(request):
    """Test endpoint for debugging"""
    return JsonResponse({
        'status': 'ok',
        'message': 'Endpoint works',
        'user': request.user.username
    })        