from langchain_core.messages import AIMessage
from app.graph.nodes.query_understanding import normalise_simple

def simple_response(state):
    query = normalise_simple(state["original_query"])

    responses = {
        "hi": "Hi! How can I help?",
        "hello": "Hello! How can I help?",
        "hey": "Hey! How can I help?",
        "thanks": "You're welcome.",
        "thank you": "You're welcome.",
        "bye": "Goodbye!",

        "hej": "Hej! Hvordan kan jeg hjælpe?",
        "hei": "Hei! Hvordan kan jeg hjelpe?",
        "tak": "Velbekomme.",
        "takk": "Bare hyggelig.",
    }
    answer = responses.get(
        query,
        "How can I help?"
    )

    return {
        "messages": [
            AIMessage(
                content=answer
            )
        ],
        "final_answer": answer,
    }