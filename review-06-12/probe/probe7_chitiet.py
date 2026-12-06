import os, sys, json, tempfile, urllib.request, logging
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..")); sys.path.insert(0,ROOT); os.chdir(ROOT)
os.environ["BOT_DB_PATH"]=os.path.join(tempfile.mkdtemp(),"p7.db"); os.environ["ADMIN_TELEGRAM_ID"]="7000000001"
for n,v in (("anthropic_key.txt","ANTHROPIC_API_KEY"),("anthropic_workspace.txt","ANTHROPIC_WORKSPACE_ID")):
    p=os.path.join("D:/TrueNest/TrueNestAssistant",n)
    if os.path.exists(p): os.environ[v]=open(p,encoding="utf-8").read().strip()
logging.basicConfig(level=logging.WARNING, format="LOG %(message)s")
import db; db.init_db()
o=urllib.request.urlopen
class R:
    def __init__(s,r,b): s.r,s.b=r,b
    def read(s,*a): return s.b
    def __enter__(s): return s
    def __exit__(s,*a): return False
    def __getattr__(s,n): return getattr(s.r,n)
def g(req,*a,**k):
    assert req.full_url.startswith("https://api.anthropic.com/")
    r=o(req,*a,**k); b=r.read(); d=json.loads(b)
    print("BLOCKS",[(p.get("type"), (p.get("text") or "")[:300]) for p in d["content"]], d.get("stop_reason"))
    return R(r,b)
urllib.request.urlopen=g
from ai import translate
print("OUT", translate._anthropic("Translate from vi to en. Write names in…","en","vi"))
