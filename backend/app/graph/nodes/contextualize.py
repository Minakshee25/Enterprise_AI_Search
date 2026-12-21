from langchain_core.messages import HumanMessage
from app.models.llm import get_llm

llm = get_llm()


def contextualize_query(state):
    messages = state.get("messages", [])
    query = state["normalized_query"]

    # Earlier turns only: the last message is the current question
    earlier = messages[:-1][-6:]

    if not earlier:
        return {"contextual_query": query}

    lines = []
    for m in earlier:
        if not isinstance(m.content, str):
            continue
        role = "User" if isinstance(m, HumanMessage) else "Assistant"
        lines.append(f"{role}: {m.content}")
    history = "\n".join(lines)

    prompt = f"""Rewrite the user's latest question so it can be understood without the conversation.
Replace words like "it", "that" or "they" with what they refer to, and add missing context from the conversation (the product, cover type or place being discussed).
Do not answer the question. Do not add facts. Return only the rewritten question.
If the question is already clear on its own, return it unchanged.

Conversation:
{history}

Latest question: {query}
Rewritten question:"""

    response = llm.invoke([HumanMessage(content=prompt)])
    return {"contextual_query": response.content.strip()}