import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
async def main():
    async with T("clean") as t:
        await t.cleanup()
        await t.recent(6)
    for r in db("select id,source,substr(raw_text,1,30) from paste_drafts where broker_id=9119079238"): print(r)
asyncio.run(main())
