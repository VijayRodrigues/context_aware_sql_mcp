"""OpenAI Agents SDK provider connected to the local MCP server over stdio."""
import asyncio
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agents import Agent, Runner
from agents.mcp import MCPServerStdio


class AgentsMCPSQLProvider:
    """Generate SQL through an Agents SDK agent using local MCP context tools."""

    def __init__(self, model: str, project_dir: str | Path = "."):
        self.model = model
        self.project_dir = str(Path(project_dir).resolve())

    def generate_sql(self, question: str, context: str) -> str:
        # Streamlit reruns can own an event loop. Run the MCP async session in
        # an isolated worker thread so its loop is created and closed cleanly.
        with ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(self._generate_sql(question, context))).result()

    async def _generate_sql(self, question: str, context: str) -> str:
        server = MCPServerStdio(
            {"command": sys.executable, "args": ["run_mcp_server.py"], "cwd": self.project_dir},
            cache_tools_list=True,
            client_session_timeout_seconds=60,
        )
        async with server:
            agent = Agent(
                name="SQL generation agent",
                model=self.model,
                mcp_servers=[server],
                instructions=(
                    "You generate safe SQL Server SELECT queries. First use the MCP tool "
                    "get_relevant_database_context for the user's question. Return only one SQL query, "
                    "with no markdown or explanation. Use only tables and columns from the MCP context."
                ),
            )
            result = await Runner.run(agent, f"Question: {question}\nLocal context hint: {context}")
            return str(result.final_output).strip().removeprefix("```sql").removesuffix("```").strip()
