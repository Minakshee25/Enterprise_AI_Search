import asyncio
import app.config
from app.tools.jira import JiraAccessDenied, get_ticket, search_tickets

async def main():
    print("1) Alice (developer) searches '503':")
    print(await search_tickets("developer", "503"))

    print("\n2) Alice asks for IT-4:")
    print(await get_ticket("developer", "IT-4"))

    print("\n3) Alice asks for HR-1:")
    print(await get_ticket("developer", "HR-1"))

    print("\n4) Bob (claims) searches '503':")
    try:
        print(await search_tickets("claims", "503"))
    except JiraAccessDenied as e:
        print("Denied:", e)

asyncio.run(main())