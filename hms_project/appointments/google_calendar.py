import json
from datetime import datetime
from django.conf import settings

try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False


def get_calendar_service(user):
    """Return a Google Calendar API service for the given user."""
    if not GOOGLE_AVAILABLE:
        print("[GOOGLE] google-auth libraries not installed, skipping calendar.")
        return None
    if not user.google_credentials:
        return None
    try:
        creds_data = json.loads(user.google_credentials)
        creds = Credentials(
            token=creds_data.get('token'),
            refresh_token=creds_data.get('_refresh_token') or creds_data.get('refresh_token'),
            token_uri=creds_data.get('_token_uri', 'https://oauth2.googleapis.com/token'),
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
        )
        return build('calendar', 'v3', credentials=creds)
    except Exception as e:
        print(f"[GOOGLE] Failed to build calendar service: {e}")
        return None


def create_calendar_event(service, title, date, start_time, end_time, description=""):
    """Create an event in the user's primary Google Calendar."""
    if not service:
        return None
    start_dt = datetime.combine(date, start_time).isoformat()
    end_dt = datetime.combine(date, end_time).isoformat()
    event_body = {
        'summary': title,
        'description': description,
        'start': {'dateTime': start_dt, 'timeZone': 'Asia/Kolkata'},
        'end': {'dateTime': end_dt, 'timeZone': 'Asia/Kolkata'},
    }
    try:
        event = service.events().insert(calendarId='primary', body=event_body).execute()
        return event.get('id')
    except Exception as e:
        print(f"[GOOGLE] Failed to create calendar event: {e}")
        return None


def add_appointment_to_calendars(appointment):
    """Add the appointment to both the doctor's and patient's Google Calendars."""
    doctor = appointment.doctor
    patient = appointment.patient
    slot = appointment.availability_slot

    doctor_service = get_calendar_service(doctor)
    patient_service = get_calendar_service(patient)

    doctor_event_id = create_calendar_event(
        doctor_service,
        title=f"Appointment with {patient.get_full_name() or patient.username}",
        date=slot.date,
        start_time=slot.start_time,
        end_time=slot.end_time,
        description=f"Patient: {patient.email}"
    )

    patient_event_id = create_calendar_event(
        patient_service,
        title=f"Appointment with Dr. {doctor.last_name}",
        date=slot.date,
        start_time=slot.start_time,
        end_time=slot.end_time,
        description=f"Doctor: {doctor.specialization or 'General'} - {doctor.email}"
    )

    if doctor_event_id:
        appointment.google_event_id_doctor = doctor_event_id
    if patient_event_id:
        appointment.google_event_id_patient = patient_event_id
    appointment.save()
