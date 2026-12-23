import asyncio
import app.config
from app.tools.jira import JiraAccessDenied, get_ticket, search_tickets

ALICE = ["dev-team-a"]
BEN = ["dev-team-b"]
CARLA = ["dev-team-a", "dev-team-b"]
BOB = ["claims"]


async def main():
    print("1) Alice (team A) searches '503':")
    print(await search_tickets(ALICE, "503"))

    print("\n2) Ben (team B) searches '503':")
    print(await search_tickets(BEN, "503"))

    print("\n3) Carla (both teams) searches '503':")
    print(await search_tickets(CARLA, "503"))

    print("\n4) Alice asks for PAY-1 by number:")
    print(await get_ticket(ALICE, "PAY-1"))

    print("\n5) Bob (claims) searches '503':")
    try:
        print(await search_tickets(BOB, "503"))
    except JiraAccessDenied as e:
        print("Denied:", e)
asyncio.run(main())