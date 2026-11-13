import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
async def main():
    async with T("7") as t:
        await t.click(158, "Đúng rồi", quiet=12, maxw=40)
        await t.recent(5)
asyncio.run(main())
