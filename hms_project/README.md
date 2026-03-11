# 🏥 Mini Hospital Management System (HMS)

Full-stack Django app with serverless email notifications and Google Calendar integration.

---

## Project Structure

```
hms_project/           ← Django main app
├── hms/               ← Settings, URLs, WSGI
├── accounts/          ← Auth (Doctor/Patient signup, login, Google OAuth)
├── appointments/      ← Availability slots, booking logic, Calendar
├── templates/         ← All HTML templates (Bootstrap 5)
├── requirements.txt
├── manage.py
└── .env.example

email_service/         ← Serverless Lambda (separate mini-project)
├── handler.py         ← Lambda function (SIGNUP_WELCOME, BOOKING_CONFIRMATION)
└── serverless.yml     ← Serverless Framework config
```

---

## ⚡ Quick Setup (Step by Step)

### STEP 1 — Install Prerequisites

```bash
# Python 3.11+, Node.js 18+, PostgreSQL must be installed

# Install Serverless Framework globally
npm install -g serverless serverless-offline

# Install Python dependencies
cd hms_project
pip install -r requirements.txt
```

### STEP 2 — Setup PostgreSQL Database

```bash
# Open psql
psql -U postgres

# Run this SQL:
CREATE DATABASE hms_db;
\q
```

### STEP 3 — Configure Environment

```bash
cp .env.example .env
# Edit .env with your DB password and email credentials
```

To load .env in Django, add to the TOP of `hms/settings.py`:
```python
from dotenv import load_dotenv
load_dotenv()
```

### STEP 4 — Run Django Migrations

```bash
cd hms_project
python manage.py makemigrations accounts
python manage.py makemigrations appointments
python manage.py migrate
python manage.py createsuperuser  # optional admin access
```

### STEP 5 — Start the Serverless Email Service

Open a new terminal:
```bash
cd email_service
npm install serverless-offline --save-dev
serverless offline
# → Running at http://localhost:3000/dev/send-email
```

### STEP 6 — Start Django

```bash
cd hms_project
python manage.py runserver
# → Running at http://localhost:8000
```

### STEP 7 — Test It!

1. Go to `http://localhost:8000`
2. Sign up as a **Doctor** → set availability slots
3. Sign up as a **Patient** → book an appointment
4. Check the serverless terminal for email logs

---

## 🔐 Google Calendar Setup (Optional but Required for Full Marks)

1. Go to https://console.cloud.google.com/
2. Create a new project → Enable **Google Calendar API**
3. Go to **Credentials** → Create **OAuth 2.0 Client ID** (Web Application)
4. Add authorized redirect URI: `http://localhost:8000/accounts/google/callback/`
5. Copy **Client ID** and **Client Secret** → paste into `.env`
6. In the app, click **"Connect Calendar"** in the navbar after login

---

## 📧 Gmail App Password Setup

1. Enable 2FA on your Gmail account
2. Go to: https://myaccount.google.com/apppasswords
3. Create app password → copy the 16-character code
4. Put it in `.env` as `SMTP_PASS`

---

## 🌐 API Endpoints

### Django (port 8000)
| URL | Method | Description |
|-----|--------|-------------|
| `/accounts/signup/` | GET | Choose role |
| `/accounts/signup/doctor/` | POST | Doctor registration |
| `/accounts/signup/patient/` | POST | Patient registration |
| `/accounts/login/` | POST | Login (email+password) |
| `/accounts/google/connect/` | GET | Start Google OAuth |
| `/appointments/doctor/dashboard/` | GET | Doctor dashboard |
| `/appointments/doctor/availability/add/` | POST | Add slot |
| `/appointments/patient/dashboard/` | GET | Patient dashboard |
| `/appointments/patient/doctors/<id>/slots/` | GET | View doctor's slots |
| `/appointments/patient/book/<slot_id>/` | POST | Book appointment |

### Serverless Lambda (port 3000)
| URL | Method | Body |
|-----|--------|------|
| `/dev/send-email` | POST | `{"action": "SIGNUP_WELCOME", "name": "...", "email": "...", "role": "Doctor"}` |
| `/dev/send-email` | POST | `{"action": "BOOKING_CONFIRMATION", "patient_name": "...", "patient_email": "...", "doctor_name": "...", "doctor_email": "...", "date": "...", "start_time": "...", "end_time": "..."}` |

---

## 🔑 Key Design Decisions

### Race Condition Prevention (Booking)
```python
# appointments/views.py
with transaction.atomic():
    slot = DoctorAvailability.objects.select_for_update().get(id=slot_id)
    if slot.is_booked:
        # Slot was just taken — reject
    slot.is_booked = True
    slot.save()
    Appointment.objects.create(...)
```
`select_for_update()` locks the database row, preventing double-booking.

### Role-Based Access
- `@doctor_required` decorator on all doctor views
- `@patient_required` decorator on all patient views
- Templates conditionally show/hide UI based on `user.is_doctor()`

### Custom User Model
```python
class CustomUser(AbstractUser):
    role = models.CharField(choices=['doctor', 'patient'])
    specialization = models.CharField(...)  # doctor only
    google_credentials = models.TextField() # OAuth2 token
    USERNAME_FIELD = 'email'
```

---

## 📹 Demo Walkthrough (for your screen recording)

1. **Signup flows** — Show doctor and patient registration
2. **Doctor dashboard** — Add availability slots (multiple dates/times)
3. **Patient dashboard** — Browse doctors, view slots
4. **Booking** — Patient books a slot, slot becomes unavailable
5. **Email logs** — Show serverless terminal receiving the Lambda call
6. **Google Calendar** — Show OAuth connect flow (if configured)
7. **Admin panel** — `http://localhost:8000/admin/` (show data)

---

## Common Issues

**`psycopg2` error**: Install PostgreSQL first, then `pip install psycopg2-binary`

**Port 3000 busy**: `lsof -i :3000` then kill the process

**`google-auth` not found**: `pip install google-auth google-auth-oauthlib google-api-python-client`

**Emails not sending**: Make sure SMTP_PASS is a Gmail App Password (not your regular password)
