import os,sys,sqlite3
S=r'C:/Users/quock/AppData/Local/Temp/claude/22bc2b4d8afdcdbd/8216e1da-9a3b-448f-b889-fe28dbb9ea95/scratchpad'
os.environ['BOT_DB_PATH']=S+'/db/copy.db'; sys.path.insert(0,r'D:/TrueNest/TrueNestAssistant')
import config; assert config.DB_PATH.endswith('copy.db')
from db import same_unit
ids=[r[0] for r in sqlite3.connect(S+'/db/copy.db').execute("select id from tg_listings where status!='deleted'")]
g=same_unit.same_unit_groups(ids)
print(len(ids), 'groups', len(g), 'multi', sum(1 for x in g if len(x)>1))
