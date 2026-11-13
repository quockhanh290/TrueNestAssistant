import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
async def main():
    async with T("4") as t:
        await t.click(137, "Đúng rồi", quiet=10)
        await t.recent(5)
asyncio.run(main())
