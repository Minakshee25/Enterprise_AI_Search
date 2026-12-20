from langchain_core.messages import HumanMessage
import re


def normalise_simple(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)  # punctuation becomes a space
    return " ".join(text.split())          # collapse repeated spaces

SIMPLE_MESSAGES = {
    "hi",
    "hello",
    "hey",
    "thanks",
    "thank you",
    "good morning",
    "good afternoon",
    "good evening",
    "bye",
    "hi how are you",
    "hey there",
    "hello there",

    # Danish / Norwegian / Swedish basics
    "hej",
    "hei",
    "takk",
    "tak",
}


def understand_query(state):
    messages = state["messages"]

    user_messages = [
        message
        for message in messages
        if isinstance(
            message,
            HumanMessage,
        )
    ]

    query = (
        user_messages[-1]
        .content
        .strip()
    )

    normalized = normalise_simple(query)

    if normalized in SIMPLE_MESSAGES:
        return {
            "original_query": query,
            "normalized_query": query,
            "language": "en",
            "intent": "simple",
            "route": "simple",
        }

    # IMPORTANT:
    # Explicitly overwrite route from the
    # previous LangGraph turn.
    return {
        "original_query": query,
        "normalized_query": query,
        "language": "en",
        "intent": "unknown",
        "route": "fallback",
    }