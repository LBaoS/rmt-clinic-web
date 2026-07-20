"""Admin dashboard routes — password-protected, local-use only."""

import datetime

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from passlib.hash import bcrypt
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.main import render
from app.models import (
    Appointment, Client, ClinicSettings, IntakeForm, get_engine,
)

router = APIRouter(prefix="/admin", tags=["admin"])

ADMIN_COOKIE = "rmt_admin_session"


def hash_password(pw: str) -> str:
    return bcrypt.hash(pw)


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.verify(pw, hashed)
    except Exception:
        return False


def get_admin(request: Request) -> bool:
    return request.cookies.get(ADMIN_COOKIE) == "authenticated"


@router.get("/setup", response_class=HTMLResponse)
async def setup_page(request: Request):
    engine = get_engine()
    with Session(engine) as s:
        existing = s.execute(select(ClinicSettings)).scalars().first()
        if existing and existing.admin_password_hash:
            return RedirectResponse(url="/admin/login", status_code=303)

    return render("admin/setup.html", request)


@router.post("/setup")
async def setup_submit(
    request: Request,
    clinic_name: str = Form(...),
    clinic_address: str = Form(...),
    clinic_phone: str = Form(...),
    clinic_email: str = Form(""),
    therapist_name: str = Form(...),
    rmt_registration_no: str = Form(...),
    admin_password: str = Form(...),
):
    engine = get_engine()
    with Session(engine) as s:
        existing = s.execute(select(ClinicSettings)).scalars().first()
        if existing and existing.admin_password_hash:
            return RedirectResponse(url="/admin/login", status_code=303)

        settings = ClinicSettings(
            clinic_name=clinic_name.strip(),
            clinic_address=clinic_address.strip(),
            clinic_phone=clinic_phone.strip(),
            clinic_email=clinic_email.strip() if clinic_email else None,
            therapist_name=therapist_name.strip(),
            rmt_registration_no=rmt_registration_no.strip(),
            admin_password_hash=hash_password(admin_password),
        )
        s.add(settings)
        s.commit()

    response = RedirectResponse(url="/admin", status_code=303)
    response.set_cookie(ADMIN_COOKIE, "authenticated", httponly=True)
    return response


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if get_admin(request):
        return RedirectResponse(url="/admin", status_code=303)
    return render("admin/login.html", request)


@router.post("/login")
async def login_submit(request: Request, password: str = Form(...)):
    engine = get_engine()
    with Session(engine) as s:
        settings = s.execute(select(ClinicSettings)).scalars().first()
        if not settings:
            return RedirectResponse(url="/admin/setup", status_code=303)

    if not verify_password(password, settings.admin_password_hash):
        return render("admin/login.html", request, error="Wrong password")

    response = RedirectResponse(url="/admin", status_code=303)
    response.set_cookie(ADMIN_COOKIE, "authenticated", httponly=True)
    return response


@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/admin/login", status_code=303)
    response.delete_cookie(ADMIN_COOKIE)
    return response


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    if not get_admin(request):
        return RedirectResponse(url="/admin/login", status_code=303)

    engine = get_engine()
    with Session(engine) as s:
        settings = s.execute(select(ClinicSettings)).scalars().first()
        if not settings:
            return RedirectResponse(url="/admin/setup", status_code=303)

        today = datetime.date.today()
        start = datetime.datetime.combine(today, datetime.time.min)
        end = datetime.datetime.combine(today, datetime.time.max)
        today_apts = s.execute(
            select(Appointment)
            .where(Appointment.start_time >= start, Appointment.start_time <= end,
                   Appointment.status != "cancelled")
            .order_by(Appointment.start_time)
        ).scalars().all()

        week_end = end + datetime.timedelta(days=7)
        upcoming = s.execute(
            select(Appointment)
            .where(Appointment.start_time > end, Appointment.start_time <= week_end,
                   Appointment.status != "cancelled")
            .order_by(Appointment.start_time)
        ).scalars().all()

        recent_intakes = s.execute(
            select(IntakeForm).order_by(desc(IntakeForm.created_at)).limit(10)
        ).scalars().all()

        intakes_with_client = []
        for inf in recent_intakes:
            client = s.get(Client, inf.client_id)
            intakes_with_client.append((inf, client))

        apt_data = [(a, s.get(Client, a.client_id)) for a in today_apts]
        up_apt_data = [(a, s.get(Client, a.client_id)) for a in upcoming]

    return render("admin/dashboard.html", request,
        clinic_name=settings.clinic_name,
        today_apts=apt_data,
        upcoming_apts=up_apt_data,
        intakes=intakes_with_client,
        today_str=today.strftime("%A, %B %d, %Y"),
    )


@router.post("/appointments/{apt_id}/cancel")
async def cancel_appointment(request: Request, apt_id: int):
    if not get_admin(request):
        return RedirectResponse(url="/admin/login", status_code=303)

    engine = get_engine()
    with Session(engine) as s:
        apt = s.get(Appointment, apt_id)
        if apt:
            apt.status = "cancelled"
            s.commit()

    return RedirectResponse(url="/admin", status_code=303)
