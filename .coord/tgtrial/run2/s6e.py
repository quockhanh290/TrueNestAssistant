import sys, json, time
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
from c6 import lst, pds
async def main():
    print(db("select id,duplicate_of,status from tg_listings where id in ('tg:fa5819c7ef71','tg:a14ef922496c')"))
    print("in-hour", db("select count(*) from tg_listings where broker_id=9119079238 and created_at>?", (time.time()-3600,)))
    async with T("6") as t:
        await t.say("Cần thuê căn hộ 2 phòng ngủ khu Mỹ Khê, ngân sách 10tr, dọn vào đầu tháng 12", quiet=10, maxw=40)
asyncio.run(main())
