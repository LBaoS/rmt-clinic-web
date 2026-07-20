"""Client-facing booking routes."""

import datetime
from typing import Optional

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import render
from app.models import Appointment, Client, ClinicSettings, get_engine

router = APIRouter(prefix="/book", tags=["booking"])

SERVICE_OPTIONS = [
    ("30 min Massage Therapy", 30),
    ("45 min Massage Therapy", 45),
    ("60 min Massage Therapy", 60),
    ("75 min Massage Therapy", 75),
    ("90 min Massage Therapy", 90),
]

HOURS = list(range(8, 20))  # 8 AM to 7 PM


def get_clinic_name() -> str:
    engine = get_engine()
    with Session(engine) as s:
        settings = s.execute(select(ClinicSettings)).scalars().first()
        return settings.clinic_name if settings else "RMT Clinic"


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
async def booking_page(request: Request, date: Optional[str] = None):
    """Show the booking form."""
    today = date or datetime.date.today().isoformat()
    clinic = get_clinic_name()

    engine = get_engine()
    booked_slots: dict[int, bool] = {}
    with Session(engine) as s:
        start = datetime.datetime.fromisoformat(f"{today}T00:00:00")
        end = datetime.datetime.fromisoformat(f"{today}T23:59:59")
        apts = s.execute(
            select(Appointment).where(
                Appointment.start_time >= start,
                Appointment.start_time <= end,
                Appointment.status != "cancelled",
            )
        ).scalars().all()
        for a in apts:
            booked_slots[a.start_time.hour] = True

    return render("booking.html", request,
        clinic_name=clinic,
        today=today,
        hours=HOURS,
        services=SERVICE_OPTIONS,
        booked_slots=booked_slots,
    )


@router.post("", response_class=HTMLResponse)
async def create_booking(
    request: Request,
    date: str = Form(...),
    hour: int = Form(...),
    service: str = Form(...),
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(""),
    notes: str = Form(""),
):
    """Create a new booking."""
    engine = get_engine()
    with Session(engine) as s:
        client = s.execute(
            select(Client).where(Client.email == email.strip().lower())
        ).scalars().first()

        if not client:
            client = Client(
                full_name=full_name.strip(),
                email=email.strip().lower(),
                phone=phone.strip(),
            )
            s.add(client)
            s.flush()
        else:
            if full_name.strip():
                client.full_name = full_name.strip()
            if phone.strip():
                client.phone = phone.strip()

        parts = service.split(" ", 1)
        duration = int(parts[0])
        service_name = parts[1] if len(parts) > 1 else service

        start_time = datetime.datetime.fromisoformat(f"{date}T{hour:02d}:00:00")
        end_time = start_time + datetime.timedelta(minutes=duration)

        conflict = s.execute(
            select(Appointment).where(
                Appointment.start_time < end_time,
                Appointment.end_time > start_time,
                Appointment.status != "cancelled",
            )
        ).scalars().first()

        if conflict:
            return render("booking.html", request,
                clinic_name=get_clinic_name(),
                today=date,
                hours=HOURS,
                services=SERVICE_OPTIONS,
                booked_slots={},
                error="That time slot conflicts with an existing booking.",
            )

        apt = Appointment(
            client_id=client.id,
            start_time=start_time,
            end_time=end_time,
            service_type=service_name,
            notes=notes.strip() if notes else None,
        )
        s.add(apt)
        s.commit()

        return render("booking_confirmation.html", request,
            clinic_name=get_clinic_name(),
            client_name=client.full_name,
            date=start_time.strftime("%A, %B %d, %Y"),
            time=f"{start_time.strftime('%I:%M %p')} — {end_time.strftime('%I:%M %p')}",
            service=service_name,
            duration=f"{duration} min",
        )
