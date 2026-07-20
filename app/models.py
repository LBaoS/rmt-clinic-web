"""Database models for the RMT clinic web service."""

import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, ForeignKey, create_engine
)
from sqlalchemy.orm import DeclarativeBase, relationship, Session


class Base(DeclarativeBase):
    pass


# ── Client ──────────────────────────────────────────────
class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False)
    phone = Column(String(50), nullable=True)
    date_of_birth = Column(String(20), nullable=True)  # stored as text for simplicity
    address = Column(Text, nullable=True)
    emergency_contact_name = Column(String(200), nullable=True)
    emergency_contact_phone = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    appointments = relationship("Appointment", back_populates="client")
    intake_forms = relationship("IntakeForm", back_populates="client")


# ── Appointment ─────────────────────────────────────────
class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    service_type = Column(String(200), nullable=False)  # "60 min Therapeutic Massage"
    status = Column(String(20), default="confirmed")     # confirmed | cancelled | completed
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    client = relationship("Client", back_populates="appointments")


# ── Therapist / Clinic Settings ─────────────────────────
class ClinicSettings(Base):
    __tablename__ = "clinic_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    clinic_name = Column(String(200), nullable=False, default="")
    clinic_address = Column(Text, nullable=False, default="")
    clinic_phone = Column(String(50), nullable=False, default="")
    clinic_email = Column(String(200), nullable=True)
    therapist_name = Column(String(200), nullable=False, default="")
    rmt_registration_no = Column(String(50), nullable=False, default="")
    admin_password_hash = Column(String(200), nullable=False, default="")


# ── Intake Form ─────────────────────────────────────────
class IntakeForm(Base):
    __tablename__ = "intake_forms"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    # Consent
    consent_to_treatment = Column(Boolean, nullable=False, default=True)
    consent_to_assessment = Column(Boolean, nullable=False, default=True)
    consent_date = Column(DateTime, default=datetime.datetime.utcnow)
    # Health history
    primary_complaint = Column(Text, nullable=True)
    pain_level = Column(Integer, nullable=True)  # 0-10
    medical_conditions = Column(Text, nullable=True)  # free text
    medications = Column(Text, nullable=True)
    allergies = Column(Text, nullable=True)
    surgeries = Column(Text, nullable=True)
    current_treatments = Column(Text, nullable=True)
    # Lifestyle
    occupation = Column(String(200), nullable=True)
    activity_level = Column(String(50), nullable=True)  # sedentary | moderate | active
    sleep_quality = Column(String(50), nullable=True)
    stress_level = Column(Integer, nullable=True)  # 0-10
    # Contraindications checklist (stored as comma-separated or text)
    contraindications = Column(Text, nullable=True)
    additional_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    client = relationship("Client", back_populates="intake_forms")


# ── DB Engine ───────────────────────────────────────────
def get_engine(db_path: str = "rmt_clinic.db"):
    return create_engine(f"sqlite:///{db_path}", echo=False)
