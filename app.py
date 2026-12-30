import re
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import func
from config import Config
from extensions import db, migrate, login_manager, csrf
from models import Organization, Facility, User, Patient, Encounter, Prescription, AIAssistantLog, AuditEvent
from security import roles_required, tenant_query
from ai_gateway import MODULE_ROLES, ask_copilot, redact

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Set SECRET_KEY in the environment before starting the app.")
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "login"
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.get("/")
    def home():
        return redirect(url_for("dashboard") if current_user.is_authenticated else url_for("login"))

    @app.route("/setup", methods=["GET", "POST"])
    def setup():
        if User.query.first():
            abort(404)
        if request.method == "POST":
            org_name = request.form.get("organization", "").strip()
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if not all([org_name, name, email, password]) or len(password) < 12:
                flash("Complete all fields. Use a password of at least 12 characters.", "error")
                return render_template("setup.html")
            slug = re.sub(r"[^a-z0-9]+", "-", org_name.lower()).strip("-")[:90] or "clinic"
            if Organization.query.filter_by(slug=slug).first():
                slug = slug + "-" + str(Organization.query.count() + 1)
            org = Organization(name=org_name, slug=slug)
            db.session.add(org)
            db.session.flush()
            facility = Facility(org_id=org.id, name="Main Facility")
            db.session.add(facility)
            db.session.flush()
            user = User(org_id=org.id, facility_id=facility.id, email=email, full_name=name, role="admin")
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Organization created. Please sign in.", "success")
            return redirect(url_for("login"))
        return render_template("setup.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = User.query.filter(func.lower(User.email) == request.form.get("email", "").lower()).first()
            if user and user.active and user.check_password(request.form.get("password", "")):
                login_user(user)
                return redirect(url_for("dashboard"))
            flash("Invalid credentials.", "error")
        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("login"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        patients = tenant_query(Patient).count()
        waiting = tenant_query(Encounter).filter_by(status="waiting").count()
        encounters = tenant_query(Encounter).filter_by(visit_date=date.today()).count()
        return render_template("dashboard.html", patients=patients, waiting=waiting, encounters=encounters)

    @app.route("/patients", methods=["GET", "POST"])
    @login_required
    @roles_required("admin", "reception", "doctor", "nurse")
    def patients():
        if request.method == "POST":
            name = request.form.get("full_name", "").strip()
            if not name or not current_user.facility_id:
                flash("Patient name and assigned facility are required.", "error")
                return redirect(url_for("patients"))
            count = tenant_query(Patient).count() + 1
            patient = Patient(
                org_id=current_user.org_id, facility_id=current_user.facility_id,
                uhid=f"MH-{current_user.org_id:03d}-{count:06d}",
                full_name=name, sex=request.form.get("sex", "Unknown"),
                phone_last4=re.sub(r"\D", "", request.form.get("phone", ""))[-4:]
            )
            db.session.add(patient)
            db.session.flush()
            db.session.add(AuditEvent(org_id=current_user.org_id, user_id=current_user.id, action="patient.created", resource_type="Patient", resource_id=str(patient.id)))
            db.session.commit()
            flash(f"Patient registered: {patient.uhid}", "success")
            return redirect(url_for("patients"))
        rows = tenant_query(Patient).order_by(Patient.created_at.desc()).limit(200).all()
        return render_template("patients.html", patients=rows)

    @app.post("/api/queue")
    @login_required
    @roles_required("admin", "reception", "doctor", "nurse")
    def create_queue_entry():
        data = request.get_json(silent=True) or {}
        patient = tenant_query(Patient).filter_by(id=data.get("patient_id")).first_or_404()
        if not current_user.facility_id or patient.facility_id != current_user.facility_id:
            abort(403)
        department = (data.get("department") or current_user.department or "OPD")[:80]
        today_count = tenant_query(Encounter).filter_by(visit_date=date.today(), department=department).count() + 1
        encounter = Encounter(
            org_id=current_user.org_id, facility_id=current_user.facility_id,
            patient_id=patient.id, doctor_id=data.get("doctor_id"),
            queue_no=f"{department[:3].upper()}-{today_count:03d}",
            department=department, status="waiting"
        )
        db.session.add(encounter)
        db.session.flush()
        db.session.add(AuditEvent(org_id=current_user.org_id, user_id=current_user.id, action="queue.created", resource_type="Encounter", resource_id=str(encounter.id)))
        db.session.commit()
        return jsonify({"encounter_id": encounter.id, "queue_no": encounter.queue_no, "status": encounter.status}), 201

    @app.get("/api/queue")
    @login_required
    def queue():
        q = tenant_query(Encounter).filter_by(visit_date=date.today())
        if current_user.role == "doctor":
            q = q.filter(Encounter.doctor_id == current_user.id)
        rows = q.order_by(Encounter.created_at.asc()).limit(300).all()
        return jsonify([{"id": x.id, "queue_no": x.queue_no, "patient_id": x.patient_id, "department": x.department, "status": x.status} for x in rows])

    @app.route("/encounter/<int:encounter_id>/prescription", methods=["GET", "POST"])
    @login_required
    @roles_required("doctor", "admin")
    def prescription(encounter_id):
        enc = tenant_query(Encounter).filter_by(id=encounter_id).first_or_404()
        if current_user.role == "doctor" and enc.doctor_id not in (None, current_user.id):
            abort(403)
        rx = Prescription.query.filter_by(org_id=current_user.org_id, encounter_id=enc.id).first()
        if request.method == "POST":
            if enc.status == "completed":
                abort(409)
            if not rx:
                rx = Prescription(org_id=current_user.org_id, facility_id=enc.facility_id, patient_id=enc.patient_id, encounter_id=enc.id, created_by=current_user.id)
                db.session.add(rx)
            rx.clinical_notes = request.form.get("clinical_notes", "")[:12000]
            rx.medication_plan = request.form.get("medication_plan", "")[:12000]
            rx.investigations_plan = request.form.get("investigations_plan", "")[:12000]
            db.session.add(AuditEvent(org_id=current_user.org_id, user_id=current_user.id, action="prescription.saved", resource_type="Prescription", resource_id=str(enc.id)))
            db.session.commit()
            flash("Prescription draft saved.", "success")
            return redirect(url_for("prescription", encounter_id=enc.id))
        patient = tenant_query(Patient).filter_by(id=enc.patient_id).first_or_404()
        return render_template("prescription.html", encounter=enc, patient=patient, prescription=rx)

    @app.post("/api/ai/copilot")
    @login_required
    def ai_copilot():
        data = request.get_json(silent=True) or {}
        module = data.get("module", "")
        prompt = (data.get("prompt") or "").strip()
        if module not in MODULE_ROLES or current_user.role not in MODULE_ROLES[module]:
            abort(403)
        if not prompt or len(prompt) > 12000:
            return jsonify({"error": "Prompt must contain 1–12000 characters."}), 400
        safe_prompt = redact(prompt)
        answer, provider = ask_copilot(module, safe_prompt)
        db.session.add(AIAssistantLog(org_id=current_user.org_id, user_id=current_user.id, module=module, prompt_redacted=safe_prompt, response_text=answer, provider=provider))
        db.session.add(AuditEvent(org_id=current_user.org_id, user_id=current_user.id, action=f"ai.query.{module}", resource_type="AIAssistantLog"))
        db.session.commit()
        return jsonify({"module": module, "answer": answer, "provider": provider, "clinical_authorization": "Human professional review required."})

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "MIRACLE HIMS"}), 200

    return app
