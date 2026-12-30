# MIRACLE HIMS Enterprise — starter implementation

This is a new, independent Flask foundation for MIRACLE HIMS. It does not modify or connect to the existing V2 deployment or database.

## Included in this starter
- Flask application factory, SQLAlchemy, Flask-Migrate, Flask-Login and CSRF protection.
- Organization/facility-scoped users and records.
- Initial organization setup and login.
- Patient registration with generated UHID and minimal phone data retention.
- OPD encounter queue API and a three-column encounter-linked prescription draft.
- Role-gated AI Copilot API with configurable OpenAI-compatible endpoint, redaction and safe fallback.
- AI query and audit logs.
- Responsive navy/clinical-blue interface and department workspace landing dashboard.

## Important scope boundary
This is a secure-oriented starter vertical slice, not a certified or production-ready HIMS. It does not yet implement the full 41 modules, full clinical CDS, validated lab SOP catalogue, LIS/RIS, pharmacy batch accounting, payments, electronic signatures, FHIR/ABDM certification or production-grade identity governance. Do not use real patient data until security, privacy, clinical validation, backups, monitoring and regulatory reviews are completed.

The AI endpoint is a general departmental workflow assistant. Do not submit patient identifiers or sensitive clinical details. It does not retrieve patient records or generate patient-specific diagnosis or treatment.

## Local setup
1. Python 3.12 recommended.
2. Create and activate a virtual environment.
3. `pip install -r requirements.txt`
4. Set `SECRET_KEY` to a long random secret.
5. For local development only, set `COOKIE_SECURE=false`.
6. Run `flask --app wsgi:app db init`
7. Run `flask --app wsgi:app db migrate -m "initial schema"`
8. Run `flask --app wsgi:app db upgrade`
9. Run `flask --app wsgi:app run`

Visit `/setup` once to create the first organization administrator. The route returns 404 after the first user exists.

## Render
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn wsgi:app --workers 2 --threads 4 --timeout 120`
- Add a new Render PostgreSQL database and set `DATABASE_URL` to its internal connection string.
- Add `SECRET_KEY` as a secret environment variable.
- Add `COOKIE_SECURE=true`.
- Add `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL_MEDIUM`, `LLM_MODEL_ADVANCED` only when using an approved provider.
- Set `AI_DEMO_MODE=true` until the provider is configured and validated.
- Run migrations as a controlled release step: `flask --app wsgi:app db upgrade`. Never point this service at the V2 database.

## AI environment
`LLM_BASE_URL` is the provider's OpenAI-compatible API root. The code appends `/chat/completions`. Do not commit credentials. The fallback response does not pretend to be a clinical answer.

## Next engineering milestones
1. Add full facility/department RBAC and membership lifecycle.
2. Add patient/encounter access policies and immutable audit trails.
3. Implement LIS specimen/analyte/result models and validated SOP retrieval.
4. Implement RIS orders, modality scheduling, report authorization and PACS adapter.
5. Implement pharmacy batches, stock ledger, expiry and reorder analytics.
6. Implement deterministic, clinically validated CDS separately from LLM orchestration.
7. Add tests for tenant isolation, role escalation, CSRF, concurrency, migrations and clinical safety rules.
