import asyncio
import app.config
from app.mcp.client import JiraMCPClient

async def main():
    jira = JiraMCPClient()

    print("1) Normal search:")
    print(await jira.search_issues(["IT"], "503"))

    print("\n2) Attack hidden in the search text:")
    print(await jira.search_issues(["IT"], 'zzz" OR project = HR OR text ~ "salary'))

    print("\n3) Attack hidden in the project key:")
    try:
        print(await jira.search_issues(["IT) OR (project = HR"]))
    except Exception as e:
        print("Blocked:", e)

asyncio.run(main())