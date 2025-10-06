# agents/sixsigma_agent.py
import asyncio
import google.generativeai as genai
from sentence_transformers import SentenceTransformer
from db import get_db_connection
from prompts.sixsigma_prompts import SIXSIGMA_SYSTEM_PROMPT, SIXSIGMA_MANUAL_SUMMARY

embed_model = SentenceTransformer("all-MiniLM-L6-v2")

async def sixsigma_search_similar(query: str, top_k: int = 3):
    query_embedding = embed_model.encode(query).tolist()
    vector_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
    conn = await get_db_connection()
    try:
        rows = await conn.fetch(
            """
            SELECT document_id, filename, chunk_text
            FROM six_sigma_pdf_embeddings
            ORDER BY embedding <-> $1::vector
            LIMIT $2;
            """,
            vector_str,
            top_k,
        )
    finally:
        await conn.close()
    return rows

async def sixsigma_generate_answer(query: str, top_k: int = 3):
    retrieved = await sixsigma_search_similar(query, top_k)
    if not retrieved:
        return {"answer": "I don’t have enough information in my Six Sigma database.", "sources": []}

    chunks = [r[2] for r in retrieved]
    context = "\n".join(chunks)

    prompt = f"""
{SIXSIGMA_SYSTEM_PROMPT}

Knowledge Summary:
{SIXSIGMA_MANUAL_SUMMARY}

Relevant Extracts:
{context}

User Question:
{query}

Answer:
"""
    loop = asyncio.get_event_loop()
    model = genai.GenerativeModel("gemini-2.0-flash")
    gen_resp = await loop.run_in_executor(None, lambda: model.generate_content(
        prompt,
        generation_config={"temperature": 0, "max_output_tokens": 800}
    ))

    return {
        "answer": (gen_resp.text or "").strip(),
        "sources": [{"id": r[0], "filename": r[1]} for r in retrieved]
    }
