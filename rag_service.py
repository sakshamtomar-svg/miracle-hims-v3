import os
import io
from typing import List, Dict
from pypdf import PdfReader
from openai import AsyncOpenAI
from psycopg2.extras import RealDictCursor
import database

embed_client = AsyncOpenAI(
    api_key=os.getenv("LLM_API_KEY", ""),
    base_url=os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/"),
)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-004")


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> List[str]:
    cleaned = " ".join(text.split())
    chunks = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunk = cleaned[start:end].strip()
        if len(chunk) > 50:
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


async def get_embedding(text: str) -> List[float]:
    resp = await embed_client.embeddings.create(model=EMBEDDING_MODEL, input=text[:3000])
    return resp.data[0].embedding


async def ingest_pdf_knowledge(
    file_bytes: bytes,
    source_name: str,
    hospital_id: str,
    practice_system: str,
    specialty: str,
) -> Dict:
    conn = database.get_conn()
    if conn is None:
        return {"ingested_chunks": 0, "message": "DATABASE_URL not configured; cannot persist RAG chunks."}

    reader = PdfReader(io.BytesIO(file_bytes))
    full_text = "\n".join([(page.extract_text() or "") for page in reader.pages])
    chunks = chunk_text(full_text)

    if not chunks:
        return {"ingested_chunks": 0, "message": "No extractable text found in PDF."}

    saved = 0
    try:
        with conn:
            with conn.cursor() as cur:
                for ch in chunks:
                    if database.PGVECTOR_ENABLED:
                        try:
                            vec = await get_embedding(ch)
                            vec_str = "[" + ",".join(map(str, vec)) + "]"
                            cur.execute(
                                """
                                INSERT INTO hospital_knowledge_chunks
                                (hospital_id, practice_system, specialty, source_name, chunk_text, embedding)
                                VALUES (%s, %s, %s, %s, %s, %s::vector)
                                """,
                                (hospital_id, practice_system, specialty, source_name, ch, vec_str),
                            )
                        except Exception:
                            cur.execute(
                                """
                                INSERT INTO hospital_knowledge_chunks
                                (hospital_id, practice_system, specialty, source_name, chunk_text)
                                VALUES (%s, %s, %s, %s, %s)
                                """,
                                (hospital_id, practice_system, specialty, source_name, ch),
                            )
                    else:
                        cur.execute(
                            """
                            INSERT INTO hospital_knowledge_chunks
                            (hospital_id, practice_system, specialty, source_name, chunk_text)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (hospital_id, practice_system, specialty, source_name, ch),
                        )
                    saved += 1
        return {"ingested_chunks": saved, "source_name": source_name, "hospital_id": hospital_id}
    finally:
        conn.close()


async def retrieve_hospital_context(
    query: str,
    hospital_id: str,
    practice_system: str,
    top_k: int = 4,
) -> List[Dict]:
    conn = database.get_conn()
    if conn is None:
        return []

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            if database.PGVECTOR_ENABLED:
                try:
                    q_vec = await get_embedding(query)
                    vec_str = "[" + ",".join(map(str, q_vec)) + "]"
                    cur.execute(
                        """
                        SELECT source_name, specialty, chunk_text
                        FROM hospital_knowledge_chunks
                        WHERE (hospital_id = %s OR hospital_id = 'GLOBAL')
                          AND practice_system = %s
                          AND embedding IS NOT NULL
                        ORDER BY embedding <=> %s::vector
                        LIMIT %s
                        """,
                        (hospital_id, practice_system, vec_str, top_k),
                    )
                    rows = [dict(r) for r in cur.fetchall()]
                    if rows:
                        return rows
                except Exception:
                    pass

            # Keyword fallback if pgvector or embedding unavailable
            cur.execute(
                """
                SELECT source_name, specialty, chunk_text
                FROM hospital_knowledge_chunks
                WHERE (hospital_id = %s OR hospital_id = 'GLOBAL')
                  AND practice_system = %s
                ORDER BY ts_rank(to_tsvector('english', chunk_text), plainto_tsquery('english', %s)) DESC
                LIMIT %s
                """,
                (hospital_id, practice_system, query[:200], top_k),
            )
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"RAG retrieval warning: {e}")
        return []
    finally:
        conn.close()
