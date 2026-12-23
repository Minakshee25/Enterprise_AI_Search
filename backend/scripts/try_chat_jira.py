import asyncio
import uuid

import app.config  # loads backend/.env
from langchain_core.messages import HumanMessage

from app.graph.chat_graph import chatbot
from app.cache.redis import close_redis, connect_redis

TESTS = [
    (["dev-team-a"], "Any tickets about 503?"),
    (["dev-team-a"], "What's the status of IT-4?"),
    (["dev-team-a"], "Show me PAY-1"),
    (["claims"], "Any tickets about 503?"),
    (["dev-team-a"], "What is the standard excess in our motor policy?"),
]


async def main():
    await connect_redis()   # FastAPI does this at startup; scripts must do it themselves
    try:
        for groups, question in TESTS:
            config = {"configurable": {"thread_id": str(uuid.uuid4())}}
            result = await chatbot.ainvoke(
                {"messages": [HumanMessage(content=question)], "user_groups": groups},
                config=config,
            )
            print(f"\n{groups} asks: {question}")
            print(f"route: {result.get('route')}")
            print(result.get("final_answer"))
    finally:
        await close_redis()


asyncio.run(main())