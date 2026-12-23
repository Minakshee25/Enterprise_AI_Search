from pathlib import Path
import os
from fastmcp.client.transports import PythonStdioTransport
from fastmcp import Client


JIRA_SERVER_PATH = (
    Path(__file__)
    .resolve()
    .parents[2]
    / "mcp_servers"
    / "jira_server.py"
)

JIRA_ENV_VARS = ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN")

def _jira_client() -> Client:
    env = {k: os.environ[k] for k in JIRA_ENV_VARS if k in os.environ}
    transport = PythonStdioTransport(str(JIRA_SERVER_PATH), env=env)
    return Client(transport)

class JiraMCPClient:
    async def get_issue(
        self,
        issue_key: str,
    ) -> dict:

        async with _jira_client() as client:

            result = await client.call_tool(
                "get_jira_issue",
                {
                    "issue_key":
                        issue_key
                },
            )

            return result.data


    async def search_issues(
        self,
        jql: str,
        max_results: int = 10,
    ) -> dict:

        async with _jira_client() as client:

            result = await client.call_tool(
                "search_jira_issues",
                {
                    "jql": jql,
                    "max_results":
                        max_results,
                },
            )

            return result.data