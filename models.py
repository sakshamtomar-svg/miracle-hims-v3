from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from extensions import db

class Organization(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class Facility(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    city = db.Column(db.String(100), default="")
    active = db.Column(db.Boolean, default=True, nullable=False)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=False, index=True)
    facility_id = db.Column(db.Integer, db.ForeignKey("facility.id"), nullable=True, index=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(160), nullable=False)
    role = db.Column(db.String(30), nullable=False)  # admin, doctor, lab, pharmacist, radiologist, nurse, reception
    department = db.Column(db.String(80), default="")
    active = db.Column(db.Boolean, default=True, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=False, index=True)
    facility_id = db.Column(db.Integer, db.ForeignKey("facility.id"), nullable=False, index=True)
    uhid = db.Column(db.String(40), nullable=False)
    full_name = db.Column(db.String(160), nullable=False)
    dob = db.Column(db.Date, nullable=True)
    sex = db.Column(db.String(20), default="Unknown")
    phone_last4 = db.Column(db.String(4), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    __table_args__ = (db.UniqueConstraint("org_id", "uhid", name="uq_patient_org_uhid"),)

class Encounter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=False, index=True)
    facility_id = db.Column(db.Integer, db.ForeignKey("facility.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True, index=True)
    queue_no = db.Column(db.String(30), nullable=False)
    department = db.Column(db.String(80), nullable=False)
    status = db.Column(db.String(30), default="waiting", nullable=False)
    visit_date = db.Column(db.Date, default=date.today, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class Prescription(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=False, index=True)
    facility_id = db.Column(db.Integer, db.ForeignKey("facility.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False, index=True)
    encounter_id = db.Column(db.Integer, db.ForeignKey("encounter.id"), nullable=False, index=True)
    clinical_notes = db.Column(db.Text, default="")
    medication_plan = db.Column(db.Text, default="")
    investigations_plan = db.Column(db.Text, default="")
    status = db.Column(db.String(20), default="draft", nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

class AIAssistantLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    module = db.Column(db.String(40), nullable=False)
    prompt_redacted = db.Column(db.Text, nullable=False)
    response_text = db.Column(db.Text, nullable=False)
    provider = db.Column(db.String(80), default="safe-fallback")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class AuditEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    action = db.Column(db.String(100), nullable=False)
    resource_type = db.Column(db.String(80), default="")
    resource_id = db.Column(db.String(80), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
