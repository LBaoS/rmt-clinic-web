"""Digital intake form routes — consent + health history."""

import datetime

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import render
from app.models import Client, ClinicSettings, IntakeForm, get_engine

router = APIRouter(prefix="/intake", tags=["intake"])


def get_clinic_name() -> str:
    engine = get_engine()
    with Session(engine) as s:
        settings = s.execute(select(ClinicSettings)).scalars().first()
        return settings.clinic_name if settings else "RMT Clinic"


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
async def intake_form_page(request: Request, email: str = ""):
    return render("intake_form.html", request,
        clinic_name=get_clinic_name(),
        prefill_email=email,
    )


@router.post("", response_class=HTMLResponse)
async def submit_intake(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(""),
    date_of_birth: str = Form(""),
    consent_treatment: str = Form("off"),
    consent_assessment: str = Form("off"),
    primary_complaint: str = Form(""),
    pain_level: str = Form("0"),
    medical_conditions: str = Form(""),
    medications: str = Form(""),
    allergies: str = Form(""),
    surgeries: str = Form(""),
    current_treatments: str = Form(""),
    occupation: str = Form(""),
    activity_level: str = Form("sedentary"),
    sleep_quality: str = Form("fair"),
    stress_level: str = Form("5"),
    contraindications: str = Form(""),
    additional_notes: str = Form(""),
):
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
                date_of_birth=date_of_birth.strip() if date_of_birth else None,
            )
            s.add(client)
            s.flush()
        else:
            client.full_name = full_name.strip()
            if phone.strip():
                client.phone = phone.strip()
            if date_of_birth:
                client.date_of_birth = date_of_birth.strip()

        contra_list = []
        for key, val in request.form.items():
            if key.startswith("contra_") and val:
                contra_list.append(key.replace("contra_", "").replace("_", " "))

        intake = IntakeForm(
            client_id=client.id,
            consent_to_treatment=consent_treatment == "on",
            consent_to_assessment=consent_assessment == "on",
            consent_date=datetime.datetime.utcnow(),
            primary_complaint=primary_complaint.strip() if primary_complaint else None,
            pain_level=int(pain_level) if pain_level else None,
            medical_conditions=medical_conditions.strip() if medical_conditions else None,
            medications=medications.strip() if medications else None,
            allergies=allergies.strip() if allergies else None,
            surgeries=surgeries.strip() if surgeries else None,
            current_treatments=current_treatments.strip() if current_treatments else None,
            occupation=occupation.strip() if occupation else None,
            activity_level=activity_level if activity_level else None,
            sleep_quality=sleep_quality if sleep_quality else None,
            stress_level=int(stress_level) if stress_level else None,
            contraindications=", ".join(contra_list) if contra_list else None,
            additional_notes=additional_notes.strip() if additional_notes else None,
        )
        s.add(intake)
        s.commit()

        return render("intake_confirmation.html", request,
            clinic_name=get_clinic_name(),
            client_name=client.full_name,
        )
