import os
import requests
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from twilio.rest import Client
from .models import TrustedContact, SOSAlert
from django.contrib.auth import logout

# --- HELPER FUNCTIONS ---

from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm

from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user) # Automatically log the user in after registration
            messages.success(request, f"Welcome to Travelogger, {user.username}! Your account was created.")
            return redirect('index')
        else:
            messages.error(request, "Registration failed. Please see errors below.")
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})

@login_required
def profile_view(request):
    if request.method == 'POST':
        if 'change_password' in request.POST:
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Password updated successfully!')
                return redirect('profile')
        else:
            # Updating First Name and Last Name instead of Email
            request.user.first_name = request.POST.get('first_name')
            request.user.last_name = request.POST.get('last_name') # Replaced Email logic
            request.user.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')

    password_form = PasswordChangeForm(request.user)
    return render(request, 'profile.html', {'password_form': password_form})

    password_form = PasswordChangeForm(request.user)
    return render(request, 'profile.html', {'password_form': password_form})
@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.info(request, "You have been logged out successfully.")
        return redirect('index')
    return render(request, "logout_confirmation.html") # Optional safety page
def send_twilio_sms(to_number, body):
    """
    Sends SMS via Twilio. 
    Note: Requires 'India' enabled in Twilio Console > Messaging > Settings > Geo-Permissions.
    """
    try:
        # Ensure number is in E.164 format for India
        formatted_number = str(to_number).strip()
        if not formatted_number.startswith('+'):
            if not formatted_number.startswith('91'):
                formatted_number = f"+91{formatted_number}"
            else:
                formatted_number = f"+{formatted_number}"
            
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=body,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=formatted_number
        )
        return True
    except Exception as e:
        print(f"Twilio Error: {e}")
        return False

def get_weather(request):
    weather_data = None
    if request.method == "POST":
        city = request.POST.get("city")
        api_key = "98750280365bb90a1e1fb1a7806cb86d" 
        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
        try:
            response = requests.get(url)
            data = response.json()
            if data.get("cod") == 200:
                weather_data = {
                    "city": city,
                    "temperature": data["main"]["temp"],
                    "condition": data["weather"][0]["description"]
                }
            else:
                weather_data = {"error": f"City not found: {data.get('message')}"}
        except:
            weather_data = {"error": "Weather service unreachable."}
    return render(request, "weather.html", {"weather": weather_data})

# --- VIEWS ---

def index(request):
    return render(request, "index.html")

@login_required
def flight_search(request):
    context = {'flight': None, 'error': None}
    flight_iata = request.GET.get('flight_iata')
    
    if flight_iata:
        api_key = '40b16567e4ced32559f25a5cb6863621'
        url = "http://api.aviationstack.com/v1/flights"
        params = {
            'access_key': api_key, 
            'flight_iata': flight_iata.strip().upper(),
            'limit': 1 
        }
        
        try:
            response = requests.get(url, params=params)
            data = response.json()
            print(f"DEBUG API RESPONSE: {data}")

            if 'error' in data:
                context['error'] = f"API Error: {data['error']['message']}"
            elif data.get('data'):
                context['flight'] = data['data'][0]
            else:
                context['error'] = f"No active data found for {flight_iata}."
        except Exception as e:
            context['error'] = f"Connection Error: {str(e)}"
            
    return render(request, 'search.html', context)

@login_required
def contacts_view(request):
    if request.method == "POST":
        contact_id = request.POST.get('contact_id')
        
        # If contact_id exists, we Update. Otherwise, we Create.
        if contact_id:
            contact = get_object_or_404(TrustedContact, id=contact_id, user=request.user)
            contact.name = request.POST['name']
            contact.phone = request.POST['phone']
            contact.email = request.POST['email']
            contact.relationship = request.POST.get('relationship', '')
            contact.save()
            messages.success(request, "Contact Updated Successfully.")
        else:
            TrustedContact.objects.create(
                user=request.user,
                name=request.POST['name'],
                phone=request.POST['phone'],
                email=request.POST['email'],
                relationship=request.POST.get('relationship', '')
            )
            messages.success(request, "Contact Added Successfully.")
        return redirect('contacts') # Prevent double-submit

    contacts = TrustedContact.objects.filter(user=request.user)
    return render(request, "contacts.html", {"contacts": contacts})

@login_required
def delete_contact(request, contact_id):
    """New view to remove a contact"""
    contact = get_object_or_404(TrustedContact, id=contact_id, user=request.user)
    contact.delete()
    messages.warning(request, "Contact removed.")
    return redirect('contacts')

@login_required
def sos(request):
    if request.method == "POST":
        # 1. Capture Location
        lat = request.POST.get('lat')
        lon = request.POST.get('lon')
        
        alert = SOSAlert.objects.create(
            user=request.user,
            location_lat=lat if lat and lat.strip() else None,
            location_lon=lon if lon and lon.strip() else None
        )
        
        # 2. Get Contacts
        contacts = TrustedContact.objects.filter(user=request.user)
        if not contacts.exists():
            messages.warning(request, "SOS logged, but no trusted contacts found!")
            return render(request, "sos.html")

        # 3. Create Alert Content
        map_link = f"https://www.google.com/maps?q={lat},{lon}" if lat and lon else "Location not shared"
        subject = f"🚨 URGENT: SOS Alert from {request.user.username}"
        message_body = (
            f"This is an EMERGENCY ALERT from {request.user.username}.\n\n"
            f"Details:\n"
            f"- Time: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"- Location: {map_link}\n\n"
            f"Please take immediate action."
        )

        # 4. SEND EMAIL
        recipient_list = [contact.email for contact in contacts if contact.email]
        emails_sent = 0
        if recipient_list:
            try:
                send_mail(subject, message_body, settings.DEFAULT_FROM_EMAIL, recipient_list, fail_silently=False)
                emails_sent = len(recipient_list)
            except Exception as e:
                print(f"Email failure: {e}")

        # 5. SEND SMS
        sms_sent = 0
        for contact in contacts:
            if contact.phone:
                if send_twilio_sms(contact.phone, message_body):
                    sms_sent += 1

        messages.error(request, f"SOS Dispatched: {emails_sent} Emails, {sms_sent} SMS sent.")
        return redirect('sos')

    return render(request, "sos.html")

@login_required
def traffic_details(request):
    source = request.GET.get('from', '').strip()
    destination = request.GET.get('to', '').strip()
    tomtom_key = "5MmdRveiZgCMTY16iFrVG0BfTuehQTgg"
    
    context = {
        'source': source, 
        'destination': destination, 
        'tomtom_key': tomtom_key,
        'loc1': None,
        'loc2': None
    }

    if source and destination:
        headers = {'User-Agent': 'TravelProject/1.0'}
        try:
            # Geocode Source
            res1 = requests.get(f"https://nominatim.openstreetmap.org/search?q={source}&format=json&limit=1", headers=headers).json()
            # Geocode Destination
            res2 = requests.get(f"https://nominatim.openstreetmap.org/search?q={destination}&format=json&limit=1", headers=headers).json()
            
            if res1 and res2:
                context['loc1'] = [float(res1[0]['lon']), float(res1[0]['lat'])]
                context['loc2'] = [float(res2[0]['lon']), float(res2[0]['lat'])]
        except Exception as e:
            print(f"Geocoding Error: {e}")

    return render(request, 'traffic.html', context)