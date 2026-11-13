import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
def show():
    for r in db("select id,status,parsed from tg_listings where broker_id=9119079238 order by created_at desc limit 1"): print("DB", r[0], r[1], r[2][:450])
async def main():
    async with T("7") as t:
        await t.say("khách đang thuê tới 15/12", reply_to=106, quiet=10)
        show()
        await t.say("hết hợp đồng tháng 12", reply_to=106, quiet=10)
        show()
asyncio.run(main())
