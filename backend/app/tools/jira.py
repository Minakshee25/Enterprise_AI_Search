from fastmcp.exceptions import ToolError

from app.auth.jira_policy import allowed_projects, can_view
from app.mcp.client import JiraMCPClient

class JiraAccessDenied(Exception):
    pass

async def search_tickets(role: str, text: str) -> dict:
    projects = allowed_projects(role)

    if not projects:
        raise JiraAccessDenied("Tickets aren't available for your role")

    # The rules choose the projects, never the user
    return await JiraMCPClient().search_issues(projects, text)

async def get_ticket(role: str, issue_key: str) -> dict | None:
    if not allowed_projects(role):
        raise JiraAccessDenied("Tickets aren't available for your role.")

    try:
        issue = await JiraMCPClient().get_issue(issue_key)
    except ToolError:
        return None     # ticket doesn't exist, or the key is invalid

    # Fetching by number can reach ANY project, so check after fetching.
    # A blocked ticket returns the same as a missing one: None.
    if not can_view(role, issue):
        return None

    return issue