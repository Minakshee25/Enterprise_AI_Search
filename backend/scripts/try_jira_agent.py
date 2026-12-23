import asyncio

import app.config  # loads backend/.env
from app.graph.agents.jira_agent import jira_agent

TESTS = [
    (["dev-team-a"], "Any tickets about 503?"),
    (["dev-team-a"], "What's the status of IT-4?"),
    (["dev-team-a"], "Show me PAY-1"),
    (["claims"], "Any tickets about 503?"),
]

async def main():
    for groups, question in TESTS:
        state = {"normalized_query": question, "user_groups": groups}
        result = await jira_agent(state)
        print(f"\n{groups} asks: {question}")
        print(result["final_answer"])

asyncio.run(main())
