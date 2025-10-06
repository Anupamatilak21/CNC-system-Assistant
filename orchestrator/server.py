from fastmcp import FastMCP
from tools.unified_agent import cnc_sixsigma_unified
from agents.cnc_agent import cnc_generate_answer
from agents.sixsigma_agent import sixsigma_generate_answer
from agents.webscraper_agent import webscraper_generate_answer
from agents.cycletime_agent import cycletime_generate_answer
from prompts.cnc_prompts import get_cnc_system_prompt
from prompts.sixsigma_prompts import get_sixsigma_system_prompt
from prompts.webscraper_prompts import get_web_system_prompt
from prompts.cycletime_prompts import build_prompt

mcp = FastMCP("orchestrator-assistant")


# -------------------------------
# Unified MCP tool
# -------------------------------
@mcp.tool()
async def cnc_sixsigma_assistant(query: str):
    """Unified assistant for CNC and Six Sigma queries with semantic filtering and web fallback."""
    return await cnc_sixsigma_unified(query)

# -------------------------------
# Direct agent tools
# -------------------------------
@mcp.tool()
async def cnc_assistant(query: str):
    """Ask a question to the CNC Agent directly."""
    return await cnc_generate_answer(query)

@mcp.tool()
async def sixsigma_assistant(query: str):
    """Ask a question to the Six Sigma Agent directly."""
    return await sixsigma_generate_answer(query)

@mcp.tool()
async def webscraper_agent(query: str):
    """Ask a question to the Web Scraper Agent directly."""
    return await webscraper_generate_answer(query)

@mcp.tool()
async def cycletime_agent(query: str):
    """Ask a question to the Cycletime Agent directly."""
    return await cycletime_generate_answer(query)

# -------------------------------
# Prompts
# -------------------------------
@mcp.prompt(name="CNC System Prompt")
def cnc_system_prompt():
    return {"messages": [{"role": "system", "content": get_cnc_system_prompt()}]}

@mcp.prompt(name="Six Sigma System Prompt")
def sixsigma_system_prompt():
    return {"messages": [{"role": "system", "content": get_sixsigma_system_prompt()}]}

@mcp.prompt(name="Web Scraper System Prompt")
def web_system_prompt():
    return {"messages": [{"role": "system", "content": get_web_system_prompt()}]}

@mcp.prompt(name="Cycletime System Prompt")
def cycletime_system_prompt():
    return{"messages": [{"role":"system", "content": build_prompt()}]}
# -------------------------------
# Run MCP server
# -------------------------------
if __name__ == "__main__":
    print("🚀 Starting Orchestrator MCP server on http://127.0.0.1:3001")
    mcp.run(transport="http", host="127.0.0.1", port=3001)