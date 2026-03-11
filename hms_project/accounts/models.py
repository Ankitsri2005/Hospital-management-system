from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('doctor', 'Doctor'),
        ('patient', 'Patient'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, blank=True)
    specialization = models.CharField(max_length=100, blank=True, help_text="For doctors only")
    google_credentials = models.TextField(blank=True, null=True, help_text="Stored OAuth2 token JSON")

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'role']

    def is_doctor(self):
        return self.role == 'doctor'

    def is_patient(self):
        return self.role == 'patient'

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"
