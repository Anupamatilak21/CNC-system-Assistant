import os
from dotenv import load_dotenv
import google.generativeai as genai
from agents.cnc_agent import cnc_generate_answer
from agents.sixsigma_agent import sixsigma_generate_answer
from agents.webscraper_agent import webscraper_generate_answer
import asyncio
import json

# Load environment
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)


async def cnc_sixsigma_unified(query: str):
    """Async Unified CNC + Six Sigma assistant with semantic filtering and web fallback."""

    # Step 0: Run CNC and Six Sigma agents concurrently
    cnc_task = asyncio.create_task(cnc_generate_answer(query))
    sigma_task = asyncio.create_task(sixsigma_generate_answer(query))
    cnc_result, sigma_result = await asyncio.gather(cnc_task, sigma_task)

    cnc_answer = cnc_result.get("answer", "").strip()
    sigma_answer = sigma_result.get("answer", "").strip()

    # Step 1: Semantic filter using Gemini
    filter_prompt = f"""
You are a semantic filter. 
Task: Keep only meaningful, factual, and directly helpful content from the agent answers. 
Ignore filler, disclaimers, or requests for more context.

User query: {query}

Agent answers:
CNC: {cnc_answer}
Six Sigma: {sigma_answer}

Return cleaned answers in JSON like this:
{{
  "cnc": "<filtered CNC answer or empty if none valid>",
  "sixsigma": "<filtered Six Sigma answer or empty if none valid>"
}}
"""
    loop = asyncio.get_event_loop()
    model = genai.GenerativeModel("gemini-2.0-flash")
    resp = await loop.run_in_executor(
        None,
        lambda: model.generate_content(filter_prompt, generation_config={"temperature": 0})
    )
    filtered = (resp.text or "").strip()

    try:
        filtered_data = json.loads(filtered)
        cnc_clean = filtered_data.get("cnc", "").strip()
        sigma_clean = filtered_data.get("sixsigma", "").strip()
    except Exception:
        cnc_clean, sigma_clean = cnc_answer, sigma_answer  # fallback

    # Step 2: Decide final output
    if cnc_clean and sigma_clean:
        unify_prompt = f"""
User query: {query}

CNC answer: {cnc_clean}
Six Sigma answer: {sigma_clean}

Merge both into a single, natural response.
Do not mention which domain the answer came from.
"""
        resp2 = await loop.run_in_executor(
            None,
            lambda: model.generate_content(unify_prompt, generation_config={"temperature": 0})
        )
        final_answer = (resp2.text or "").strip()
    elif cnc_clean:
        final_answer = cnc_clean
    elif sigma_clean:
        final_answer = sigma_clean
    else:
        # fallback to webscraper if both empty
        return await webscraper_generate_answer(query)

    return {
        "agent": "Unified Semantic Assistant",
        "answer": final_answer,
        "sources": {"cnc": cnc_result, "sixsigma": sigma_result}
    }