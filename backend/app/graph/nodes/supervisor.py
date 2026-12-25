from typing import Literal
from pydantic import BaseModel, ConfigDict
from langchain_core.messages import HumanMessage
from app.models.llm import get_llm
import re

class RouteDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route: Literal["knowledge", "web", "jira", "fallback"]

router_llm = get_llm().with_structured_output(
    RouteDecision,
    method="json_schema",
    strict=True,
    include_raw=True,
)

# FR-06: internal questions must never go to external web search
INTERNAL_MARKERS = ("northstar", "our policy", "my policy")

WEB_CUES = (
    "latest", "current", "today", "news",
    "this week", "recent", "public"
)

def supervisor(state):
    query = state.get("contextual_query") or state["normalized_query"]

    prompt = f"""You route questions for an internal assistant at Northstar, a motor insurance company.

Pick exactly one route:
- knowledge: anything about Northstar itself: our policies, cover, excess, claims, procedures, products, prices or contact details. Use this even if you are not sure the answer is documented.
- web: only when the user explicitly asks for latest, current or public external information (news, government regulations, economic figures). When unsure between knowledge and web, choose knowledge.
- jira: questions about tickets, issues, bugs or incidents in Jira, or a ticket number like IT-4.
- fallback: anything else, including creative writing (poems, stories, jokes), chit-chat, or tasks unrelated to insurance work.

If the question mentions Northstar, "our" or "my" policy, always choose knowledge, even for prices, premiums, discounts or percentages.

Examples:
Query: Am I covered if my car is damaged in a flood?
Route: knowledge
Query: Which email address should brokers use for renewals?
Route: knowledge
Query: How much extra does Northstar charge for courtesy car cover?
Route: knowledge
Query: What did the Bank of England announce this week?
Route: web
Query: Is anyone working on the slow search bug?
Route: jira
Query: Write a limerick about my cat.
Route: fallback
Query: Recommend a good film for tonight.
Route: fallback

Answer with one word: knowledge, web, jira or fallback.

Query: {query}
Route:"""

    # Invoke the LLM with strict structured output
    try:
        response = router_llm.invoke(
            [HumanMessage(content=prompt)]
        )

        parsed = response["parsed"]
        raw_route = response["raw"].content

        if response["parsing_error"] is not None or parsed is None:
            route = "fallback"
        else:
            route = parsed.route

    except Exception as exc:
        print(f"[supervisor] LLM error: {exc}")
        route = "fallback"
        raw_route = None

    # Deterministic Jira override
    if re.search(r"\b[A-Za-z][A-Za-z0-9_]{1,9}-\d+\b", query):
        route = "jira"

    # FR-06: prevent internal questions from reaching web search
    if route == "web" and any(
        m in query.lower() for m in INTERNAL_MARKERS
    ):
        route = "knowledge"

    # Web search is opt-in
    if route == "web" and not any(
        c in query.lower() for c in WEB_CUES
    ):
        route = "knowledge"

    print(
        f"[supervisor] "
        f"query={query!r}, "
        f"raw={raw_route!r}, "
        f"route={route!r}"
    )

    return {"route": route}