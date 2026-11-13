import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
async def main():
    async with T("r") as t:
        await t.recent(int(sys.argv[1]) if len(sys.argv)>1 else 8)
asyncio.run(main())
