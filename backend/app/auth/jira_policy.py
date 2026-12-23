ROLE_PROJECTS = {
    "developer": ["IT"],
}

def allowed_projects(role:str) -> list[str]:
    """Projects this role may search"""
    return ROLE_PROJECTS.get(role, [])

def can_view(role: str, issue: dict) -> bool:
    """May this role see this ticket? Uses the 'project' field from Step 3a."""
    return issue.get("project") in allowed_projects(role)

