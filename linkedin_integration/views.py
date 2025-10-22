from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
import requests
import json
from .models import LinkedInProfile, LinkedInExperience, LinkedInEducation, LinkedInSkill
from .forms import LinkedInConnectionForm


@login_required
def linkedin_auth(request):
    """Initiate LinkedIn OAuth authentication"""
    # LinkedIn OAuth 2.0 configuration
    client_id = getattr(settings, 'LINKEDIN_CLIENT_ID', '')
    redirect_uri = request.build_absolute_uri('/linkedin/callback/')
    
    # LinkedIn OAuth URL
    auth_url = (
        f"https://www.linkedin.com/oauth/v2/authorization?"
        f"response_type=code&"
        f"client_id={client_id}&"
        f"redirect_uri={redirect_uri}&"
        f"state=random_state_string&"
        f"scope=r_liteprofile%20r_emailaddress%20w_member_social"
    )
    
    return redirect(auth_url)


@login_required
def linkedin_callback(request):
    """Handle LinkedIn OAuth callback"""
    code = request.GET.get('code')
    state = request.GET.get('state')
    
    if not code:
        messages.error(request, 'LinkedIn authentication failed.')
        return redirect('students:dashboard')
    
    # Exchange code for access token
    access_token = get_linkedin_access_token(code, request)
    
    if not access_token:
        messages.error(request, 'Failed to get LinkedIn access token.')
        return redirect('students:dashboard')
    
    # Get LinkedIn profile data
    profile_data = get_linkedin_profile_data(access_token)
    
    if not profile_data:
        messages.error(request, 'Failed to get LinkedIn profile data.')
        return redirect('students:dashboard')
    
    # Save or update LinkedIn profile
    linkedin_profile = save_linkedin_profile(request.user, profile_data, access_token)
    
    if linkedin_profile:
        messages.success(request, 'LinkedIn profile connected successfully!')
        return redirect('linkedin_integration:profile')
    else:
        messages.error(request, 'Failed to save LinkedIn profile.')
        return redirect('students:dashboard')


@login_required
def linkedin_profile(request):
    """Display LinkedIn profile information"""
    try:
        linkedin_profile = request.user.linkedin_profile
    except LinkedInProfile.DoesNotExist:
        messages.info(request, 'Please connect your LinkedIn profile first.')
        return redirect('linkedin_integration:auth')
    
    context = {
        'linkedin_profile': linkedin_profile,
        'experiences': linkedin_profile.experiences.all(),
        'educations': linkedin_profile.educations.all(),
        'skills': linkedin_profile.skills.all(),
    }
    
    return render(request, 'linkedin_integration/profile.html', context)


@login_required
def sync_linkedin_data(request):
    """Sync LinkedIn data"""
    try:
        linkedin_profile = request.user.linkedin_profile
    except LinkedInProfile.DoesNotExist:
        return JsonResponse({'error': 'LinkedIn profile not found'}, status=404)
    
    # This would implement actual data syncing
    # For now, we'll just update the last_synced timestamp
    linkedin_profile.save()
    
    return JsonResponse({'success': True, 'message': 'Data synced successfully'})


@login_required
def import_to_student_profile(request):
    """Import LinkedIn data to student profile"""
    try:
        linkedin_profile = request.user.linkedin_profile
    except LinkedInProfile.DoesNotExist:
        return JsonResponse({'error': 'LinkedIn profile not found'}, status=404)
    
    try:
        student = request.user.student
    except:
        return JsonResponse({'error': 'Student profile not found'}, status=404)
    
    # Import basic information
    if linkedin_profile.first_name:
        student.name = f"{linkedin_profile.first_name} {linkedin_profile.last_name}"
    
    if linkedin_profile.headline:
        student.bio = linkedin_profile.headline
    
    if linkedin_profile.summary:
        student.bio = linkedin_profile.summary
    
    if linkedin_profile.location:
        student.location = linkedin_profile.location
    
    # Import skills
    skills = linkedin_profile.skills.all()[:10]  # Top 10 skills
    if skills:
        student.skills = ', '.join([skill.skill_name for skill in skills])
    
    student.save()
    
    return JsonResponse({'success': True, 'message': 'Profile updated successfully'})


def get_linkedin_access_token(code, request):
    """Exchange authorization code for access token"""
    client_id = getattr(settings, 'LINKEDIN_CLIENT_ID', '')
    client_secret = getattr(settings, 'LINKEDIN_CLIENT_SECRET', '')
    redirect_uri = request.build_absolute_uri('/linkedin/callback/')
    
    token_url = 'https://www.linkedin.com/oauth/v2/accessToken'
    
    data = {
        'grant_type': 'authorization_code',
        'code': code,
        'client_id': client_id,
        'client_secret': client_secret,
        'redirect_uri': redirect_uri,
    }
    
    response = requests.post(token_url, data=data)
    
    if response.status_code == 200:
        return response.json().get('access_token')
    
    return None


def get_linkedin_profile_data(access_token):
    """Get LinkedIn profile data using access token"""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'X-Restli-Protocol-Version': '2.0.0'
    }
    
    # Get basic profile info
    profile_url = 'https://api.linkedin.com/v2/people/~'
    response = requests.get(profile_url, headers=headers)
    
    if response.status_code == 200:
        return response.json()
    
    return None


def save_linkedin_profile(user, profile_data, access_token):
    """Save LinkedIn profile data to database"""
    try:
        linkedin_profile, created = LinkedInProfile.objects.get_or_create(
            user=user,
            defaults={
                'linkedin_id': profile_data.get('id', ''),
                'first_name': profile_data.get('firstName', {}).get('localized', {}).get('en_US', ''),
                'last_name': profile_data.get('lastName', {}).get('localized', {}).get('en_US', ''),
                'headline': profile_data.get('headline', {}).get('localized', {}).get('en_US', ''),
                'profile_url': profile_data.get('vanityName', ''),
                'location': profile_data.get('location', {}).get('name', ''),
            }
        )
        
        if not created:
            # Update existing profile
            linkedin_profile.linkedin_id = profile_data.get('id', linkedin_profile.linkedin_id)
            linkedin_profile.first_name = profile_data.get('firstName', {}).get('localized', {}).get('en_US', linkedin_profile.first_name)
            linkedin_profile.last_name = profile_data.get('lastName', {}).get('localized', {}).get('en_US', linkedin_profile.last_name)
            linkedin_profile.headline = profile_data.get('headline', {}).get('localized', {}).get('en_US', linkedin_profile.headline)
            linkedin_profile.profile_url = profile_data.get('vanityName', linkedin_profile.profile_url)
            linkedin_profile.location = profile_data.get('location', {}).get('name', linkedin_profile.location)
            linkedin_profile.save()
        
        return linkedin_profile
        
    except Exception as e:
        print(f"Error saving LinkedIn profile: {e}")
        return None






