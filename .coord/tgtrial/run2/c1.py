import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
async def main():
    async with T("clean") as t:
        await t.recent(8)
        await t.click(71, "Sửa")
        await t.click(61, "Sửa")
        await t.recent(6)
asyncio.run(main())
