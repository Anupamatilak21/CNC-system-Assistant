import os
import json
import asyncio
import asyncpg
from datetime import date, datetime, timedelta
from decimal import Decimal
from fastmcp import FastMCP
from google.generativeai import GenerativeModel, configure
from dotenv import load_dotenv
import re

load_dotenv()

mcp = FastMCP(name="tenant-cnc-agent-prefilter")

DB_CONFIG = {
    "database": os.getenv("DB_NAME", "postgres"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "om77.it"),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
}

configure(api_key=os.getenv("GEMINI_API_KEY"))
gemini = GenerativeModel("gemini-2.0-flash")

# -------------------------------
# FLEXIBLE DATE PARSER
# -------------------------------
def parse_relative_dates(text: str):
    """
    Parse phrases like 'first week of June', 'last week of June', 'June 1-7'
    to return start_date and end_date as date objects.
    """
    text = text.lower()
    today = date.today()
    start_date = end_date = None

    # Match patterns like 'first week of june', 'second week of june'
    m_week = re.search(r"(first|second|third|fourth|last)\s+week\s+of\s+(\w+)", text)
    if m_week:
        week_map = {"first": 0, "second": 1, "third": 2, "fourth": 3, "last": -1}
        week_number = week_map[m_week.group(1)]
        month_name = m_week.group(2)
        try:
            month_number = datetime.strptime(month_name, "%B").month
        except ValueError:
            try:
                month_number = datetime.strptime(month_name, "%b").month
            except ValueError:
                return None, None

        first_day_month = date(today.year, month_number, 1)
        if week_number >= 0:
            start_date = first_day_month + timedelta(days=week_number * 7)
            end_date = start_date + timedelta(days=6)
        else:  # last week
            if month_number == 12:
                first_day_next_month = date(today.year + 1, 1, 1)
            else:
                first_day_next_month = date(today.year, month_number + 1, 1)
            last_day_month = first_day_next_month - timedelta(days=1)
            start_date = last_day_month - timedelta(days=6)
            end_date = last_day_month
        return start_date, end_date

    # Match ranges like 'June 1-7'
    m_range = re.search(r"(\d{1,2})-(\d{1,2})\s+of\s+(\w+)", text)
    if m_range:
        day_start, day_end, month_name = int(m_range.group(1)), int(m_range.group(2)), m_range.group(3)
        try:
            month_number = datetime.strptime(month_name, "%B").month
        except ValueError:
            try:
                month_number = datetime.strptime(month_name, "%b").month
            except ValueError:
                return None, None
        start_date = date(today.year, month_number, day_start)
        end_date = date(today.year, month_number, day_end)
        return start_date, end_date

    # Fallbacks
    if "today" in text:
        return today, today
    elif "yesterday" in text:
        return today - timedelta(days=1), today - timedelta(days=1)
    elif "last week" in text:
        last_sunday = today - timedelta(days=today.weekday() + 1)
        start_date = last_sunday - timedelta(days=6)
        return start_date, last_sunday
    elif "this week" in text:
        start_date = today - timedelta(days=today.weekday())
        return start_date, today
    elif "last month" in text:
        first_day_this_month = today.replace(day=1)
        last_day_last_month = first_day_this_month - timedelta(days=1)
        start_date = last_day_last_month.replace(day=1)
        return start_date, last_day_last_month
    elif "this month" in text:
        start_date = today.replace(day=1)
        return start_date, today

    return None, None

# -------------------------------
# FILTER PARSER
# -------------------------------
def parse_filters(user_query: str):
    """
    Extract tenantid, machineid from natural query.
    """
    text = user_query.lower()
    tenantid = None
    machineid = None

    tenant_match = re.search(r"tenant\s*(\d+)", text)
    if tenant_match:
        tenantid = int(tenant_match.group(1))

    machine_match = re.search(r"machine\s*([A-Za-z0-9]+)", text)
    if machine_match:
        machineid = machine_match.group(1)

    return tenantid, machineid

# -------------------------------
# FETCH DATA
# -------------------------------
async def fetch_filtered_rows(tenantid=None, start_date=None, end_date=None, machineid=None, limit: int = 100):
    query = "SELECT * FROM cnc.ft_cycletime_analysis WHERE TRUE"
    params = []

    if tenantid is not None:
        query += f" AND tenantid = ${len(params)+1}"
        params.append(tenantid)

    if start_date is not None:
        if end_date is not None and start_date != end_date:
            query += f" AND date BETWEEN ${len(params)+1} AND ${len(params)+2}"
            params.extend([start_date, end_date])
        else:
            query += f" AND date = ${len(params)+1}"
            params.append(start_date)

    if machineid is not None:
        query += f" AND LOWER(machineid) = LOWER(${len(params)+1})"
        params.append(machineid)

    query += f" ORDER BY date DESC LIMIT {limit}"

    conn = await asyncpg.connect(**DB_CONFIG)
    rows = await conn.fetch(query, *params)
    await conn.close()

    results = []
    for r in rows:
        row_dict = dict(r)
        for k, v in row_dict.items():
            if isinstance(v, str):
                try:
                    row_dict[k] = json.loads(v)
                except:
                    pass
            elif isinstance(v, (date, datetime)):
                row_dict[k] = v.isoformat()
            elif isinstance(v, Decimal):
                row_dict[k] = float(v)
            elif v is None:
                row_dict[k] = {}
        results.append(row_dict)
    return results

# -------------------------------
# MCP TOOL
# -------------------------------
@mcp.tool(
    name="cycle_time_agent",
    description="Answer CNC queries using local parsing and pre-filtered data"
)
async def tenant_cnc_dynamic_prefilter_dates(user_query: str):
    try:
        tenantid, machineid = parse_filters(user_query)
        start_date, end_date = parse_relative_dates(user_query)

        rows = await fetch_filtered_rows(tenantid, start_date, end_date, machineid)
        if not rows:
            return "No data found matching your query."

        # Summarize JSON
        rows_summarized = [
            {
                "date": r.get("date"),
                "tenantid": r.get("tenantid"),
                "machineid": r.get("machineid"),
                "time_series_analysis": r.get("time_series_analysis", {}),
                "time_based_patterns": r.get("time_based_patterns", {}),
            }
            for r in rows
        ]

        context = f"""
You are an expert CNC data analyst. You have the filtered JSON records below.
Instructions:
- Only use the provided data.
- Do not guess or fabricate missing values.Ask the user if to require that missing value to answer the question correctly and consisely.
- Summarize nested JSON clearly.
- Answer concisely based on the user's query.
"""

        prompt = f"""
{context}

Filtered CNC data:
{json.dumps(rows_summarized, indent=2)}

Question: {user_query}
Answer using only the above data.
"""

        gen_resp = gemini.generate_content(prompt)
        answer = gen_resp.text.strip() if gen_resp.text else "No answer could be generated."
        return answer

    except Exception as e:
        return f"Execution error: {e}"

# -------------------------------
# MAIN ENTRY
# -------------------------------
if _name_ == "_main_":
    print("🚀 Tenant CNC Dynamic Prefilter Agent running at http://0.0.0.0:8000")
    mcp.run(host="0.0.0.0", port=8000, transport="http")