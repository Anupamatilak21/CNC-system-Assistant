import os
import json
import asyncio
from textwrap import dedent
import nest_asyncio
from dotenv import load_dotenv
from agno.tools.mcp import MCPTools
from agno.agent import Agent
from agno.models.google import Gemini
from agno.playground import Playground, serve_playground_app

# Load env variables
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# -----------------------------
# Load MCP server config
# -----------------------------
def load_mcp_server_config():
    with open("config.json", "r") as f:
        config = json.load(f)
    return config["mcpServers"]["orchestrator-assistant"]

# -----------------------------
# Create MCPTools instance (1.8.x)
# -----------------------------
async def create_app():
    """Create the FastAPI application with MCP tools"""
    try:
        server_cfg = load_mcp_server_config()
        url = server_cfg["host"]
        
        # In 1.8.x you need either stdio command or HTTP server_params
        mcp_tools = await MCPTools(
            transport=server_cfg.get("transport", "streamable-http"),
            url=url
        ).__aenter__()

        unified_agent = Agent(
            tools=[mcp_tools],
            model=Gemini(id="gemini-2.0-flash", api_key=GEMINI_API_KEY),
            name="CNC + Six Sigma Agent",
            description="Handles CNC, Six Sigma, and Web Scraper queries using MCP tools.",
            instructions=dedent("""
                You are an assistant for CNC, Six Sigma, and Web Scraper queries.
                Always use the MCP tools to answer user questions.
                Provide structured, clear, and complete answers.
            """),
            markdown=True,
            add_history_to_messages=True,
            show_tool_calls=True,
        )

        return Playground(agents=[unified_agent]).get_app()

    except Exception as e:
        error_msg = f"Error creating app: {str(e)}"
        print(f"❌ {error_msg}")
        raise

# Initialize the app
def initialize_app():
    """Initialize the FastAPI application"""
    try:
        print("Initializing FastAPI application with MCP tools")
        # If there's already a running loop (e.g., uvicorn --reload), use it
        loop = asyncio.get_event_loop()
        if loop.is_running():
            print("Using existing event loop with nest_asyncio")
            nest_asyncio.apply()
            app = loop.run_until_complete(create_app())
        else:
            print("Using new event loop")
            app = loop.run_until_complete(create_app())
        print("FastAPI application initialized successfully")
        return app
    except RuntimeError as e:
        print(f"RuntimeError in initialize_app: {e}, using fallback")
        # Fallback in environments without a loop
        return asyncio.run(create_app())
    except Exception as e:
        print(f"Error initializing app: {e}")
        raise

# Create the app instance
app = initialize_app()
if __name__ == "__main__":
    serve_playground_app("playground:app", reload=True)
