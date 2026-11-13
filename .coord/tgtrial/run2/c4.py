import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
async def main():
    async with T("2") as t:
        await t.click(101, "Đúng rồi", quiet=8)
asyncio.run(main())
