"""
Serverless Email Notification Service
AWS Lambda function using Serverless Framework
Run locally: serverless offline
"""
import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# ─── Config (set via environment variables or .env) ────────────────────────────
SMTP_HOST = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
SMTP_USER = os.environ.get('SMTP_USER', 'your@gmail.com')
SMTP_PASS = os.environ.get('SMTP_PASS', 'your-app-password')
FROM_EMAIL = os.environ.get('FROM_EMAIL', 'HMS System <your@gmail.com>')


# ─── Email Templates ───────────────────────────────────────────────────────────

def get_signup_welcome_html(name, role):
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px">
      <div style="background:#0d6efd;color:white;padding:20px;border-radius:8px 8px 0 0;text-align:center">
        <h2>🏥 Welcome to HMS!</h2>
      </div>
      <div style="background:#f9f9f9;padding:30px;border-radius:0 0 8px 8px">
        <h3>Hello {name},</h3>
        <p>Your <strong>{role}</strong> account has been successfully created.</p>
        {'<p>You can now <strong>set your availability slots</strong> for patients to book appointments.</p>' if role == 'Doctor' else '<p>You can now <strong>browse doctors</strong> and book appointments.</p>'}
        <div style="background:#e8f4fd;padding:15px;border-radius:8px;margin:20px 0">
          <strong>Next Steps:</strong>
          {'<ul><li>Set up your availability slots</li><li>Connect your Google Calendar</li><li>Manage your appointments</li></ul>' if role == 'Doctor' else '<ul><li>Browse available doctors</li><li>Book your first appointment</li><li>Connect Google Calendar for reminders</li></ul>'}
        </div>
        <p style="color:#888;font-size:12px">This is an automated message from HMS. Please do not reply.</p>
      </div>
    </div>
    """


def get_booking_confirmation_html(patient_name, doctor_name, date, start_time, end_time, recipient_role):
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px">
      <div style="background:#198754;color:white;padding:20px;border-radius:8px 8px 0 0;text-align:center">
        <h2>✅ Appointment Confirmed!</h2>
      </div>
      <div style="background:#f9f9f9;padding:30px;border-radius:0 0 8px 8px">
        <h3>Hello {'Doctor' if recipient_role == 'doctor' else patient_name},</h3>
        <p>An appointment has been confirmed. Here are the details:</p>
        <div style="background:white;border:1px solid #dee2e6;border-radius:8px;padding:20px;margin:20px 0">
          <table style="width:100%">
            <tr><td><strong>Patient:</strong></td><td>{patient_name}</td></tr>
            <tr><td><strong>Doctor:</strong></td><td>{doctor_name}</td></tr>
            <tr><td><strong>Date:</strong></td><td>{date}</td></tr>
            <tr><td><strong>Time:</strong></td><td>{start_time} – {end_time}</td></tr>
          </table>
        </div>
        <p style="color:#888;font-size:12px">This is an automated message from HMS. Please do not reply.</p>
      </div>
    </div>
    """


# ─── Core Send Function ─────────────────────────────────────────────────────────

def send_email(to_email, subject, html_body):
    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = FROM_EMAIL
    msg['To'] = to_email
    msg.attach(MIMEText(html_body, 'html'))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, to_email, msg.as_string())

    print(f"[EMAIL] Sent '{subject}' to {to_email}")


# ─── Lambda Handler ─────────────────────────────────────────────────────────────

def send_notification(event, context):
    """
    Main Lambda handler.
    Expected event body:
        action: SIGNUP_WELCOME | BOOKING_CONFIRMATION
        + action-specific fields
    """
    try:
        # Parse body (API Gateway wraps it)
        if isinstance(event.get('body'), str):
            body = json.loads(event['body'])
        else:
            body = event.get('body') or event  # direct invocation

        action = body.get('action')
        print(f"[LAMBDA] Received action: {action}")

        if action == 'SIGNUP_WELCOME':
            name = body['name']
            email = body['email']
            role = body.get('role', 'User')
            html = get_signup_welcome_html(name, role)
            send_email(email, f"Welcome to HMS, {name}!", html)

        elif action == 'BOOKING_CONFIRMATION':
            patient_name = body['patient_name']
            patient_email = body['patient_email']
            doctor_name = body['doctor_name']
            doctor_email = body['doctor_email']
            date = body['date']
            start_time = body['start_time']
            end_time = body['end_time']

            # Email to patient
            html_patient = get_booking_confirmation_html(
                patient_name, doctor_name, date, start_time, end_time, 'patient'
            )
            send_email(patient_email, "Your Appointment is Confirmed!", html_patient)

            # Email to doctor
            html_doctor = get_booking_confirmation_html(
                patient_name, doctor_name, date, start_time, end_time, 'doctor'
            )
            send_email(doctor_email, f"New Appointment: {patient_name} on {date}", html_doctor)

        else:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': f'Unknown action: {action}'})
            }

        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'message': f'Email sent for action: {action}'})
        }

    except Exception as e:
        print(f"[LAMBDA ERROR] {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
