"""Tĩnh quy tắc U1e: các API mới phải được màn mini app sử dụng đúng lớp."""
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_posts_chips_wrap_and_failed_load_is_not_empty():
    css = read("webapp/static/v2/app2.css")
    tools = read("webapp/static/v2/pages-tools.js")
    assert ".tn-pp__langs" in css and "flex-wrap: wrap" in css
    assert "UI.failKind(e)" in tools
    assert "errorHtml: function (e)" in tools


def test_notification_screen_uses_server_label_only():
    page = read("webapp/static/v2/pages-more.js")
    assert "var PREF_LABELS" not in page
    assert "UI.stripLeadingEmoji(p.label || p.key)" in page


def test_notification_label_helper_strips_server_emoji_and_keeps_text():
    """Nhãn API có emoji trình bày; phần chữ của bot không được tự đổi."""
    ui = read("webapp/static/v2/ui2.js")
    assert "function stripLeadingEmoji(s)" in ui
    assert "stripLeadingEmoji: stripLeadingEmoji" in ui
    # Ba nhãn thực tế do bảng server trả về, trong đó biến thể emoji có VS16.
    labels = {
        "🎯 Lead phù hợp": "Lead phù hợp",
        "📅 Nhắc lịch xem": "Nhắc lịch xem",
        "📰 Bản tin sáng, trưa, tối": "Bản tin sáng, trưa, tối",
        "☕️ Nhắc việc tồn (khách, tin cũ)": "Nhắc việc tồn (khách, tin cũ)",
    }
    script = """
const vm = require('vm');
global.window = {};
require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[2]).map(function (s) {
  return global.window.TrueNestUI.stripLeadingEmoji(s);
})));
"""
    result = subprocess.run(
        ["node", "-e", script, str(ROOT / "webapp/static/v2/ui2.js"), json.dumps(list(labels))],
        check=True, capture_output=True, text=True, encoding="utf-8",
    )
    assert json.loads(result.stdout) == list(labels.values())
    assert r"\p{Emoji_Presentation}" in ui and r"\uFE0F" in ui


def test_notification_switches_have_unique_icons_and_neighbour_accents():
    page = read("webapp/static/v2/pages-more.js")
    prefs = [
        "notify_match", "notify_quality", "notify_trial", "notify_booking",
        "notify_viewing", "notify_digest", "notify_followup",
    ]
    rows = []
    for key in prefs:
        line = next(line for line in page.splitlines() if line.strip().startswith(key + ": ["))
        icon, _description, accent = line.split("['", 1)[1].split("']", 1)[0].split("', '")
        rows.append((icon, accent))
    assert len({icon for icon, _accent in rows}) == len(rows)
    assert all(left[1] != right[1] for left, right in zip(rows, rows[1:]))


def test_hold_uses_api_layer_and_idempotency_key():
    api = read("webapp/static/v2/api2.js")
    page = read("webapp/static/v2/pages-lists.js")
    assert "holdXbroker" in api and "Idempotency-Key" in api
    assert "API.holdXbroker" in page and "Giữ chỗ" in page


def test_upgrade_prompt_reads_required_tier():
    ui = read("webapp/static/v2/ui2.js")
    assert "d.required_tier" in ui
    assert "Cần gói" in ui


def test_propose_renders_upfront_refusal_instead_of_form():
    page = read("webapp/static/v2/pages-more.js")
    assert "GET /api/propose có thể từ chối ngay" in page
    assert "errorHtml: function (e)" in page


def test_pilot_web_confirmation_controls_api_call_in_real_page_handler():
    # ADMINCFG 07/11: pilot mode is a row on the admin money page; saving asks first (PF.confirm), cancel makes no call.
    script = r"""
const fs = require('fs'), vm = require('vm');
let route, click, bodyClick, answer, calls = 0, asked = 0;
const el = { innerHTML: '', querySelector: () => ({ addEventListener: (_n, fn) => { click = fn; } }) };
const item = {key:'PILOT_MODE', type:'bool', value:true, default:false, source:'db', label_vi:'Chế độ dùng thử', help_vi:'', unit_vi:'', money:true, scale:1};
const data = {groups:[{id:'money', label_vi:'Tiền & gói', items:[item]}], audit:[]};
const UI = { ICON: new Proxy({}, {get: () => () => ''}), esc: s => s, tnPage: () => '', sec: () => '', rows: () => '', row: () => '',
  load: (_el, _get, done) => { done(data); return {reload(){}, reloadQuietly(){ return Promise.resolve(); }}; },
  skWrap: () => '', skRows: () => '', blockError: '', address: () => '', fmtDate: () => '', fmtDateTime: () => '',
  sheet: (_title, build) => { const body = {innerHTML:'', querySelector: () => ({}), querySelectorAll: () => [], addEventListener: (_n, fn) => {bodyClick=fn;}}; build(body, {close(){}}); },
  toast: () => {}, errorText: () => '' };
const API = { profile: () => Promise.resolve({is_admin:true, tier:'free'}), adminSettings: () => Promise.resolve(data),
  putAdminSetting: () => { calls++; return Promise.resolve({changed:true}); } };
const PF = {haptic:{tap(){},success(){},error(){},select(){}}, confirm: (_text, cb) => { asked++; answer = cb; }};
global.window = {TrueNestUI:UI, TrueNestAPI:API, TrueNestApp:{route: (_p,_t,fn) => {if (_p === '/admin/:group') route=fn;}}, TrueNestPlatform:PF, navigator:{}};
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
route({el, params:{group:'money'}, setTitle(){}});
click({target:{closest: sel => sel === '[data-akey]' ? {getAttribute: () => 'PILOT_MODE'} : null}});
const choice = {getAttribute: () => 'false'};
bodyClick({target:{closest: sel => sel === '[data-bool]' ? choice : null}});
bodyClick({target:{closest: sel => sel === '[data-save]' ? {} : null}});
if (asked !== 1) throw new Error('no confirmation asked');
answer(false); if (calls !== 0) throw new Error('cancel called API');
bodyClick({target:{closest: sel => sel === '[data-save]' ? {} : null}});
answer(true); setImmediate(() => { if (calls !== 1) throw new Error('confirm did not call API'); });
setTimeout(() => console.log('ok'), 5);
"""
    result = subprocess.run(["node", "-e", script, str(ROOT / "webapp/static/v2/pages-admin.js")],
                            check=True, capture_output=True, text=True, encoding="utf-8")
    assert result.stdout.strip() == "ok"
