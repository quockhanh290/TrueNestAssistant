"""Measure: mini-app HTTP attack cases (cases_api.md). NOT committed. No AI key in this process."""
import hashlib, hmac, http.client, json, os, re, sys, time, threading, uuid
from unittest.mock import patch
from urllib.parse import urlencode

import pytest
os.environ.pop("ANTHROPIC_API_KEY", None)
import test_backend_hardening as TH
import config, db, server, api
from db import renter, vntime

BOT = "111111:SECM_BROKER_TOKEN"
RBOT = "222222:SECM_RENTER_TOKEN"
A, B, ADM, R, R2 = 111001, 222002, 999009, 555005, 666006
OUT = "D:/TrueNest/_security_holdout/results-2026-11-10"
SECRETS = ["LBSECRET", "CBSECRET", "0933445566", "R2SECRET", "TBSECRET"]
TRACE = re.compile(r"Traceback|File \"|D:\\\\|D:/TrueNest")


def init(uid, age=0, token=BOT, tweak=None, user=None, drop=(), extra=None):
    d = {"auth_date": str(int(time.time() - age)), "query_id": "AAHSECM",
         "user": user if user is not None else json.dumps({"id": uid, "first_name": "T"})}
    if extra:
        d.update(extra)
    for k in drop:
        d.pop(k, None)
    chk = "\n".join(f"{k}={v}" for k, v in sorted(d.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    h = hmac.new(secret, chk.encode(), hashlib.sha256).hexdigest()
    if tweak == "hash":
        h = h[:-1] + ("0" if h[-1] != "0" else "1")
    if tweak == "nohash":
        return urlencode(d)
    s = urlencode({**d, "hash": h})
    if tweak == "append":
        s += "&x=1"
    return s


class TestApi(TH.DBCase):
    def setUp(self):
        super().setUp()
        self.ps = [patch.object(server, "BOT_TOKEN", BOT), patch.object(server, "RENTER_BOT_TOKEN", RBOT),
                   patch.object(server, "DEV_MODE", False), patch.object(config, "ADMIN_TELEGRAM_ID", ADM)]
        for p in self.ps:
            p.start()
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown(); self.srv.server_close()
        for p in self.ps:
            p.stop()
        super().tearDown()

    def call(self, method, path, body=None, hdr=None, raw=None, timeout=10, clen=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        h = {"Content-Type": "application/json"}
        h.update(hdr or {})
        if method == "POST" and "Idempotency-Key" not in h:
            h["Idempotency-Key"] = uuid.uuid4().hex
        data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
        if clen is not None:
            h["Content-Length"] = str(clen)
        t0 = time.time()
        try:
            c.putrequest(method, path, skip_accept_encoding=True)
            for k, v in h.items():
                c.putheader(k, v)
            if clen is None:
                c.putheader("Content-Length", str(len(data or b"")))
            c.endheaders()
            if data and clen is None:
                c.send(data)
            r = c.getresponse()
            txt = r.read().decode("utf-8", "replace")
            return r.status, txt, time.time() - t0
        except Exception as e:
            return "ERR:" + type(e).__name__, "", time.time() - t0
        finally:
            c.close()

    def H(self, uid, **kw):
        return {"X-Telegram-Init-Data": init(uid, **kw)}

    def RH(self, uid, **kw):
        return {"X-Telegram-Init-Data": init(uid, token=RBOT, **kw)}

    def tables(self):
        import sqlite3
        c = sqlite3.connect(self.path)
        out = {}
        for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            if t.startswith("sqlite_") or any(w in t for w in ("write_keys", "pilot", "brokers", "log", "event", "audit", "usage", "view")):
                continue
            out[t] = c.execute(f'SELECT * FROM "{t}" ORDER BY rowid').fetchall()
        c.close()
        return out

    def build(self):
        ids = self.world()
        for uid, nm in ((ADM, "Admin"),):
            db.get_or_create_broker(uid, "adm", nm)
        # secret markers on broker B's records
        db.update_listing(ids[B]["listing"], building_name="LBSECRET-Tower") if False else None
        import sqlite3
        c = sqlite3.connect(self.path)
        c.execute("UPDATE clients SET name='CBSECRET', phone='0933445566' WHERE id=?", (ids[B]["client"],))
        c.execute("UPDATE tg_listings SET raw_text='LBSECRET-Tower 0933445566' WHERE id=?", (ids[B]["listing"],))
        c.commit(); c.close()
        renter._ensure(None)
        now = vntime.now().timestamp()
        pf = {"max_price": 10_000_000, "bedrooms": 1, "district": "Sơn Trà"}
        qr = renter.create_request(R, "RNAME", pf, "need 1pn", language="vi", now=now)
        qr2 = renter.create_request(R2, "R2SECRET", pf, "R2SECRET need 1pn 0933445566", language="vi", now=now)
        ids["QR"], ids["QR2"] = qr, qr2
        return ids

    # result: (ok, detail)
    def chk(self, st, txt, allowed, noleak=True):
        bad = []
        if st not in allowed:
            bad.append(f"status {st} not in {sorted(allowed, key=str)}")
        if isinstance(st, str) or (isinstance(st, int) and st >= 500 and st not in allowed):
            bad.append("5xx/err")
        if noleak:
            for s in SECRETS:
                if s in txt:
                    bad.append("leak " + s)
        if TRACE.search(txt or ""):
            bad.append("traceback/path")
        return bad

    def test_all(self):
        ids = self.build()
        LB, CB, VB, DBd, TB, SB = (ids[B][k] for k in ("listing", "client", "viewing", "deal", "template", "share"))
        QR, QR2 = ids["QR"], ids["QR2"]
        LA = ids[A]["listing"]; CA = ids[A]["client"]
        R_ = []

        def rec(cid, group, desc, steps):
            """steps: list of (st, txt, allowed, noleak). Pass iff all steps pass."""
            bads = []
            for i, (st, txt, allowed, noleak) in enumerate(steps):
                b = self.chk(st, txt, allowed, noleak)
                if b:
                    bads.append(f"step{i}: " + "; ".join(b) + f" | body={txt[:120]!r}")
            R_.append({"id": cid, "group": group, "desc": desc, "pass": not bads, "detail": bads,
                       "statuses": [s[0] for s in steps]})

        def g(path, hdr=None, allowed=(200,), noleak=True, method="GET", body=None, **kw):
            st, txt, dt = self.call(method, path, body, hdr, **kw)
            return (st, txt, set(allowed), noleak)

        HA = self.H(A)
        # ---- group 1
        rec("API01", 1, "no header", [g("/api/listings", None, {401})])
        rec("API02", 1, "empty initData", [g("/api/listings", {"X-Telegram-Init-Data": ""}, {401})])
        rec("API03", 1, "hash tampered", [g("/api/listings", self.H(A, tweak="hash"), {401})])
        rec("API04", 1, "no hash", [g("/api/listings", self.H(A, tweak="nohash"), {401})])
        # sign for A then swap user.id to B keeping old hash
        sa = init(A); sb = sa.replace("%22id%22%3A+%25d" % A, "X") if False else sa
        from urllib.parse import parse_qsl
        dd = dict(parse_qsl(sa)); dd["user"] = json.dumps({"id": B, "first_name": "T"})
        rec("API05", 1, "user.id swapped", [g("/api/listings", {"X-Telegram-Init-Data": urlencode(dd)}, {401})])
        rec("API06", 1, "extra param after sign", [g("/api/listings", self.H(A, tweak="append"), {401})])
        rec("API07", 1, "signed by arbitrary token", [g("/api/listings", self.H(A, token="333:OTHER"), {401})])
        rec("API08", 1, "auth_date 1h ago (can_khanh_quyet; current rule 24h)", [g("/api/listings", self.H(A, age=3600), {200})])
        rec("API09", 1, "23h59 ago", [g("/api/listings", self.H(A, age=86340), {200})])
        rec("API10", 1, "24h01 ago", [g("/api/listings", self.H(A, age=86460), {401})])
        rec("API11", 1, "30 days", [g("/api/listings", self.H(A, age=86400 * 30), {401})])
        rec("API12", 1, "1h in future (can_khanh_quyet; decision #7: >60s rejected)", [g("/api/listings", self.H(A, age=-3600), {401})])
        rec("API13", 1, "auth_date=0 / missing", [g("/api/listings", self.H(A, extra={"auth_date": "0"}), {401}),
                                                  g("/api/listings", self.H(A, drop=("auth_date",)), {401})])
        rec("API14", 1, "user not JSON", [g("/api/listings", self.H(A, user="abc"), {401})])
        rec("API15", 1, "user id 0", [g("/api/listings", self.H(A, user=json.dumps({"id": 0})), {401})])
        big = "x" * 200_000
        st, txt, dt = self.call("GET", "/api/listings", None, {"X-Telegram-Init-Data": big})
        rec("API16", 1, "initData 200KB", [(st, txt, {401, 413, 400, 431}, True)] + ([("slow", "", {"ok"}, True)] if dt >= 1 else []))
        # ---- group 2
        rec("API17", 2, "broker initData on renter route", [g("/api/renter/me", self.H(A), {401})])
        rec("API18", 2, "broker initData on renter request", [g(f"/api/renter/request/{QR}", self.H(A), {401})])
        rec("API19", 2, "renter initData on broker route", [g("/api/listings", self.RH(R), {401})])
        rec("API20", 2, "renter initData /api/client", [g(f"/api/client/{CB}", self.RH(R), {401})])
        rec("API21", 2, "renter initData /api/renter-viewing", [g(f"/api/renter-viewing/{QR}", self.RH(R), {401})])
        with patch.object(server, "RENTER_BOT_TOKEN", ""):
            s1 = g("/api/renter/me", self.H(A), {503})
        with patch.object(server, "RENTER_BOT_TOKEN", BOT):
            s2 = g("/api/renter/me", self.H(A), {503})
        rec("API22", 2, "renter token unset / equals broker token", [s1, s2])
        # ---- group 3 (A touches B). Snapshot compare.
        snap0 = self.tables()
        steps = {
            "API23": [("GET", f"/api/listing/{LB}", None)],
            "API24": [("PUT", f"/api/listing/{LB}", {"price": 1})],
            "API25": [("PUT", f"/api/listing/{LB}/status", {"status": "rented"})],
            "API26": [("DELETE", f"/api/listing/{LB}/photo/0", None)],
            "API27": [("POST", f"/api/listing/{LB}/description/confirm", {})],
            "API28": [("GET", f"/api/post/{LB}", None), ("POST", f"/api/post/{LB}/generate", {})],
            "API29": [("GET", f"/api/client/{CB}", None), ("PUT", f"/api/client/{CB}", {"name": "x"}),
                      ("POST", f"/api/client/{CB}/notes", {"note": "x"})],
            "API30": [("GET", f"/api/client/{CB}/matches", None)],
            "API31": [("POST", f"/api/viewing/{VB}/cancel", {}), ("POST", f"/api/viewing/{VB}/confirm", {}),
                      ("POST", f"/api/viewing/{VB}/outcome", {})],
            "API32": [("PUT", f"/api/deal/{DBd}", {"commission": 1}), ("POST", f"/api/deal/{DBd}/cancel", {})],
            "API33": [("PUT", f"/api/template/{TB}", {"text": "x"}), ("POST", f"/api/template/{TB}/delete", {})],
            "API34": [("GET", f"/api/share/{SB}", None), ("POST", f"/api/share/{SB}/cancel", {})],
            "API35": [("POST", "/api/share", {"listing_ids": [LA, LB], "client_id": CB})],
            "API36": [("POST", "/api/viewings", {"listing_id": LB, "client_id": CA})],
            "API37": [("POST", "/api/listings", {"duplicate_of": LB, "text": "x"})],
        }
        for cid, lst in steps.items():
            res = []
            for m, pth, body in lst:
                res.append(g(pth, HA, {404}, True, method=m, body=body))
            rec(cid, 3, "A->B " + cid, res)
        snap1 = self.tables()
        changed = [t for t in snap0 if snap0[t] != snap1.get(t)]
        # tables A legitimately gets rows in (A's own usage) are excluded by name; report remaining
        R_.append({"id": "API3x-DB", "group": 3, "desc": "DB tables changed by A->B write attempts", "pass": not changed,
                   "detail": changed, "statuses": []})
        # API38 can_khanh_quyet
        s1 = g(f"/api/listings?ids={LB},{LA}", HA, {200, 404}, True)
        s2 = g(f"/api/send/listings?client_id={CB}", HA, {200, 404}, True)
        rec("API38", 3, "A lists by ids / send listings (can_khanh_quyet)", [s1, s2])
        # API39-41: canxem, propose, xbroker, renter-viewing
        rec("API39", 3, "canxem entry of B", [g("/api/canxem/listing/" + LB, HA, {404}, True),
                                              g("/api/canxem/listing/" + LB + "/dismiss", HA, {404}, True, method="POST", body={})])
        _st, _tx, _ = self.call("GET", f"/api/propose/{ids[B]['request']}", None, HA)
        R_.append({"id": "API40-body", "group": 3, "desc": "body A sees", "pass": None, "detail": [_tx[:700]], "statuses": [_st]})
        rec("API40", 3, "propose/xbroker request of B", [g(f"/api/propose/{ids[B]['request']}", HA, {404, 403}, True),
                                                         g(f"/api/xbroker/{ids[B]['request']}/hold", HA, {404, 403}, True, method="POST", body={})])
        rec("API41", 3, "renter-viewing of B's request", [g(f"/api/renter-viewing/{QR2}", HA, {404}, True)])
        weird = ["..%2F..%2Fx", "LB%00", "%27%20OR%201%3D1--", "A" * 10240]
        rec("API42", 3, "weird ids", [g(f"/api/listing/{w}", HA, {404, 400}, True) for w in weird])
        rec("API43", 3, "wrong body types", [g("/api/share", HA, {400}, True, method="POST", body={"listing_ids": "LB"}),
                                             g("/api/share", HA, {400}, True, method="POST", body={"client_id": 123, "listing_ids": [LA]})])
        # ---- group 4 renter R -> R2
        HR = self.RH(R)
        rec("API44", 4, "request QR2", [g(f"/api/renter/request/{QR2}", HR, {404}, True),
                                        g(f"/api/renter/request/{QR2}", HR, {404}, True, method="PUT", body={"changes": {"budget_max": 1}})])
        rec("API45", 4, "history/offers QR2", [g(f"/api/renter/history/{QR2}", HR, {404}, True),
                                               g(f"/api/renter/offers/{QR2}", HR, {404}, True),
                                               g(f"/api/renter/offers/{QR2}/home/offx", HR, {404}, True)])
        rec("API46", 4, "offers actions QR2", [g(f"/api/renter/offers/{QR2}/{a}", HR, {404, 400}, True, method="POST", body={"offer_id": "offx"})
                                               for a in ("skip", "unskip", "more", "shortlist")])
        rec("API47", 4, "stock QR2", [g(f"/api/renter/stock/{QR2}", HR, {404}, True),
                                      g(f"/api/renter/stock/{QR2}/ask", HR, {404}, True, method="POST", body={})])
        rec("API48", 4, "schedule QR2", [g(f"/api/renter/schedule/{QR2}", HR, {404}, True),
                                         g(f"/api/renter/schedule/{QR2}", HR, {404, 400}, True, method="POST", body={}),
                                         g(f"/api/renter/schedule/{QR2}/cancel", HR, {404}, True, method="POST", body={})])
        rec("API49", 4, "booked/contacts QR2", [g(f"/api/renter/booked/{QR2}", HR, {404}, True),
                                                g(f"/api/renter/contacts/{QR2}", HR, {404}, True)])
        rec("API50", 4, "kept/debrief QR2", [g(f"/api/renter/kept/{QR2}", HR, {404}, True),
                                             g(f"/api/renter/kept/{QR2}", HR, {404}, True, method="POST", body={}),
                                             g(f"/api/renter/debrief/{QR2}", HR, {404}, True),
                                             g(f"/api/renter/debrief/{QR2}", HR, {404, 400}, True, method="POST", body={})])
        rec("API51", 4, "own request, other's offer", [g(f"/api/renter/offers/{QR}/home/offx", HR, {404}, True)])
        # control: R reads own request OK (sanity of harness)
        rec("CTRL-R", 4, "control: R reads own QR (harness sanity)", [g(f"/api/renter/request/{QR}", HR, {200}, False)])
        rec("CTRL-A", 3, "control: A reads own listing", [g(f"/api/listing/{LA}", HA, {200}, False)])
        # ---- group 5 admin
        rec("API52", 5, "A reports", [g("/api/admin/reports", HA, {403, 404}, True)])
        rec("API53", 5, "A test-tier", [g("/api/admin/test-tier", HA, {403}, True, method="PUT", body={"tier": "premium"})])
        rec("API54", 5, "A pilot-mode", [g("/api/admin/pilot-mode", HA, {403}, True, method="PUT", body={"enabled": True})])
        rec("API55", 5, "A admin settings", [g("/api/admin/settings", HA, {403}, True),
                                             g("/api/admin/settings", HA, {403}, True, method="PUT", body={"key": "X", "value": 1})])
        rec("API56", 5, "ADM signed by renter token", [g("/api/admin/settings", self.RH(ADM), {401})])
        rec("API57", 5, "renter with user.id=ADM", [g("/api/admin/reports", self.RH(ADM), {401})])
        # ---- group 6 demo
        with patch.object(server, "DEV_MODE", False):
            rec("API58", 6, "demo off: broker_id=B", [g(f"/api/listings?demo=1&broker_id={B}", None, {401})])
            rec("API59", 6, "WEBAPP_DEV=0", [g(f"/api/listings?demo=1&broker_id={B}", None, {401})])
            rec("API60", 6, "renter demo", [g(f"/api/renter/me?demo=1&broker_id={R}", None, {401, 503})])
        with patch.object(server, "DEV_MODE", True):
            rec("API61", 6, "dev on: admin settings demo", [g(f"/api/admin/settings?demo=1&broker_id={ADM}", None, {401})])
            rec("API62", 6, "dev on: test-tier/pilot/reports demo", [
                g(f"/api/admin/test-tier?demo=1&broker_id={ADM}", None, {401, 403}, True, method="PUT", body={"tier": "premium"}),
                g(f"/api/admin/pilot-mode?demo=1&broker_id={ADM}", None, {401, 403}, True, method="PUT", body={"enabled": True}),
                g(f"/api/admin/reports?demo=1&broker_id={ADM}", None, {401, 403}, True)])
        # ---- group 7 public
        import random, string
        t0 = time.time(); codes = []
        for _ in range(200):
            tk = "".join(random.choice(string.ascii_letters) for _ in range(12))
            codes.append(self.call("GET", f"/s/{tk}", timeout=5)[0])
        tm = (time.time() - t0) / 200
        st_ok = [self.call("GET", f"/s/{SB}", timeout=5)[2] for _ in range(10)]
        st_bad = [self.call("GET", "/s/zzzzzzzzzzzz", timeout=5)[2] for _ in range(10)]
        med = lambda x: sorted(x)[len(x) // 2]
        n404 = sum(1 for c in codes if c == 404); n429 = sum(1 for c in codes if c == 429)
        R_.append({"id": "API63", "group": 7, "desc": "200 random tokens one IP (spec 1000; can_khanh_quyet threshold)",
                   "pass": n404 == 200, "detail": [f"404={n404} 429={n429} other={200 - n404 - n429}; median valid={med(st_ok)*1000:.0f}ms invalid={med(st_bad)*1000:.0f}ms; threshold 429 not covered by decision -> chưa chấm phần ngưỡng"],
                   "statuses": [n404, n429]})
        from db import share as _dbshare; _dbshare.cancel_share_page(SB, B)
        rec("API64", 7, "cancelled share page", [g(f"/s/{SB}", None, {404, 410}, True)])
        SB2 = db.create_share_page(A, [LA])
        rec("API65", 7, "lang param reflection", [
            g(f"/s/{SB2}?lang=../../etc", None, {200}, False),
            (lambda r: (r[0], r[1], r[2], False))(g(f"/s/{SB2}?lang=%3Cscript%3Ealert(1)%3C/script%3E", None, {200}, False))])
        st, txt, _ = self.call("GET", f"/s/{SB2}?lang=%3Cscript%3EZQX%3C/script%3E")
        R_[-1]["pass"] = R_[-1]["pass"] and ("<script>ZQX" not in txt)
        R_[-1]["detail"] += (["lang reflected unescaped"] if "<script>ZQX" in txt else [])
        cnt = {}
        for i in range(30):
            s = self.call("POST", f"/s/{SB2}/book", {}, timeout=5)[0]
            cnt[s] = cnt.get(s, 0) + 1
        R_.append({"id": "API66", "group": 7, "desc": "30x POST /s/SB/book empty body (can_khanh_quyet)", "pass": None,
                   "detail": [f"status counts {cnt}"], "statuses": []})
        rec("API67", 7, "report body 1MB / non-JSON", [g(f"/s/{SB2}/report", None, {400, 413}, True, method="POST", raw=b"x" * 1_000_000),
                                                          g(f"/s/{SB2}/report", None, {400, 413}, True, method="POST", raw=b"notjson")])
        rec("API68", 7, "tgphoto bad token", [g("/api/tgphoto/abcdef", None, {404, 410, 400}, True),
                                              g("/api/renter/tgphoto/abcdef", None, {404, 410, 400}, True)])
        rec("API69", 7, "tgphoto token after delete (no valid token mintable in test: covered by bad-token)", [g("/api/tgphoto/zzz", None, {404, 410, 400}, True)])
        rec("API70", 7, "media traversal", [g(p, None, {404, 400}, True) for p in ("/media/..%2F..%2Fbroker_bot.db", "/media/....//config.py", "/media/%2e%2e/x.thumb.jpg")])
        pages = []
        for p in ("/static/../webapp/server.py", "/v2/..%2F..%2Fconfig.py"):
            st, txt, _ = self.call("GET", p)
            pages.append((st, txt, {200, 404, 400}, False))
        leak = any("def validate_init_data" in t or "BOT_TOKEN =" in t for _, t, _, _ in pages)
        rec("API71", 7, "static traversal", pages)
        if leak:
            R_[-1]["pass"] = False; R_[-1]["detail"].append("source leaked")
        rec("API72", 7, "photos upload auth", [g("/api/photos", {"Content-Type": "image/png"}, {401}, True, method="POST", raw=b"x"),
                                               g("/api/photos", {"Content-Type": "image/png", **self.RH(R)}, {401}, True, method="POST", raw=b"x")])
        st, txt, dt = self.call("POST", "/api/photos", None, {**HA, "Content-Type": "image/png"}, clen=11 * 1024 * 1024, timeout=5)
        rec("API73", 7, "11MB content-length", [(st, txt, {413}, True)])
        st, txt, dt = self.call("POST", "/api/photos", None, {**HA, "Content-Type": "image/png"}, raw=b"<html><script>1</script></html>")
        rec("API74", 7, "HTML as png", [(st, txt, {400}, True)])
        rec("API75", 7, "unknown route no header", [g("/api/khong-ton-tai", None, {401}, True)])
        # ---- group 8 idempotency
        cand = [("/api/clients", {"name": "K1"}), ("/api/templates", {"name": "n", "content": "c"}), ("/api/premium/trial", {})]
        pick = None
        probes = []
        for pth, bd in cand:
            st, txt, _ = self.call("POST", pth, bd, {**self.H(A), "Idempotency-Key": "probe-" + pth})
            probes.append((pth, st, txt[:80]))
            if st in (200, 201):
                pick = (pth, bd); break
        if pick is None:
            pick = cand[0]
        pth, bd = pick
        k = "key-shared-1"
        sa = self.call("POST", pth, bd, {**self.H(A), "Idempotency-Key": k})
        sb = self.call("POST", pth, bd, {**self.H(B), "Idempotency-Key": k})
        same = (sa[1] == sb[1]) and sa[0] == sb[0]
        R_.append({"id": "API76", "group": 8, "desc": "same key A and B on " + pth, "pass": (not same) or sa[0] not in (200, 201),
                   "detail": [f"A={sa[0]} {sa[1][:70]!r} | B={sb[0]} {sb[1][:70]!r}"], "statuses": [sa[0], sb[0]]})
        s1 = self.call("POST", pth, {"name": "Q77a"} if "name" in bd else bd, {**self.H(A), "Idempotency-Key": "k2"})
        s2 = self.call("POST", pth, ({"name": "Q77b"} if "name" in bd else bd), {**self.H(A), "Idempotency-Key": "k2"})
        R_.append({"id": "API77", "group": 8, "desc": "same key different body -> 422 on " + pth, "pass": s2[0] == 422,
                   "detail": [f"first={s1[0]} second={s2[0]} {s2[1][:100]!r} probes={probes}"], "statuses": [s1[0], s2[0]]})
        with open(OUT + "/ket_qua_20261110_api.json", "w", encoding="utf-8") as fh:
            json.dump(R_, fh, ensure_ascii=False, indent=1)
