"""FBLINK2 12/12 (Khanh giao): tin chi co link Facebook den qua cau Zalo/WhatsApp cung nhan cau FBLINK da duyet.

Do 12/12 truoc khi sua: link <= 40 ky tu bi chinh cau (whatsapp_bridge/batch.py, zalo_bridge/batch.js) tra cau
lac de; link dai hon di vao bot nhu tin chuyen tiep va bi tu choi «chua du dau hieu bat dong san».
Sau khi sua: cau mo lo cho moi tin co link Facebook, bot (intake/feat_intake.py handle_forward_text) tra
TEXT_VI/TEXT_EN cua intake/fb_link.py, khong mo link, khong goi AI; cau tra loi quay ve kenh rieng cua moi gioi.
"""
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="fblink2_"), "scratch.db"))
os.environ["LISTING_AI"] = "0"
ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT / "tests"), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402

VI = "Em chưa mở được link Facebook. {Pn} mở bài, bấm sao chép chữ rồi dán vào đây giúp em, kèm ảnh nếu có nhé."
EN = ("I can't open Facebook links. Please open the post, copy its text and paste it here, "
      "with photos if you have them.")
SHORT_LINK = "https://www.facebook.com/share/p/abc123/"            # 40 chars: the bridges' SHORT_MAX
LONG_LINK = "https://www.facebook.com/groups/123456789012345/permalink/987654321098765/"
POST = ("Cho thuê căn hộ 2PN Sơn Trà giá 12tr, đầy đủ nội thất, liên hệ 0905123456 "
        "https://www.facebook.com/share/p/abc123/")


def _ai_entry_points():
    """Every model call of the ai package (functions whose name starts with _call / call_)."""
    out = []
    for name in ("listing_ai", "desc_ai", "demand_ai", "free_text_ai", "line_ai", "offtopic_ai", "reply_ai",
                 "translate"):
        mod = importlib.import_module(f"ai.{name}")
        for attr in dir(mod):
            if (attr.startswith("_call") or attr.startswith("call_")) and callable(getattr(mod, attr)):
                out.append((mod, attr))
    return out


class FbLinkBridgeFlow(tf.LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        from core import broker_lang
        broker_lang.forget()
        self.ai_calls = []
        self._ai_patches = []
        for mod, attr in _ai_entry_points():
            def rec(*a, _n=f"{mod.__name__}.{attr}", **k):
                self.ai_calls.append(_n)
                raise AssertionError(f"AI called: {_n}")
            p = patch.object(mod, attr, rec)
            p.start()
            self._ai_patches.append(p)
        assert self._ai_patches, "no AI entry point found to watch"

    async def asyncTearDown(self):
        for p in self._ai_patches:
            p.stop()
        from core import broker_lang
        broker_lang.forget()
        await super().asyncTearDown()

    def _vi(self, uid):
        from core.utils import get_pronoun
        pn = get_pronoun(uid)
        return VI.format(Pn=pn[:1].upper() + pn[1:])

    async def _bridge(self, uid, text, channel):
        with patch("urllib.request.urlopen", side_effect=AssertionError("fetched")), \
                patch("socket.create_connection", side_effect=AssertionError("network")):
            await self.text(uid, text, forward_sender_name=channel)

    async def test_link_only_over_zalo_and_whatsapp_gets_the_fblink_sentence(self):
        uid = self.broker()
        for channel in ("Zalo", "WhatsApp"):
            for link in (SHORT_LINK, LONG_LINK, "fb.me/xyz", "Xem bài này nè " + SHORT_LINK):
                self.outbox.clear()
                await self._bridge(uid, link, channel)
                assert self.texts() == [self._vi(uid)], (channel, link, self.texts())
        assert self.ai_calls == []

    async def test_english_broker_gets_text_en(self):
        uid = self.broker()
        from db.core import set_broker_ui_lang
        set_broker_ui_lang(uid, "en")
        await self._bridge(uid, LONG_LINK, "WhatsApp")
        assert self.texts() == [EN]
        assert self.ai_calls == []

    async def test_link_with_listing_text_goes_the_old_way(self):
        uid = self.broker()
        await self._bridge(uid, POST, "Zalo")
        joined = "".join(self.texts())
        assert VI.split("{Pn}")[0] not in joined and EN not in joined


# --- the bridges themselves: a short Facebook link is not chat any more, it opens a batch for the bot ---------------

def _wa_batch():
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        return importlib.import_module("batch")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


@pytest.mark.parametrize("text", [SHORT_LINK, "fb.me/xyz", "https://fb.watch/abc/"])
def test_whatsapp_batcher_opens_a_batch_for_a_short_facebook_link(text):
    wb = _wa_batch()
    eng = wb.Batcher(now=lambda: 1000.0)
    acts = eng.on_event(wb.Event(sender="p", kind="text", body=text, msg_id="m1"))
    assert [a[0] for a in acts if a[0] in ("offtopic", "short_chat", "ignore_chat")] == []
    b = eng.batches.get("p")
    # a note alone is handed over as the text (whatsapp_bridge/bridge.py do_forward, WASESSION-C)
    assert b is not None and b.texts == [] and b.notes == [text]


def test_whatsapp_batcher_still_answers_short_chat():
    wb = _wa_batch()
    eng = wb.Batcher(now=lambda: 1000.0)
    acts = eng.on_event(wb.Event(sender="p", kind="text", body="Hôm nay trời đẹp quá bạn ơi", msg_id="m1"))
    assert [a[0] for a in acts] == ["offtopic"]


def test_zalo_batcher_opens_a_batch_for_a_short_facebook_link():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    js = ("const {Batcher}=require('./zalo_bridge/batch.js');"
          "const out=[];"
          "for (const t of %s){const b=new Batcher({now:()=>1000});"
          "const acts=b.onEvent({sender:'p',kind:'text',body:t,msg_id:'m1'});"
          "const bt=b.batches.get('p');out.push({acts:acts.map(a=>a[0]),fwd:bt?bt.forward_text:null});}"
          "console.log(JSON.stringify(out));") % json.dumps([SHORT_LINK, "fb.me/xyz", "Hôm nay trời đẹp quá bạn ơi"])
    res = subprocess.run([node, "-e", js], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
                         timeout=120)
    assert res.returncode == 0, res.stderr[-2000:]
    out = json.loads(res.stdout.strip().splitlines()[-1])
    assert out[0] == {"acts": [], "fwd": SHORT_LINK}          # forward_text = what the bot receives
    assert out[1] == {"acts": [], "fwd": "fb.me/xyz"}
    assert out[2]["acts"] == ["offtopic"] and out[2]["fwd"] is None


# --- end to end: real bot.main() in a child process, the answer goes back on the broker's own bridge chat ------------

@pytest.mark.parametrize("channel", ["whatsapp", "zalo"])
def test_bridge_forward_link_only_is_relayed_back_with_the_fblink_sentence(tmp_path, channel):
    path = str(tmp_path / "fblink2.sqlite")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", BOT_DB_PATH=path)
    prep = ("import db; from db import whatsapp as w, zalo as z; db.init_db(); z.init_zalo_tables(); "
            "w.init_whatsapp_tables(); db.get_or_create_broker(7250012,'fblink2','Anh Link'); "
            "db.update_broker(7250012,pronoun='anh',phone='0905123457',display_name='Anh Link'); "
            "db.set_tier(7250012,'premium',days=0)")
    subprocess.run([sys.executable, "-c", prep], cwd=str(ROOT), env=env, check=True, timeout=120)
    spec = {"broker": 7250012, "photos": [], "channel": channel,
            "story": [{"forward": {"text": LONG_LINK, "photos": [], "src_ref": "m1"}}, {"quiet": 3}]}
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridgefix_driver.py"), path, json.dumps(spec)],
                         capture_output=True, text=True, encoding="utf-8", timeout=240, env=env)
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, out.stderr[-2000:]
    res = json.loads(line[-1][len("BRJSON "):])
    want = VI.format(Pn="Anh")
    assert [r["text"] for r in res["relay"]] == [want]
    assert {r.get("channel") for r in res["relay"]} == {channel}
    sent = [c["p"].get("text") for c in res["calls"] if c["m"] == "sendMessage"]
    assert want in sent                      # the broker's Telegram chat shows it too
