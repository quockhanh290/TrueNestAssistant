import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
def one():
    for r in db("select id,json_extract(parsed,'$.price_vnd'),json_extract(parsed,'$.deposit_months'),json_extract(parsed,'$.available_from') from tg_listings where id='tg:9634f6b6458d'"): print("  DB", r)
async def main():
    async with T("8") as t:
        one()
        await t.say("12tr cọc 1 tháng", reply_to=61, quiet=10)
        one()
        await t.say("12tr cọc 1 tháng", quiet=10)
asyncio.run(main())
