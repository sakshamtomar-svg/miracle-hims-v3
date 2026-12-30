import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Optional, List, Dict

DATABASE_URL = os.getenv("DATABASE_URL", "")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "768"))
PGVECTOR_ENABLED = False


def get_conn():
    if not DATABASE_URL:
        return None
    return psycopg2.connect(DATABASE_URL)


def init_db() -> Dict[str, bool]:
    global PGVECTOR_ENABLED
    conn = get_conn()
    if conn is None:
        return {"db_connected": False, "pgvector": False}

    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            try:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                PGVECTOR_ENABLED = True
            except Exception:
                PGVECTOR_ENABLED = False

            if PGVECTOR_ENABLED:
                cur.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS hospital_knowledge_chunks (
                        id SERIAL PRIMARY KEY,
                        hospital_id VARCHAR(100) NOT NULL,
                        practice_system VARCHAR(20) NOT NULL,
                        specialty VARCHAR(100) NOT NULL,
                        source_name VARCHAR(255) NOT NULL,
                        chunk_text TEXT NOT NULL,
                        embedding vector({EMBEDDING_DIM}),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )
            else:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS hospital_knowledge_chunks (
                        id SERIAL PRIMARY KEY,
                        hospital_id VARCHAR(100) NOT NULL,
                        practice_system VARCHAR(20) NOT NULL,
                        specialty VARCHAR(100) NOT NULL,
                        source_name VARCHAR(255) NOT NULL,
                        chunk_text TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS consultation_logs (
                    id SERIAL PRIMARY KEY,
                    hospital_id VARCHAR(100) NOT NULL,
                    doctor_reg_no VARCHAR(100) NOT NULL,
                    practice_system VARCHAR(20) NOT NULL,
                    specialty VARCHAR(100) NOT NULL,
                    patient_summary TEXT,
                    cds_output JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
        return {"db_connected": True, "pgvector": PGVECTOR_ENABLED}
    except Exception as e:
        print(f"DB init warning: {e}")
        return {"db_connected": False, "pgvector": False}
    finally:
        conn.close()


def save_consultation_log(
    hospital_id: str,
    doctor_reg_no: str,
    practice_system: str,
    specialty: str,
    patient_summary: str,
    cds_output: dict
) -> None:
    conn = get_conn()
    if conn is None:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO consultation_logs
                    (hospital_id, doctor_reg_no, practice_system, specialty, patient_summary, cds_output)
                    VALUES (%s, %s, %s, %s, %s, %s::jsonb)
                    """,
                    (
                        hospital_id,
                        doctor_reg_no,
                        practice_system,
                        specialty,
                        patient_summary[:500],
                        json.dumps(cds_output),
                    ),
                )
    except Exception as e:
        print(f"Log save warning: {e}")
    finally:
        conn.close()


def get_recent_consultations(doctor_reg_no: str, limit: int = 10) -> List[Dict]:
    conn = get_conn()
    if conn is None:
        return []
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, hospital_id, practice_system, specialty, patient_summary, cds_output, created_at
                FROM consultation_logs
                WHERE doctor_reg_no = %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (doctor_reg_no, limit),
            )
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        print(f"Fetch history warning: {e}")
        return []
    finally:
        conn.close()
