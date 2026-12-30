# MIRACLE HIMS — Consolidated source bundle and audit status

Build date: 30 December 2026

## What is in this ZIP

1. `application/` — the richest previously generated V3 Flask starter (`miracle_hims_enterprise_starter.zip`) unpacked as the working baseline. It includes backend, templates, CSS/JS, AI gateway, models, configuration, and the MIRACLE logo asset that was present in that archive.
2. `clinical_cds_source_as_uploaded/` — the four separately uploaded Doctor CDS Python files preserved byte-for-byte: clinical calculators, database, pharmacy service, and RAG service.
3. `module_registry/registry.json` — the 41-module registry from the latest uploaded V2 starter ZIP.
4. `source_archives/` — all earlier ZIP packages preserved intact so that code from different iterations is not silently discarded.

## Critical scope truth

This is a consolidated source bundle, NOT a completed production HIMS and NOT proof that all 41 modules are fully implemented. The latest V2 upload contains a module registry and a very small starter app; registry entries are not working module implementations. Earlier V3 archives are different partial starters and have therefore been preserved separately rather than merged blindly.

The four uploaded CDS files are included as source material, not yet safely integrated into the Flask application. The user also pasted `main.py` and `orchestrator.py` code in chat; those exact files were not supplied as separate Library attachments in the materialized source set, so this bundle does not fabricate or replace their contents. They must be reattached or pasted again for a faithful code-level integration.

## Findings that must be resolved before any real clinic deployment

- The uploaded FastAPI CDS service uses caller-supplied doctor/hospital identifiers and does not establish authenticated tenant context. Doctor registration string length is not licence verification.
- The CDS history endpoint is keyed by doctor registration number rather than a verified authenticated user and tenant.
- Wildcard CORS with credentials is unsafe for a deployed clinical service.
- Uploaded PDFs need size, MIME/signature, malware, storage, and access-control checks.
- Clinical calculator thresholds and hard-coded alerts require clinician governance and validation; invalid height must not silently become a default, and adult BMI categories must not be applied to children.
- Pharmacy external lookup needs robust empty-result, timeout, rate-limit, and source-jurisdiction handling. A failed external lookup must not be described as an active LLM audit.
- RAG documents need tenant/facility permissions, source provenance, versioning, approval state, and retrieval relevance thresholds.
- LLM output needs strict schema validation, source citations, data minimisation, clinician review, and audit records. It must not autonomously diagnose, prescribe, or authorise care.
- Database DDL should be handled through versioned migrations, not by creating production tables during service startup.
- The starter's deployment/migration flow needs verification and test migrations before use. Do not point it at the existing V2 database.
- Authentication, tenant isolation, RBAC, audit coverage, CSRF, rate limiting, secrets handling, backups/restore, monitoring, and independent security testing need completion.
- No real patient data should be entered. Use clearly labelled synthetic records for demonstrations.

## Safe versioning/deployment rule

Keep the existing V2 Render service, branch, and database untouched. Deploy any V3 work only to a separate branch/repository, separate Render service, and separate database after tests and migrations are verified.

## Validation status

This archive is a source consolidation. No claim is made that the whole product passed integration, security, clinical, or deployment tests. Individual source archives may contain incompatible package layouts and duplicate filenames. Review `source_archives/` before choosing or porting code.
