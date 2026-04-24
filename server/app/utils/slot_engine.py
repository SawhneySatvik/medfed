"""Appointment slot engine — virtual slot generation from doctor schedules."""

from datetime import date, datetime, time, timedelta

from app.models.appointment import Appointment
from app.models.doctor import DoctorSchedule


def get_available_slots(doctor_id, target_date, hospital_id):
    """Compute available time slots for a doctor on a given date.

    Returns list of dicts: [{"start": "09:00", "end": "09:30"}, ...]
    """
    day_of_week = target_date.weekday()  # 0=Monday

    # 1. Get doctor's schedule windows for this day
    schedules = DoctorSchedule.query.filter_by(
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        day_of_week=day_of_week,
    ).all()

    if not schedules:
        return []

    # 2. Get already-booked slots for this doctor on this date
    booked = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.scheduled_date == target_date,
        Appointment.status.in_(
            ["scheduled", "checked_in", "in_progress", "completed"]
        ),
    ).all()
    booked_starts = {appt.slot_start for appt in booked}

    # 3. Generate virtual slots from each schedule window
    available = []
    for schedule in schedules:
        current = schedule.start_time
        slot_delta = timedelta(minutes=schedule.slot_duration_minutes)
        end = schedule.end_time

        while True:
            slot_end = _add_time(current, slot_delta)
            if slot_end is None or slot_end > end:
                break
            if current not in booked_starts:
                available.append(
                    {
                        "start": current.strftime("%H:%M"),
                        "end": slot_end.strftime("%H:%M"),
                    }
                )
            current = slot_end

    return sorted(available, key=lambda s: s["start"])


def _add_time(t, delta):
    """Add a timedelta to a time object. Returns None if result crosses midnight."""
    dt = datetime.combine(date.min, t) + delta
    if dt.date() != date.min:
        return None  # crossed midnight
    return dt.time()
