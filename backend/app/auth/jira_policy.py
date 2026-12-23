# Which Jira projects each team (group) may see.
# Deny by default: a group that isn't listed sees no projects at all.
TEAM_PROJECTS = {
    "dev-team-a": ["IT"],
    "dev-team-b": ["PAY"],
}

def allowed_projects(groups: list[str]) -> list[str]:
    """Projects these groups may see, combined. A user in two teams sees both."""
    projects = set()
    for group in groups:
        projects.update(TEAM_PROJECTS.get(group, []))
    return sorted(projects)

def can_view(role: str, issue: dict) -> bool:
    """May a user in these groups see this ticket?"""
    return issue.get("project") in allowed_projects(role)
