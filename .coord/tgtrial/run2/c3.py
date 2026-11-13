import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
async def main():
    async with T("1") as t:
        await t.click(88, "Đúng rồi", quiet=8)
        await t.recent(4)
    for r in db("select id,status,photo_file_ids is not null,substr(parsed,1,500),missing_fields,confirmed_at from tg_listings where id='tg:8ccff370f497'"): print(r)
asyncio.run(main())
