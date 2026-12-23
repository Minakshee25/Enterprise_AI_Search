import os
import re

import httpx
from fastmcp import FastMCP


mcp = FastMCP("jira-readonly")


JIRA_BASE_URL = os.environ["JIRA_BASE_URL"]
JIRA_EMAIL = os.environ["JIRA_EMAIL"]
JIRA_API_TOKEN = os.environ["JIRA_API_TOKEN"]

PROJECT_KEY = re.compile(r"[A-Z][A-Z0-9_]{1,9}")
ISSUE_KEY = re.compile(r"[A-Z][A-Z0-9_]{1,9}-\d+")
MAX_RESULTS_CAP = 20

def jira_auth():
    return (JIRA_EMAIL, JIRA_API_TOKEN)

def _to_dict(issue: dict) -> dict:
    f = issue.get("fields", {})

    def name(field, attr="name"):
        value = f.get(field)
        return value.get(attr) if value else None

    return {
        "key": issue.get("key"),
        "project": name("project", "key"),
        "summary": f.get("summary"),
        "status": name("status"),
        "issue_type": name("issuetype"),
        "priority": name("priority"),
        "assignee": name("assignee", "displayName"),
        "updated": f.get("updated"),
        "description": f.get("description"),
    }


@mcp.tool()
async def get_jira_issue(issue_key: str) -> dict:
    """Fetch one Jira issue by key, e.g. IT-4."""

    issue_key = issue_key.strip().upper()

    if not ISSUE_KEY.fullmatch(issue_key):
        raise ValueError(f"Invalid issue key: {issue_key!r}")


    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{JIRA_BASE_URL}/rest/api/3/issue/{issue_key}",
            auth=jira_auth(),
            headers={
                "Accept":"application/json"
            },
            params={
                "fields":
                    "project,summary,status,"
                    "issuetype,priority,"
                    "assignee,reporter,"
                    "updated,description"
            },
        )

        response.raise_for_status()

        issue = response.json()

    return _to_dict(issue)
    
@mcp.tool()
async def search_jira_issues(
    projects: list[str],
    text: str = "",
    max_results: int = 10,
) -> dict:

    if not projects:
        raise ValueError("At least one project is required")

    for p in projects:
        if not PROJECT_KEY.fullmatch(p):
            raise ValueError(f"Invalid project key: {p!r}")

    # check 2: search text keeps only letters, digits and spaces
    text = " ".join(re.sub(r"[^\w\s]", " ", text).split())

    # this code is to build JQL query
    jql = f"project in ({','.join(projects)})"
    if text:
        jql += f' AND text ~ "{text}"'
    jql += " ORDER BY updated DESC"

    url = (
        f"{JIRA_BASE_URL}"
        "/rest/api/3/search/jql"
    )

    async with httpx.AsyncClient() as client:
        response = await client.get(
            url,
            auth=jira_auth(),
            headers={
                "Accept":
                    "application/json"
            },
            params={
                "jql":
                    jql,

                "maxResults":
                    min(max_results, MAX_RESULTS_CAP),

                "fields":
                    "summary,status,"
                    "priority,updated",
            },
        )

        response.raise_for_status()

        data = response.json()

    issues = []

    for issue in data.get(
        "issues",
        [],
    ):
        fields = issue.get(
            "fields",
            {},
        )

        issues.append(
            {
                "key":
                    issue.get("key"),

                "summary":
                    fields.get(
                        "summary"
                    ),

                "status":
                    (
                        fields
                        .get("status", {})
                        .get("name")
                    ),

                "priority":
                    (
                        fields
                        .get(
                            "priority",
                            {},
                        )
                        .get("name")
                        if fields.get(
                            "priority"
                        )
                        else None
                    ),

                "updated":
                    fields.get(
                        "updated"
                    ),
            }
        )

    return {
        "jql": jql,
        "issues": issues
    }
if __name__ == "__main__":
    mcp.run()