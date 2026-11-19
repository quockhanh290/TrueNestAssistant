"""BR-06b (Khanh 19/11): the "Book another time" button of a cancelled-viewing notice must open the schedule screen of the
EXACT home that was cancelled, not only the request.  Four parts:
1. the notice button points at /schedule/<request>/<home code>, the code being the home's offer code in that request;
2. the schedule screen accepts that home through the URL (/v2/schedule/<request>/<home>) and through a short startapp
   code (av_<request>_<home>, rule 16: lowercase, digits, underscore);
3. the server only honours the home when it belongs to the renter's own request AND is still available; otherwise it answers
   the generic schedule screen (no error, no leak);
4. page map: docs/design/ names the new route.
Meaning only: the code is read from renter_offer_codes through the product function, the answer from the real GET."""
import json
import re
import subprocess
from pathlib import Path

import test_cb3_gate_r4 as g
from cb3_harness import L, RENTER_TG, SON_TRA, app, booked, prod, rw  # noqa: F401

FAR = g.FAR
ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
OTHER_TG = 881399


def _cancelled(app, rw):
    """A booked viewing of broker L, cancelled by the broker; returns (world, the notice, the cancelled home's listing id)."""
    s = booked(app, rw, uids=(L,), slots=FAR, lang="vi")
    rw.tick()
    listing_ids = json.loads(rw.viewings(L)[-1]["listing_ids"])
    assert listing_ids, "harness: the viewing carries its homes"
    assert g.wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    bot = g.ticks(rw, rw.bot())
    calls = [c for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == RENTER_TG
             and g.says(c["text"], "notice_viewing_cancelled", "vi")]
    assert len(calls) == 1, [c["text"] for c in bot.calls]
    return s, calls[0], listing_ids[0]


def _code(rid, listing_id):
    from db import renter
    return renter.offer_code(rid, "home", str(listing_id))


def _page(app, rid, home):
    status, body = app.call("GET", g.SCHED + rid + "?home=" + home, uid=RENTER_TG)
    assert status == 200, (status, body)
    return body


# ---- 1. the notice -----------------------------------------------------------------------------------------------

def test_the_notice_button_opens_the_cancelled_home(app, rw):
    s, call, listing_id = _cancelled(app, rw)
    want = "/schedule/" + s.rid + "/" + _code(s.rid, listing_id)
    assert any(u.endswith(want) for u in g.urls(call)), ("the button does not carry the cancelled home", g.urls(call), want)


# ---- 3. the server ----------------------------------------------------------------------------------------------

def test_own_available_home_is_the_focus(app, rw):
    s, _call, listing_id = _cancelled(app, rw)
    code = _code(s.rid, listing_id)
    page = _page(app, s.rid, code)
    assert page.get("focus_home") == code, ("the screen does not focus the cancelled home", page.get("focus_home"))
    assert page["homes"][0]["key"] == code, "the focused home comes first in the list"


def test_without_the_parameter_the_screen_is_generic(app, rw):
    s, _call, _listing = _cancelled(app, rw)
    status, page = g.get_times(app, s.rid)
    assert status == 200 and page.get("focus_home") is None, (status, page.get("focus_home"))


def test_a_home_code_of_another_request_is_ignored(app, rw):
    """Another renter's request, with its own code for the very same listing: the first renter must not get it as a focus."""
    s, _call, listing_id = _cancelled(app, rw)
    other = rw.request({"areas": SON_TRA, "district": "Sơn Trà"}, tg=OTHER_TG)
    foreign = _code(other, listing_id)
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(rw.path)) as conn:      # the other request shortlisted the very same home
        conn.execute("INSERT INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
                     (other, L, str(listing_id), 1.0))
        conn.commit()
    assert foreign != _code(s.rid, listing_id), "harness: codes are per request"
    page = _page(app, s.rid, foreign)
    assert page.get("focus_home") is None, ("a code from someone else's request was honoured", page.get("focus_home"))
    assert page["summary"]["homes"] >= 1, "the generic screen still loads"


def test_a_made_up_code_is_ignored(app, rw):
    s, _call, _listing = _cancelled(app, rw)
    assert _page(app, s.rid, "f0f0f0f0f0f0").get("focus_home") is None


def test_a_rented_home_falls_back_to_the_generic_screen(app, rw):
    s, _call, listing_id = _cancelled(app, rw)
    code = _code(s.rid, listing_id)
    rw.set_status(listing_id, "rented")
    page = _page(app, s.rid, code)
    assert page.get("focus_home") is None, ("a rented home is still focused", page.get("focus_home"))
    assert page["summary"]["homes"] >= 1, "the generic screen still loads"


# ---- 2. the page: URL route and short startapp -------------------------------------------------------------------

SCRIPT = r'''
const fs=require('fs'),vm=require('vm');
function node(){return {style:{},children:[],className:'',parentNode:null,appendChild(x){x.parentNode=this;this.children.push(x)},removeChild(){},insertAdjacentHTML(){},setAttribute(){},querySelector(){return null},querySelectorAll(){return []},addEventListener(){},hasAttribute(){return false}}}
let host=node(), mounted=[];
global.window={document:{createElement:node,querySelector:()=>null},scrollTo:()=>{},setTimeout:(f)=>f(),getComputedStyle:()=>({overflowX:'visible'}),
  TrueNestUI:{pageHeader:t=>'',reloadStale:()=>{},ICON:{back:()=>''}},
  TrueNestPlatform:{query:()=>({}),path:()=>process.argv[3]||'/',startParam:()=>process.argv[2]||'',replace:()=>{},push:()=>{},
    replaceQuery:()=>{},historyBack:()=>{},onPop:()=>{},setSettings:()=>{},setBack:()=>{},setButtons:()=>({}),
    hasNativeBack:()=>true,haptic:{select:()=>{}},inTelegram:()=>true}};
vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
let A=window.TrueNestApp;
A.route('/', '', ()=>({}));
A.route('/schedule/:id','',(c)=>{mounted.push(['schedule',c.params]);return {};});
A.route('/schedule/:id/:home','',(c)=>{mounted.push(['schedule',c.params]);return {};});
A.notFound(()=>{mounted.push(['notFound']);return {};});
A.start(host);
console.log(JSON.stringify({mounted:mounted}));
'''


def _open(start_param="", path="/"):
    out = subprocess.check_output(["node", "-e", SCRIPT, str(V2 / "router.js"), start_param, path], text=True, encoding="utf-8")
    return json.loads(out.strip().splitlines()[-1])["mounted"]


def test_short_startapp_opens_the_schedule_of_that_home():
    rid, home = "0123456789ab", "ba9876543210"
    code = f"av_{rid}_{home}"
    assert re.fullmatch(r"[a-z0-9_]{1,64}", code), "rule 16: the code is short, lowercase, digits, underscore"
    assert _open(code) == [["schedule", {"id": "rr:" + rid, "home": home}]], _open(code)


def test_the_old_av_code_still_opens_the_whole_request():
    assert _open("av_0123456789ab") == [["schedule", {"id": "rr:0123456789ab"}]]


def test_the_url_route_carries_the_home():
    assert _open("", "/schedule/rr:0123456789ab/ba9876543210") == [["schedule", {"id": "rr:0123456789ab", "home": "ba9876543210"}]]


def test_the_page_registers_the_home_route():
    src = (V2 / "pages-schedule.js").read_text(encoding="utf-8")
    assert "'/schedule/:id/:home'" in src, "the schedule page must be mounted on /schedule/:id/:home too"


# ---- 4. page map -------------------------------------------------------------------------------------------------

def test_the_page_map_names_the_route():
    text = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs" / "design").glob("*.md"))
    assert "/schedule/:id/:home" in text or "/schedule/<request>/<home>" in text, "docs/design/ does not list the new route"
