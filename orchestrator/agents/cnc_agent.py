# agents/cnc_agent.py
import google.generativeai as genai
from sentence_transformers import SentenceTransformer
from db import get_db_connection
from prompts.cnc_prompts import CNC_SYSTEM_PROMPT, CNC_MANUAL_SUMMARY
import asyncio

embed_model = SentenceTransformer("all-MiniLM-L6-v2")

async def cnc_search_similar(query: str, top_k: int = 3):
    query_embedding = embed_model.encode(query).tolist()    
    vector_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

    conn = await get_db_connection()
    try:
        rows = await conn.fetch(
            """
            SELECT id, pdf_name, chunk_text
            FROM pdf_embeddings
            ORDER BY embedding <-> $1::vector
            LIMIT $2;
            """,
            vector_str,   # use string here
            top_k,
        )
    finally:
        await conn.close()

    return rows

async def cnc_generate_answer(query: str, top_k: int = 3):
    retrieved = await cnc_search_similar(query, top_k)
    if not retrieved:
        return {"answer": "I don’t have enough information in my CNC database.", "sources": []}

    chunks = [r[2] for r in retrieved]
    context = "\n".join(chunks)

    prompt = f"""
{CNC_SYSTEM_PROMPT}

Manual Summary:
{CNC_MANUAL_SUMMARY}

Relevant Extracts:
{context}

User Question:
{query}

Answer:
"""
    loop = asyncio.get_event_loop()
    model = genai.GenerativeModel("models/gemini-2.0-flash")

    resp = await loop.run_in_executor(
        None,
        lambda: model.generate_content(
            prompt,
            generation_config={"temperature": 0, "max_output_tokens": 800}
        )
    )

    return {
        "answer": (resp.text or "").strip(),
        "sources": [{"id": r["id"], "pdf": r["pdf_name"]} for r in retrieved]
    }