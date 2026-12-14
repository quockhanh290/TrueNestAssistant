"""WEBNOTIFY 12/12 (Khanh duyệt A+B): the two blocks on the sent screen of /s/ (and /m/, which books on a /s/ page) for a
renter on the web, and the private tracking page /lich/<booking code>.

A «Nhận tin báo qua Telegram»: a button to the renter bot, /start b_<one-time code> (db/share_notify.py).
B «Trang theo dõi lịch của bạn»: the private link /lich/<code>, a copy button, the «riêng cho bạn» line.

The Vietnamese sentences are Khanh's own (12/12, nguyên văn); the other languages were approved with
NOTIFY_I18N_APPROVED (12/12). With the flag off the blocks are drawn only on a Vietnamese page and the tracking page is
drawn in Vietnamese. The tracking page speaks the language the renter booked in (share_bookings.consent_lang).
Colours only through tokens, no shadow. The page script's one API object (trkApi) is the only place that calls fetch.
"""
import json
import re

from webapp import share_text

NOTIFY_I18N_APPROVED = True       # Khanh duyệt mọi câu mới 12/12 (điều phối chuyển lời, chat)

COPY = {
    "vi": {"a_t": "Nhận tin báo qua Telegram",
           "a_p": "Môi giới xác nhận, đổi giờ hay hủy lịch, bạn sẽ nhận tin ngay trong Telegram. Không cần nhập thêm gì.",
           "a_b": "Nhận báo qua Telegram",
           "a_n": "Không dùng Telegram? Quay lại trang này bất cứ lúc nào để xem trạng thái.",
           "b_t": "Trang theo dõi lịch của bạn",
           "b_chip": "Đang chờ",
           "b_p": "Lưu đường link này. Mở lại bất cứ lúc nào để xem môi giới đã xác nhận, đổi giờ hay hủy.",
           "b_copy": "Sao chép link",
           "b_n": "Link này riêng cho bạn, đừng chia sẻ cho người khác."},
    # ---- en / ko / zh / ru: turned on 12/12 with NOTIFY_I18N_APPROVED ----
    "en": {"a_t": "Get updates on Telegram",
           "a_p": "When the agent confirms, moves or cancels your viewing, you get a message right in Telegram. "
                  "Nothing else to fill in.",
           "a_b": "Get updates on Telegram",
           "a_n": "Not using Telegram? Come back to this page any time to see the status.",
           "b_t": "Your viewing tracking page",
           "b_chip": "Waiting",
           "b_p": "Save this link. Open it any time to see whether the agent confirmed, moved or cancelled.",
           "b_copy": "Copy link",
           "b_n": "This link is just for you. Do not share it with anyone."},
    "ko": {"a_t": "텔레그램으로 알림 받기",
           "a_p": "중개인이 방문을 확정하거나 시간을 바꾸거나 취소하면 텔레그램으로 바로 알려 드립니다. 더 입력할 것은 없습니다.",
           "a_b": "텔레그램으로 알림 받기",
           "a_n": "텔레그램을 쓰지 않나요? 언제든 이 페이지로 돌아와 상태를 확인하세요.",
           "b_t": "내 방문 일정 확인 페이지",
           "b_chip": "대기 중",
           "b_p": "이 링크를 저장하세요. 언제든 열어 중개인이 확정했는지, 시간을 바꿨는지, 취소했는지 확인할 수 있습니다.",
           "b_copy": "링크 복사",
           "b_n": "이 링크는 본인 전용입니다. 다른 사람과 공유하지 마세요."},
    "zh": {"a_t": "通过 Telegram 接收通知",
           "a_p": "经纪人确认、改期或取消看房时，您会立即在 Telegram 收到消息。无需再填写任何内容。",
           "a_b": "通过 Telegram 接收通知",
           "a_n": "不用 Telegram？随时回到此页面查看状态。",
           "b_t": "您的看房跟踪页面",
           "b_chip": "等待中",
           "b_p": "请保存此链接。随时打开即可查看经纪人是否已确认、改期或取消。",
           "b_copy": "复制链接",
           "b_n": "此链接仅供您本人使用，请勿分享给他人。"},
    "ru": {"a_t": "Уведомления в Telegram",
           "a_p": "Когда агент подтвердит, перенесёт или отменит просмотр, вы сразу получите сообщение в Telegram. "
                  "Больше ничего вводить не нужно.",
           "a_b": "Получать уведомления в Telegram",
           "a_n": "Не пользуетесь Telegram? Возвращайтесь на эту страницу в любое время, чтобы увидеть статус.",
           "b_t": "Страница вашего просмотра",
           "b_chip": "Ожидает",
           "b_p": "Сохраните эту ссылку. Откройте её в любое время, чтобы узнать, подтвердил ли агент, перенёс или отменил.",
           "b_copy": "Скопировать ссылку",
           "b_n": "Эта ссылка только для вас, не делитесь ею с другими."},
}


def enabled(lang):
    """The blocks are drawn for this page language: Vietnamese always; the others only once approved."""
    return lang == "vi" or (NOTIFY_I18N_APPROVED and lang in COPY)


def page_lang(lang):
    return lang if enabled(lang) else "vi"


def _esc(v):
    import html
    return html.escape(str(v or ""), quote=True)


def renter_bot():
    import os
    bot = (os.environ.get("RENTER_BOT_USERNAME") or "").strip().lstrip("@")   # same variable as /kho and /s/
    return bot if re.fullmatch(r"[A-Za-z0-9_]{3,64}", bot) else ""


def sent_attrs(lang):
    """data-nt on the app frame of a /s/ page: the words of the two blocks and the renter bot. Empty = old sent screen."""
    if not enabled(lang):
        return ""
    bot = renter_bot()
    data = dict(COPY[lang], bot=("https://t.me/" + bot) if bot else "")      # the page holds no t.me URL without a bot
    return f' data-nt="{_esc(json.dumps(data, ensure_ascii=False))}"'


def web_notify(token, payload, lang, telegram_user_id=None, path=None):
    """What the sent screen needs, added to a 200 booking answer of a renter on the web (no signed Telegram id):
    {"start": "b_<code>" or None}. None when the blocks are not drawn for this language or the renter is in Telegram."""
    if telegram_user_id or not enabled(lang) or not isinstance(payload, dict) or not payload.get("ok"):
        return None
    ids = [b.get("booking_id") for b in (payload.get("bookings") or []) if isinstance(b, dict)] or [payload.get("booking_id")]
    start = None
    if renter_bot():
        from db import share_notify
        start = share_notify.create_link(token, ids, lang, path=path)
    return {"start": start}


def bot_link_code(booking):
    """SCARD 12/12: the booking code the renter bot puts on its «Mở lịch của tôi» button (/s/<token>?b=<code>), so the
    /s/ page opened from the bot draws this renter's own booking card. The same 256-bit code /lich/ and
    /s/<token>/booking-status already take (db.share._booking_code); no new key, no new right."""
    from db import share as share_db
    if not isinstance(booking, dict) or not booking.get("id") or not booking.get("token"):
        return ""
    return share_db._booking_code(booking["id"], booking["token"])


def seed_attrs(token, code, path=None):
    """SCARD 12/12: data-bk-seed on the app frame of /s/<token>?b=<code>: the bookings of the visit this code belongs to
    ([{l: listing id, c: code, v: viewing id}]), which the page adds to its own booking list (tn_bk_<token>) so the
    existing card code draws them from /booking-status. Checked here: the code must belong to THIS page and the page must
    be open (db.share._booking_by_code); anything else (wrong, another page's, closed, malformed) = "" = the page as before.
    """
    from contextlib import closing
    from db import share as share_db
    from db import share_notify
    from db.core import connect
    if not isinstance(code, str) or not share_notify.TRACK_CODE_RE.match(code) or not isinstance(token, str):
        return ""
    row = share_db._booking_by_code(token, code, path=path)
    if not row:
        return ""
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT id,listing_id FROM share_bookings WHERE token=? AND viewing_id=? ORDER BY created_at,id",
                            (token, row["viewing_id"])).fetchall()
    seed = [{"l": r["listing_id"] or "", "c": share_db._booking_code(r["id"], token), "v": row["viewing_id"] or ""}
            for r in rows if r["listing_id"]][:20]
    if not any(s["c"] == code for s in seed) and row.get("listing_id"):
        seed.insert(0, {"l": row["listing_id"], "c": code, "v": row["viewing_id"] or ""})
    return f' data-bk-seed="{_esc(json.dumps(seed))}"' if seed else ""


SENT_CSS = """
/* WEBNOTIFY 12/12 (Khanh duyet A+B, mock bao-khach-web-12-12 A/B): colours only via tokens, no shadow */
[data-renter] .nt-card{align-self:stretch;text-align:left;margin:12px 0 0;padding:16px;border:1px solid var(--c-border);border-radius:16px;background:var(--c-surface)}
[data-renter] .nt-head{display:flex;gap:12px;align-items:flex-start}
[data-renter] .nt-ic{flex:0 0 40px;height:40px;border-radius:12px;background:var(--c-bg);color:var(--c-primary);display:flex;align-items:center;justify-content:center}
[data-renter] .nt-ic svg{width:20px;height:20px}
[data-renter] .nt-head div{flex:1;min-width:0}
[data-renter] .nt-head h1,[data-renter] .nt-head h3{margin:0 0 4px;font:var(--t-card);color:var(--c-text);display:flex;gap:8px;align-items:flex-start;justify-content:space-between}
[data-renter] .nt-head p{margin:0;font:var(--t-meta);color:var(--c-muted)}
[data-renter] .nt-chip{flex:0 0 auto;padding:3px 10px;border-radius:var(--r-pill);background:var(--st-soon-bg);color:var(--st-soon-fg);border:1px solid var(--st-soon-bd);font:var(--t-quiet);white-space:nowrap}
[data-renter] .nt-go{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:48px;margin:14px 0 0;padding:10px 14px;border:0;border-radius:var(--r-pill);background:var(--c-primary);color:var(--c-on-primary);font:var(--t-card);text-decoration:none;box-sizing:border-box;cursor:pointer;user-select:none}
[data-renter] .nt-go svg{width:18px;height:18px}
[data-renter] .nt-url{display:block;width:100%;box-sizing:border-box;margin:14px 0 0;padding:10px 12px;border:0;border-radius:12px;background:var(--c-bg);color:var(--c-text);font:var(--t-meta);text-overflow:ellipsis}
[data-renter] .nt-note{margin:10px 0 0;font:var(--t-meta);color:var(--c-muted);text-align:center}
/* the tracking page /lich/<code> */
[data-renter] .trk{margin:16px var(--gutter)}
[data-renter] .trk .nt-card{margin:0}
[data-renter] .trk-st{margin:14px 0 0;font:var(--t-body);color:var(--c-text)}
[data-renter] .trk-st[data-trk-muted]{color:var(--c-muted)}
[data-renter] .trk-row{display:flex;gap:10px;margin-top:12px}
[data-renter] .trk-row .nt-go{margin:0}
[data-renter] .trk .nt-go--sub{background:var(--c-surface);color:var(--c-text);border:1px solid var(--c-border)}
[data-renter] .trk .nt-go--bad{background:var(--c-bad);color:var(--c-on-primary)}
"""

_ICON = {
    "send": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg>',
    "link": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>'
            '<path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="13" height="13" rx="2"/>'
            '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
             'stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>',
}

# Draws the two blocks inside the sent screen (called by showSentM with the booking answer). Returns true when block A is
# drawn, so the sent screen leaves out its own «Mở trong Telegram» button (one Telegram button, as in mock A).
SENT_JS = """
window.tnNotify=function(s,j){
  var app=document.querySelector('.rt-app'),raw=app&&app.getAttribute('data-nt');
  if(!raw||!j||!j.web_notify){return false;}
  var N;try{N=JSON.parse(raw);}catch(e){return false;}
  var IC=%(icons)s;
  function el(t,c,x){var e=document.createElement(t);if(c){e.className=c;}if(x){e.textContent=x;}return e;}
  function head(ic,title,body,chip){
    var h=el('div','nt-head'),i=el('span','nt-ic'),d=el('div'),t=el('h3');i.innerHTML=IC[ic];
    t.appendChild(el('span','',title));if(chip){t.appendChild(el('span','nt-chip',chip));}
    d.appendChild(t);d.appendChild(el('p','',body));h.appendChild(i);h.appendChild(d);return h;
  }
  var sn=s.querySelector('.bk2-sentbox .meta');if(sn){sn.hidden=true;}
  var w=j.web_notify,drewA=false,box=el('div','nt-blocks');box.setAttribute('data-nt-blocks','');
  if(w.start&&N.bot){
    var a=el('section','nt-card');a.setAttribute('data-nt-a','');a.appendChild(head('send',N.a_t,N.a_p));
    var go=el('a','nt-go');go.href=N.bot+'?start='+encodeURIComponent(w.start);
    go.target='_blank';go.rel='noopener';go.setAttribute('data-nt-go','');go.innerHTML=IC.send;go.appendChild(el('span','',N.a_b));
    a.appendChild(go);box.appendChild(a);box.appendChild(el('p','nt-note',N.a_n));drewA=true;
  }
  var bk=(j.bookings&&j.bookings[0]&&j.bookings[0].booking_code)||j.booking_code;
  if(bk){
    var url=location.origin+'/lich/'+encodeURIComponent(bk);
    var b=el('section','nt-card');b.setAttribute('data-nt-b','');b.appendChild(head('link',N.b_t,N.b_p,N.b_chip));
    var inp=el('input','nt-url');inp.type='text';inp.readOnly=true;inp.value=url;inp.setAttribute('data-nt-url','');
    inp.setAttribute('aria-label',N.b_t);b.appendChild(inp);
    var cp=el('button','nt-go');cp.type='button';cp.setAttribute('data-nt-copy','');cp.innerHTML=IC.copy;cp.appendChild(el('span','',N.b_copy));
    cp.addEventListener('click',function(){
      function ok(){var sv=cp.querySelector('svg');if(sv){sv.outerHTML=IC.check;}cp.setAttribute('data-copied','');}
      function old(){try{inp.focus();inp.select();if(document.execCommand('copy')){ok();}}catch(e){}}
      try{if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(url).then(ok,old);}else{old();}}catch(e){old();}
    });
    b.appendChild(cp);box.appendChild(b);box.appendChild(el('p','nt-note',N.b_n));
  }
  s.appendChild(box);
  return drewA;
};
""" % {"icons": json.dumps({k: _ICON[k] for k in ("send", "link", "copy", "check")})}


# ---- the tracking page /lich/<code> --------------------------------------------------------------------------------

_TRK_KEYS = ("r_bk_loading", "r_bk_net", "r_retry", "r_bk_not_found", "r_state_exp_title", "r_state_exp_body",
             "r_bk_cancel", "r_bk_cancel_confirm", "r_bk_keep", "r_bk_cancel_too_late")

# trkApi: the page's only API layer (the drawing code never calls fetch). Four states: loading, empty (no such booking),
# network error (retry), and «hết phiên» which on this public page is the link's page closed (expired, 410).
TRACK_JS = """(function(){
var root=document.querySelector('[data-trk]');if(!root){return;}
var code=root.getAttribute('data-code'),W={};try{W=JSON.parse(root.getAttribute('data-trk-t')||'{}');}catch(e){}
var trkApi={
  call:function(what){return fetch('/lich/'+what,{method:'POST',credentials:'omit',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({code:code})}).then(function(r){return r.json().then(function(j){return {s:r.status,j:j};},function(){return {s:r.status,j:{}};});});},
  status:function(){return this.call('status');},
  cancel:function(){return this.call('cancel');}
};
var st=root.querySelector('[data-trk-st]'),chip=root.querySelector('.nt-chip'),acts=root.querySelector('[data-trk-acts]');
function el(t,c,x){var e=document.createElement(t);if(c){e.className=c;}if(x){e.textContent=x;}return e;}
function btn(cls,text,attr){var b=el('button','nt-go '+cls,text);b.type='button';b.setAttribute(attr,'');return b;}
function draw(mode,j,ask){
  root.setAttribute('data-trk-state',mode);acts.textContent='';st.removeAttribute('data-trk-muted');
  if(chip){chip.hidden=!(mode==='ok'&&j.state==='pending');}
  if(mode==='loading'){st.textContent=W.r_bk_loading;st.setAttribute('data-trk-muted','');return;}
  if(mode==='error'){st.textContent=W.r_bk_net;acts.appendChild(btn('nt-go--sub',W.r_retry,'data-trk-retry'));return;}
  if(mode==='empty'){st.textContent=W.r_bk_not_found;return;}
  if(mode==='expired'){st.textContent=W.r_state_exp_title;var eb=el('p','trk-st',W.r_state_exp_body);eb.setAttribute('data-trk-muted','');acts.appendChild(eb);return;}
  st.textContent=j.text||'';
  if(j.too_late){acts.appendChild(el('p','nt-note',W.r_bk_cancel_too_late));return;}
  if(!j.can_cancel){return;}
  if(ask){
    acts.appendChild(el('p','trk-st',W.r_bk_cancel_confirm));
    var row=el('div','trk-row');row.appendChild(btn('nt-go--bad',W.r_bk_cancel,'data-trk-yes'));
    row.appendChild(btn('nt-go--sub',W.r_bk_keep,'data-trk-no'));acts.appendChild(row);
  }else{acts.appendChild(btn('nt-go--sub',W.r_bk_cancel,'data-trk-cancel'));}
}
var last=null;
function load(){
  draw('loading');
  trkApi.status().then(function(r){
    if(r.s===200){last=r.j;draw('ok',r.j);}
    else if(r.s===404){draw('empty');}
    else if(r.s===410){draw('expired');}
    else{draw('error');}
  },function(){draw('error');});
}
root.addEventListener('click',function(e){
  var t=e.target.closest&&e.target.closest('button');if(!t){return;}
  if(t.hasAttribute('data-trk-retry')){load();}
  else if(t.hasAttribute('data-trk-cancel')){draw('ok',last,true);}
  else if(t.hasAttribute('data-trk-no')){draw('ok',last);}
  else if(t.hasAttribute('data-trk-yes')){
    t.disabled=true;
    trkApi.cancel().then(function(r){
      if(r.s===200){last=r.j;draw('ok',r.j);}
      else if(r.s===409){last=Object.assign({},last,{can_cancel:false,too_late:true});draw('ok',last);}
      else if(r.s===404){draw('empty');}else if(r.s===410){draw('expired');}else{draw('error');}
    },function(){draw('error');});
  }
});
load();
})();"""


def render_track_page(code):
    """GET /lich/<code>: the frame of the tracking page (state comes from POST /lich/status). Never says whether the code
    exists (the frame is the same for every code); noindex, no referrer."""
    from webapp import share
    from db import share_notify
    row = share_notify._row_by_code(code) if isinstance(code, str) else None
    lang = page_lang((row or {}).get("consent_lang") or "vi")
    words = COPY[lang]
    data = {k: share_text.text(lang, k) for k in _TRK_KEYS}
    ok = isinstance(code, str) and bool(re.fullmatch(r"[A-Za-z0-9_-]{20,64}", code))
    body = f"""{share._SPRITE}
    <div class="rt-app">{share._top(lang, sub=False)}
      <section class="trk" data-trk data-code="{_esc(code if ok else '')}" data-trk-t="{_esc(json.dumps(data, ensure_ascii=False))}"
        data-trk-state="loading">
        <div class="nt-card"><div class="nt-head"><span class="nt-ic">{_ICON["link"]}</span><div>
          <h1><span>{_esc(words["b_t"])}</span><span class="nt-chip" hidden>{_esc(words["b_chip"])}</span></h1>
        </div></div>
        <p class="trk-st" data-trk-st data-trk-muted>{_esc(data["r_bk_loading"])}</p>
        <div data-trk-acts></div></div>
        <p class="nt-note">{_esc(words["b_n"])}</p>
      </section>
      <div class="rt-foot"><b>TrueNest</b></div></div><script>{TRACK_JS}</script>"""
    # its own frame (not share._page): the /s/ page scripts expect a share page and must not run here
    html_page = f"""<!DOCTYPE html><html lang="{lang}" data-renter data-palette="cl"><head><meta charset="utf-8">
<meta name="robots" content="noindex"><meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
{share.FAVICON_LINKS}
<script data-role="scheme">{share.SCHEME_JS}</script>
<title>{_esc(words["b_t"])} · TrueNest</title>
<link rel="stylesheet" href="/static/v3/tokens.css">
<link rel="stylesheet" href="/static/v3/share3.css">
<link rel="stylesheet" href="/static/v2/renter.css"><style>{share.PAGE_CSS}{SENT_CSS}</style>
<link rel="stylesheet" href="/static/v3/wide-share.css"></head>
<body>{body}</body></html>"""
    return html_page, 200


def _reply(state, lang):
    from webapp import share
    return share._status_reply(state, lang)


def handle_track_status(data, client_ip=None):
    """POST /lich/status {code}: 200 state, 404 no such booking, 410 its page closed."""
    from db import share_notify
    code = (data or {}).get("code") if isinstance(data, dict) else None
    # no rate limit, like /s/<token>/booking-status: the code is 256 random bits (db.share._booking_code)
    found = share_notify.track_status(code)
    lang = page_lang(found.get("lang") or "vi")
    if found["state"] == "not_found":
        return {"error": "not_found", "message": share_text.text(lang, "r_bk_not_found")}, 404
    if found["state"] == "expired":
        return {"error": "expired"}, 410
    found.pop("lang", None)
    return _reply(found, lang), 200


def handle_track_cancel(data, client_ip=None):
    """POST /lich/cancel {code}: the /s/ cancel by code for the whole visit; same rules (db.share.cancel_booking_by_code)."""
    from db import share_notify
    code = (data or {}).get("code") if isinstance(data, dict) else None
    row = share_notify._row_by_code(code) if isinstance(code, str) else None
    lang = page_lang((row or {}).get("consent_lang") or "vi")
    result = share_notify.track_cancel(code)
    if result.get("error") == "not_found":
        return handle_track_status(data, client_ip)
    if result.get("error"):
        return {"error": result["error"], "message": share_text.text(lang, "r_bk_cancel_too_late")}, 409
    return handle_track_status(data, client_ip)
