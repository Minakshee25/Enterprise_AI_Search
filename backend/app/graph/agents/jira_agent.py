import re

from langchain_core.messages import HumanMessage

from app.models.llm import get_llm
from app.tools.jira import JiraAccessDenied, get_ticket, search_tickets

llm = get_llm()

# A ticket number like IT-4 or pay-1, anywhere in the question
TICKET_NUMBER = re.compile(r"\b[A-Za-z][A-Za-z0-9_]{1,9}-\d+\b")


async def jira_agent(state):
    query = state.get("contextual_query") or state["normalized_query"]
    groups = state.get("user_groups", [])

    try:
        match = TICKET_NUMBER.search(query)
        if match:
            answer = await _answer_one_ticket(groups, match.group().upper())
        else:
            answer = await _answer_search(groups, query)
    except JiraAccessDenied as e:
        answer = str(e)

    return {"final_answer": answer}


async def _answer_one_ticket(groups, issue_key):
    issue = await get_ticket(groups, issue_key)
    if issue is None:
        # Same reply whether the ticket doesn't exist or is blocked
        return f"I couldn't find ticket {issue_key}."
    return _format(issue)


async def _answer_search(groups, query):
    words = await _extract_search_words(query)
    result = await search_tickets(groups, words)
    issues = result["issues"]
    if not issues:
        return f'I found no tickets matching "{words}".'
    lines = [_format(i) for i in issues]
    return f"I found {len(issues)} ticket(s):\n" + "\n".join(lines)


async def _extract_search_words(query):
    prompt = f"""Extract the key search words from this question about Jira tickets.
Return only the words, no explanation. Leave out words like "ticket", "issue", "any", "show", "me".

Question: Any tickets about the login page being slow?
Words: login page slow

Question: {query}
Words:"""
    response = await llm.ainvoke([HumanMessage(content=prompt)])
    return response.content.strip()


def _format(issue):
    return f"- {issue['key']}: {issue['summary']} ({issue['status']})"