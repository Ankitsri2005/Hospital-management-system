import requests
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.conf import settings
from accounts.models import CustomUser
from .models import DoctorAvailability, Appointment
from .forms import AvailabilityForm
from .google_calendar import add_appointment_to_calendars


# ─── Decorators ────────────────────────────────────────────────────────────────

def doctor_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_doctor():
            messages.error(request, "Access denied. Doctors only.")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


def patient_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_patient():
            messages.error(request, "Access denied. Patients only.")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


# ─── Doctor Views ───────────────────────────────────────────────────────────────

@login_required
@doctor_required
def doctor_dashboard(request):
    slots = DoctorAvailability.objects.filter(doctor=request.user).order_by('date', 'start_time')
    booked_appointments = Appointment.objects.filter(
        availability_slot__doctor=request.user
    ).select_related('patient', 'availability_slot').order_by('-created_at')

    context = {
        'slots': slots,
        'booked_appointments': booked_appointments,
        'form': AvailabilityForm(),
        'google_connected': bool(request.user.google_credentials),
    }
    return render(request, 'appointments/doctor_dashboard.html', context)


@login_required
@doctor_required
def add_availability(request):
    if request.method == 'POST':
        form = AvailabilityForm(request.POST)
        if form.is_valid():
            slot = form.save(commit=False)
            slot.doctor = request.user
            # Check for overlap
            overlapping = DoctorAvailability.objects.filter(
                doctor=request.user,
                date=slot.date,
                start_time=slot.start_time,
            ).exists()
            if overlapping:
                messages.error(request, "A slot already exists at this time.")
            else:
                slot.save()
                messages.success(request, f"Slot added: {slot.date} {slot.start_time}–{slot.end_time}")
        else:
            for error in form.errors.values():
                messages.error(request, error)
    return redirect('doctor_dashboard')


@login_required
@doctor_required
def delete_availability(request, slot_id):
    slot = get_object_or_404(DoctorAvailability, id=slot_id, doctor=request.user)
    if slot.is_booked:
        messages.error(request, "Cannot delete a booked slot.")
    else:
        slot.delete()
        messages.success(request, "Slot removed.")
    return redirect('doctor_dashboard')


# ─── Patient Views ──────────────────────────────────────────────────────────────

@login_required
@patient_required
def patient_dashboard(request):
    appointments = Appointment.objects.filter(
        patient=request.user
    ).select_related('availability_slot__doctor').order_by('-created_at')

    doctors = CustomUser.objects.filter(role='doctor').order_by('last_name')

    context = {
        'appointments': appointments,
        'doctors': doctors,
        'google_connected': bool(request.user.google_credentials),
    }
    return render(request, 'appointments/patient_dashboard.html', context)


@login_required
@patient_required
def doctor_slots(request, doctor_id):
    """Show available (future, unbooked) slots for a specific doctor."""
    doctor = get_object_or_404(CustomUser, id=doctor_id, role='doctor')
    available_slots = [
        s for s in DoctorAvailability.objects.filter(doctor=doctor, is_booked=False)
        if s.is_future
    ]
    return render(request, 'appointments/doctor_slots.html', {
        'doctor': doctor,
        'available_slots': available_slots,
    })


@login_required
@patient_required
def book_appointment(request, slot_id):
    """Book a slot — atomic to prevent race conditions."""
    if request.method == 'POST':
        with transaction.atomic():
            # Select for update to lock the row
            slot = get_object_or_404(
                DoctorAvailability.objects.select_for_update(),
                id=slot_id
            )
            if slot.is_booked:
                messages.error(request, "Sorry, this slot was just booked by someone else.")
                return redirect('doctor_slots', doctor_id=slot.doctor.id)
            if not slot.is_future:
                messages.error(request, "This slot is in the past.")
                return redirect('doctor_slots', doctor_id=slot.doctor.id)

            # Mark slot as booked
            slot.is_booked = True
            slot.save()

            # Create appointment
            appointment = Appointment.objects.create(
                patient=request.user,
                availability_slot=slot,
                notes=request.POST.get('notes', '')
            )

        # Add to Google Calendars (outside transaction, non-critical)
        try:
            add_appointment_to_calendars(appointment)
        except Exception as e:
            print(f"[CALENDAR] Error: {e}")

        # Send confirmation email via Lambda
        _send_booking_email(appointment)

        messages.success(
            request,
            f"Appointment confirmed with Dr. {slot.doctor.last_name} on {slot.date} at {slot.start_time.strftime('%I:%M %p')}!"
        )
        return redirect('patient_dashboard')

    return redirect('patient_dashboard')


# ─── Email Helper ───────────────────────────────────────────────────────────────

def _send_booking_email(appointment):
    try:
        requests.post(
            settings.EMAIL_LAMBDA_URL,
            json={
                'action': 'BOOKING_CONFIRMATION',
                'patient_name': appointment.patient.get_full_name() or appointment.patient.username,
                'patient_email': appointment.patient.email,
                'doctor_name': f"Dr. {appointment.doctor.get_full_name() or appointment.doctor.last_name}",
                'doctor_email': appointment.doctor.email,
                'date': str(appointment.date),
                'start_time': str(appointment.start_time),
                'end_time': str(appointment.end_time),
            },
            timeout=5
        )
    except Exception as e:
        print(f"[EMAIL WARNING] Booking email failed: {e}")
