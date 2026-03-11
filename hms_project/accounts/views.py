import json
import requests
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from google_auth_oauthlib.flow import Flow
from .forms import DoctorSignupForm, PatientSignupForm, LoginForm
from .models import CustomUser


def signup_choose(request):
    return render(request, 'accounts/signup_choose.html')


def doctor_signup(request):
    if request.method == 'POST':
        form = DoctorSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            # Trigger welcome email via serverless Lambda
            _send_email_notification('SIGNUP_WELCOME', {
                'name': user.get_full_name() or user.username,
                'email': user.email,
                'role': 'Doctor',
            })
            messages.success(request, f"Welcome Dr. {user.last_name}! Your account is created.")
            return redirect('doctor_dashboard')
    else:
        form = DoctorSignupForm()
    return render(request, 'accounts/signup.html', {'form': form, 'role': 'Doctor'})


def patient_signup(request):
    if request.method == 'POST':
        form = PatientSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            _send_email_notification('SIGNUP_WELCOME', {
                'name': user.get_full_name() or user.username,
                'email': user.email,
                'role': 'Patient',
            })
            messages.success(request, "Welcome! Your patient account is created.")
            return redirect('patient_dashboard')
    else:
        form = PatientSignupForm()
    return render(request, 'accounts/signup.html', {'form': form, 'role': 'Patient'})


def user_login(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            email = form.cleaned_data['username']
            password = form.cleaned_data['password']
            try:
                user_obj = CustomUser.objects.get(email=email)
                user = authenticate(request, username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                user = None
            if user:
                login(request, user)
                return _redirect_by_role(user)
            else:
                messages.error(request, "Invalid email or password.")
        else:
            messages.error(request, "Invalid email or password.")
    else:
        form = LoginForm(request)
    return render(request, 'accounts/login.html', {'form': form})


@login_required
def user_logout(request):
    logout(request)
    return redirect('login')


@login_required
def google_auth_init(request):
    """Start Google OAuth2 flow."""
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=["https://www.googleapis.com/auth/calendar.events"],
        redirect_uri=settings.GOOGLE_REDIRECT_URI,
    )
    authorization_url, state = flow.authorization_url(
        access_type='offline', include_granted_scopes='true', prompt='consent'
    )
    request.session['google_oauth_state'] = state
    return redirect(authorization_url)


@login_required
def google_auth_callback(request):
    """Handle Google OAuth2 callback and store credentials."""
    state = request.session.get('google_oauth_state')
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=["https://www.googleapis.com/auth/calendar.events"],
        state=state,
        redirect_uri=settings.GOOGLE_REDIRECT_URI,
    )
    flow.fetch_token(authorization_response=request.build_absolute_uri())
    credentials = flow.credentials
    request.user.google_credentials = credentials.to_json()
    request.user.save()
    messages.success(request, "Google Calendar connected successfully!")
    return _redirect_by_role(request.user)


def _redirect_by_role(user):
    if user.is_doctor():
        return redirect('doctor_dashboard')
    return redirect('patient_dashboard')


def _send_email_notification(action, payload):
    """Call the serverless Lambda email function."""
    try:
        requests.post(
            settings.EMAIL_LAMBDA_URL,
            json={'action': action, **payload},
            timeout=5
        )
    except Exception as e:
        print(f"[EMAIL WARNING] Could not send {action} email: {e}")
