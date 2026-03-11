from django.db import models
from django.utils import timezone
from accounts.models import CustomUser


class DoctorAvailability(models.Model):
    doctor = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='availability_slots',
        limit_choices_to={'role': 'doctor'}
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'start_time']
        unique_together = ['doctor', 'date', 'start_time']

    @property
    def is_future(self):
        slot_datetime = timezone.datetime.combine(self.date, self.start_time)
        slot_datetime = timezone.make_aware(slot_datetime)
        return slot_datetime > timezone.now()

    @property
    def is_available(self):
        return not self.is_booked and self.is_future

    def __str__(self):
        return f"Dr. {self.doctor.last_name} - {self.date} {self.start_time}–{self.end_time}"


class Appointment(models.Model):
    STATUS_CHOICES = (
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    )
    patient = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='appointments',
        limit_choices_to={'role': 'patient'}
    )
    availability_slot = models.OneToOneField(
        DoctorAvailability,
        on_delete=models.CASCADE,
        related_name='appointment'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')
    notes = models.TextField(blank=True)
    google_event_id_doctor = models.CharField(max_length=200, blank=True)
    google_event_id_patient = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def doctor(self):
        return self.availability_slot.doctor

    @property
    def date(self):
        return self.availability_slot.date

    @property
    def start_time(self):
        return self.availability_slot.start_time

    @property
    def end_time(self):
        return self.availability_slot.end_time

    def __str__(self):
        return f"{self.patient} → Dr. {self.doctor.last_name} on {self.date}"
