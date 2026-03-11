🏥 MediCare - Hospital Management System

A Django-based Hospital Management System where doctors set availability and patients book appointments, with serverless email notifications and Google Calendar integration.

🚀 Features
- Doctor & Patient authentication (role-based)
- Doctor availability slot management
- Patient appointment booking (race-condition free)
- Serverless email notifications via AWS Lambda
- Google Calendar integration
- Beautiful responsive UI

🛠️ Tech Stack
- **Backend:** Python, Django, PostgreSQL
- **Frontend:** HTML, CSS, Django Templates
- **Serverless:** AWS Lambda, Serverless Framework
- **Auth:** Django Auth, Google OAuth2
- **Email:** SMTP via Lambda function

⚙️ Setup
1. Clone the repo
2. Create virtual environment: `python -m venv .venv`
3. Install dependencies: `pip install -r requirements.txt`
4. Setup PostgreSQL database: `hms_db`
5. Run migrations: `python manage.py migrate`
6. Start server: `python manage.py runserver`

👨‍💻 Author
Ankit Srivastava

## ⚠️ License
© 2026 Ankit Srivastava. All Rights Reserved.
Unauthorized use or distribution is strictly prohibited.
