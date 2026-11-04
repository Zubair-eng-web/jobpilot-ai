import asyncio

from app.agent import CareerAgent


async def main():
    async with CareerAgent() as agent:
        print("Tools mile:", len(agent.tool_names))
        print(await agent.chat("Meri applications ka summary batao."))
        print("---")
        print(await agent.chat("Top 3 jobs dikhao jinka score sabse zyada hai."))


asyncio.run(main())
