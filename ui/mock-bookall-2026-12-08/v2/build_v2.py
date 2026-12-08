import re, os, sys
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); PAR=os.path.dirname(HERE)
import json
LANG=sys.argv[1] if len(sys.argv)>1 else 'vi'
h=open(os.path.join(PAR,'_real_vi.html' if LANG=='vi' else '_real.html'),encoding='utf-8').read()
h=re.sub(r'<script.*?</script>','',h,flags=re.S)
h=h.replace('<head>','<head><base href="https://staging.truenest.vn/">',1)
OUT=HERE if LANG=='vi' else os.path.join(HERE,'en'); os.makedirs(OUT,exist_ok=True)
M=os.path.join(HERE,'m_%s.html'%LANG); open(M,'w',encoding='utf-8').write(h)
TT={'vi':dict(add='＋ Thêm vào danh sách xem',added='✓ Đã trong danh sách xem · Bỏ',chip='✓ Trong danh sách xem',
 e_t='Đặt lịch xem',e_s='Chưa có căn nào trong danh sách xem. Mở một căn rồi bấm “Thêm vào danh sách xem”, hoặc chọn ngay ở bước sau. Một buổi xem được tối đa 5 căn.',e_b='Chọn căn để đặt lịch →',
 s_t='Đặt lịch xem · 2 căn đã chọn',s_s='Chọn ngày và buổi một lần cho cả 2 căn. Tối đa 5 căn một buổi xem.',s_b='Đặt xem 2 căn đã chọn →',
 d_add='Thêm các căn bạn thích, rồi đặt một buổi xem cho tất cả từ trang danh sách.',d_in='Căn này đang trong danh sách xem của bạn (2 căn). Quay lại danh sách để chọn ngày và gửi.',
 r_b='Căn này đã cho thuê nên không thêm vào danh sách xem được.',r_s=' Môi giới có thể giới thiệu căn khác phù hợp cho bạn.',
 c_h='Xác nhận đặt lịch xem',c_sub='Một ngày và một buổi cho cả các căn dưới đây',c_card='Các căn sẽ xem (2/5)',c_hint='Bỏ tích căn nào bạn không muốn xem trong buổi này.',gone='Đã cho thuê, không đặt được',
 c_day='Ngày và buổi xem',c_vn='Giờ Việt Nam',back='‹ Danh sách',submit='Gửi yêu cầu cho 2 căn →',phone='0905 123 456',
 phn='Số điện thoại chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem (hoặc ngay nếu bạn đã là khách của môi giới đó).',
 sent_h='Đã gửi yêu cầu cho 2 căn',sent_d='Ngày mai · Sáng, từ 09:00',sent_p='Môi giới sẽ liên hệ chốt giờ cụ thể cho cả 2 căn. Chưa có lịch nào được giữ cho tới lúc đó.',sent_n='Bạn có thể quay lại trang này bất cứ lúc nào để xem môi giới đã xác nhận lịch chưa.',sent_b='Về danh sách',
 p_t='Yêu cầu xem 2 căn',p_c='Đang chờ môi giới xác nhận',p_l='Ngày mai 09/12 · Sáng, từ 09:00 · gửi lúc 09:12',p_n='Môi giới sẽ chốt giờ cụ thể cho cả 2 căn. Bạn có thể quay lại trang này bất cứ lúc nào để xem lịch.',p_b='Huỷ yêu cầu',
 k_t='Đã hẹn xem 2 căn',k_c='Đã hẹn',k_l='Ngày mai 09/12 · 09:30',k_h='Sea Breeze Tower, rồi Căn hộ Sơn Trà',k_agent='Môi giới Kevin Do đã xác nhận',k_b='Huỷ lịch xem',
 l_t='Môi giới chưa xác nhận',l_c='Chờ trên 2 giờ',l_p='Môi giới chưa xác nhận lịch xem 2 căn của bạn. Hãy liên hệ trực tiếp để chốt giờ:',l_call='Gọi',l_zalo='Zalo',l_tg='Telegram',l_n='Yêu cầu của bạn vẫn còn hiệu lực. Nếu môi giới xác nhận, lịch sẽ hiện ở đầu trang này.',
 pl_w='Chờ xác nhận',pl_y='Xem được',pl_n='Không xem được',k2_t='Đã hẹn xem · 2 trong 3 căn xem được',k2_n='Căn không xem được: chủ nhà chưa cho xem. Môi giới có thể gợi ý căn khác phù hợp.',k3_t='Đã hẹn xem · giờ hẹn giữ nguyên',k3_n='Căn mới thêm đang chờ môi giới xác nhận với chủ nhà. Giờ hẹn các căn đã xem được không đổi.',
 v_list='Danh sách',v_grid='Lưới',v_cnt='3 căn'),
'en':dict(add='＋ Add to viewing list',added='✓ In viewing list · Remove',chip='✓ In viewing list',
 e_t='Book a viewing',e_s='No homes in your viewing list yet. Open a home and tap “Add to viewing list”, or pick them in the next step. Up to 5 homes per viewing.',e_b='Choose homes to book →',
 s_t='Book a viewing · 2 homes selected',s_s='Pick one day and part of day for all 2 homes. Up to 5 homes per viewing.',s_b='Book 2 selected homes →',
 d_add='Add the homes you like, then book one viewing for all of them from the list.',d_in='This home is in your viewing list (2 homes). Go back to the list to pick a day and send.',
 r_b='This home is already rented, so it cannot be added to your viewing list.',r_s=' The agent can suggest another suitable home.',
 c_h='Confirm your viewing request',c_sub='One day and one part of day for all homes below',c_card='Homes to view (2/5)',c_hint='Untick any home you do not want to see on this visit.',gone='Rented, cannot be booked',
 c_day='Day and part of day',c_vn='Vietnam time',back='‹ Listings',submit='Send request for 2 homes →',phone='0905 123 456',
 phn='Your phone number is only shown to the agent after they confirm the viewing time (or right away if you are already their client).',
 sent_h='Request sent for 2 homes',sent_d='Tomorrow · Morning, from 09:00',sent_p='The agent will contact you to set the exact time for all 2 homes. Nothing is held until then.',sent_n='You can come back to this page any time to see whether the agent has confirmed.',sent_b='Back to list',
 p_t='Viewing request for 2 homes',p_c='Waiting for the agent to confirm',p_l='Tomorrow 09/12 · Morning, from 09:00 · sent 09:12',p_n='The agent will set the exact time for both homes. You can come back to this page any time to check.',p_b='Cancel request',
 k_t='Viewing booked for 2 homes',k_c='Confirmed',k_l='Tomorrow 09/12 · 09:30',k_h='Sea Breeze Tower, then Apartment Son Tra',k_agent='Confirmed by agent Kevin Do',k_b='Cancel viewing',
 l_t='The agent has not confirmed yet',l_c='Waiting over 2 hours',l_p='The agent has not confirmed your 2-home viewing yet. Contact them directly to set a time:',l_call='Call',l_zalo='Zalo',l_tg='Telegram',l_n='Your request is still active. If the agent confirms, the booking shows at the top of this page.',
 pl_w='Awaiting confirmation',pl_y='Can view',pl_n='Cannot view',k2_t='Booked · 2 of 3 homes can be viewed',k2_n='Cannot view: the owner is not available. The agent can suggest another suitable home.',k3_t='Booked · time unchanged',k3_n='The newly added home is waiting for the agent to confirm with the owner. The time for the confirmed homes does not change.',
 v_list='List',v_grid='Grid',v_cnt='3 homes')}
T=TT[LANG]

CSS='''
.bk2-t{font:var(--t-h2);margin:0 0 4px}
.bk2-sub{font:var(--t-meta);color:var(--c-muted);margin:0 0 10px}
.bk2-li{display:flex;gap:10px;align-items:center;padding:8px 0;border-top:1px solid var(--c-border)}
.bk2-li:first-of-type{border-top:0}
.bk2-li input{flex:0 0 22px;width:22px;height:22px;margin:0;accent-color:var(--c-primary)}
.bk2-li img{width:48px;height:48px;border-radius:10px;object-fit:cover;flex:0 0 48px}
.bk2-li .t{flex:1;min-width:0;font:var(--t-card)}
.bk2-li .t small{display:block;font:var(--t-meta);color:var(--c-muted)}
.bk2-li .t .why{color:var(--st-rented-fg);font-weight:600}
.bk2-li.gone{opacity:.6}
.bk2-li.gone .t b{text-decoration:line-through;font-weight:600}
.bk2-gap{margin-top:12px}
.bk2-stat{border:1px solid var(--c-border)}
.bk2-stat .row{display:flex;gap:8px;align-items:center;justify-content:space-between;margin-bottom:6px}
.bk2-late{border:2px solid var(--c-primary);background:var(--st-rented-bg)}
.bk2-late .btn{margin-top:8px}
.bk2-stack{display:flex;flex-direction:column;gap:8px;margin-top:10px}
.bk2-stack .btn{margin:0;text-decoration:none;text-align:center}
.bk2-dis{opacity:.5;cursor:not-allowed}
.bk2-row-chip{margin-top:4px;align-self:flex-start}
.bk2-sentbox{text-align:center;padding:8px 0}
.bk2-sentbox .sent__ic{margin:0 auto 10px}
'''

GRIDCSS='''
.bk2-bar{display:flex;align-items:center;justify-content:space-between;margin:12px 12px 0}
.bk2-bar .cnt{font:var(--t-meta);color:var(--c-muted)}
.bk2-bar .seg{display:flex;gap:6px}



.bk2-grid{display:grid!important;grid-template-columns:1fr 1fr!important;gap:10px!important;margin:10px 0 0!important;padding:0 12px!important;box-sizing:border-box}
.bk2-grid .s2-lrow{flex-direction:column;margin:0!important;width:auto!important;min-width:0;align-self:start;padding:0;gap:0;position:relative;overflow:hidden}
.bk2-grid .s2-lrow .lrow__img{display:block;width:100%!important;height:auto!important;max-width:none!important;aspect-ratio:1/1}
.bk2-grid .price small{display:block}
.bk2-grid .price--m{font-size:inherit}
.bk2-grid .lrow__img img{width:100%;height:100%;object-fit:cover;border-radius:0}
.bk2-grid .s2-lrow__bd{padding:10px}
.bk2-grid .s2-lrow__l,.bk2-grid .s2-lrow__d{display:none}
.bk2-grid .s2-lrow__bd>.chip--open{display:none}
.bk2-grid .price{font-size:18px}
.bk2-bm{position:absolute;right:6px;top:6px;width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:var(--c-surface);color:var(--c-text);border:1px solid var(--c-border);padding:0;z-index:2}
.bk2-bm svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.bk2-bm.on{background:var(--c-primary);color:var(--c-on-primary);border-color:transparent}
.bk2-bm.on svg{fill:currentColor}
.lrow__img{position:relative}
.bk2-hero,[data-renter] .bk2-hero{background:var(--c-primary)!important;color:var(--c-on-primary)!important}
.bk2-hero .k{font:600 13px/18px var(--f-body);opacity:.9;margin:0}
.bk2-hero .d{font:700 30px/34px var(--f-num);letter-spacing:-.5px;margin:4px 0 2px;font-variant-numeric:tabular-nums}
.bk2-hero .m{font:600 15px/20px var(--f-body);margin:0}
.bk2-hero .n{font:400 13px/18px var(--f-body);opacity:.92;margin:8px 0 0}
.bk2-inner{background:var(--c-surface);color:var(--c-text);border-radius:12px;padding:2px 10px;margin-top:10px}
.bk2-inner .bk2-li{padding:8px 0}
.bk2-inner .bk2-li img{width:40px;height:40px;flex:0 0 40px}
.bk2-inner .chip{font-size:12px;white-space:nowrap}
.bk2-hero .btn{background:var(--c-surface);color:var(--c-accent-text);margin-top:10px}
.bk2-short .bk2-row2{display:flex;gap:8px;margin-top:10px}
.bk2-short .bk2-row2 .btn{flex:1;min-height:40px;padding:0 8px;font-size:14px;text-decoration:none;text-align:center;display:flex;align-items:center;justify-content:center}
'''
JS='''
window.$$=(s,r)=>[...(r||document).querySelectorAll(s)];
window.$1=(s,r)=>(r||document).querySelector(s);
window.go=(id)=>{$$('.view').forEach(v=>v.hidden=(v.id!==id));window.scrollTo(0,0)};
window.rows=()=>$$('#v-list .s2-lrow');
window.info=()=>rows().map(r=>({img:$1('img',r).src,name:$1('.s2-lrow__n',r).textContent,price:$1('.price',r).textContent.replace('VND','').replace('/ month','').replace('/ tháng','').trim(),rented:r.dataset.rented==='1'}));
window.li=(x,mode)=>{
  const c=mode==='gone'?'<input type="checkbox" disabled>':('<input type="checkbox"'+(mode==='chk'?' checked':'')+'>');
  return '<label class="bk2-li '+(mode==='gone'?'gone':'')+'">'+c+'<img src="'+x.img+'"><span class="t"><b>'+x.name+'</b><small>'+x.price+'</small>'+(mode==='gone'?'<span class="why">'+T.gone+'</span>':'')+'</span></label>';};
window.mark=(idx)=>{rows().forEach((r,i)=>{ if(r.dataset.rented==='1')return; const on=idx.includes(i);const c=document.createElement('button');c.type='button';c.className='bk2-bm'+(on?' on':'');c.setAttribute('aria-label',on?T.added:T.add);c.setAttribute('aria-pressed',on);
  c.innerHTML='<svg viewBox="0 0 24 24"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4.5L5 21V4a1 1 0 0 1 1-1z"/></svg>';$1('.lrow__img',r).appendChild(c);});};
window.blockHTML=(n)=>{
  if(n===0) return '<h2 class="bk2-t">'+T.e_t+'</h2><p class="bk2-sub">'+T.e_s+'</p><button type="button" class="btn btn--block">'+T.e_b+'</button>';
  return '<h2 class="bk2-t">'+T.s_t+'</h2><p class="bk2-sub">'+T.s_s+'</p><button type="button" class="btn btn--block">'+T.s_b+'</button>';};
window.addBlock=(html,cls)=>{
  const host=$1('#v-list');const s=document.createElement('section');s.className='card-b card-pad '+(cls||'');s.innerHTML=html;
  $1('.cmpbtn',host).after(s);host.style.paddingBottom='40px';return s;};
window.statCard=(cls,inner)=>{const s=document.createElement('section');s.className='card-b card-pad '+cls;s.innerHTML=inner;$1('.s2-mb').after(s);return s;};
window.removeBook=()=>{$$('[id^=book-]').forEach(e=>e.remove());};
window.toolbar=(grid)=>{const rw=$1('#v-list .s2-rows');const b=document.createElement('div');b.className='bk2-bar';
  b.innerHTML='<span class="cnt">'+T.v_cnt+'</span><span class="seg"><button type="button" class="chip'+(grid?'':' chip--sel')+'">'+T.v_list+'</button><button type="button" class="chip'+(grid?' chip--sel':'')+'">'+T.v_grid+'</button></span>';
  rw.before(b); if(grid){rw.classList.add('bk2-grid');}};
window.hrow=(img,name,cls,txt)=>'<div class="bk2-li"><img src="'+img+'"><span class="t"><b>'+name+'</b></span><span class="chip '+cls+'">'+txt+'</span></div>';
window.extra=()=>({img:$$('#v-can-1 .gal img')[1].src,name:T.lang==='vi'?'Studio Ocean View':'Ocean View Studio'});
window.single=()=>{go("v-can-1");$1("#v-can-1 .backbar").hidden=true;};
'''
def run():
  with sync_playwright() as p:
    b=p.chromium.launch()
    def page():
        pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
        pg.goto('file:///'+M.replace('\\','/'),wait_until='networkidle')
        pg.add_style_tag(content=CSS+GRIDCSS); pg.evaluate('(t)=>{window.T=t}',dict(T,lang=LANG)); pg.evaluate(JS+';0'); pg.wait_for_timeout(400); return pg
    def sp(pg,name): pg.wait_for_timeout(200); pg.screenshot(path=os.path.join(OUT,name+'.png'))
    def bottom(pg): pg.evaluate('()=>{window.scrollTo(0,document.body.scrollHeight)}')
    only=sys.argv[2].split(',') if len(sys.argv)>2 else None
    def want(n): return only is None or n in only
    if want('01'):
        pg=page(); pg.evaluate('()=>{mark([]);addBlock(blockHTML(0));}'); sp(pg,'01-list-empty'); bottom(pg); sp(pg,'01b-list-empty-block'); pg.close()
    if want('02'):
      for nm,st in (('02-detail-add',0),('03-detail-added',1)):
        pg=page(); pg.evaluate('''(st)=>{removeBook();go("v-can-1");const art=$1("#v-can-1 .s2-d");const c=document.createElement("section");c.className="card-b card-pad";c.style.marginTop="12px";c.id="pick-1";
          c.innerHTML=st?'<button type="button" class="btn btn--sub btn--block">'+T.added+'</button><p class="meta" style="margin-top:8px">'+T.d_in+'</p>':'<button type="button" class="btn btn--block">'+T.add+'</button><p class="meta" style="margin-top:8px">'+T.d_add+'</p>';art.after(c);}''',st)
        sp(pg,nm); pg.close()
    if want('04'):
        pg=page(); pg.evaluate('''()=>{removeBook();go("v-can-2");const art=$1("#v-can-2 .s2-d");const c=document.createElement("section");c.className="card-b card-pad";c.style.marginTop="12px";
          c.innerHTML='<button type="button" class="btn btn--block bk2-dis" disabled aria-disabled="true">'+T.add+'</button><p class="meta" style="margin-top:8px"><b>'+T.r_b+'</b>'+T.r_s+'</p>';art.after(c);
          const o=$1("#v-can-2 .detail-actions>.detail-segment.card-pad");if(o)o.remove();}''')
        sp(pg,'04-detail-rented'); pg.close()
    if want('05'):
        pg=page(); pg.evaluate('()=>{mark([0,2]);addBlock(blockHTML(2));}'); sp(pg,'05-list-selected'); bottom(pg); sp(pg,'05b-list-selected-block'); pg.close()
    def confirm(pg,sent=False):
        pg.evaluate('''(sent)=>{
          const I=info(); const form=$1("#book-1 form").cloneNode(true);
          const top=$1("#v-list header").cloneNode(true);
          const v=document.createElement("div");v.className="view";v.id="v-bk";v.appendChild(top);
          const bar=document.createElement("div");bar.className="backbar";bar.innerHTML='<button type="button">'+T.back+'</button><span></span>';v.appendChild(bar);
          const hd=document.createElement("div");hd.className="s2-mh";hd.innerHTML='<h1>'+T.c_h+'</h1><p class="s2-mh__sub">'+T.c_sub+'</p>';v.appendChild(hd);
          const homes=document.createElement("section");homes.className="card-b card-pad";
          homes.innerHTML='<h2 class="bk2-t">'+T.c_card+'</h2><p class="bk2-sub">'+T.c_hint+'</p>'+li(I[0],"chk")+li(I[2],"chk")+li(I[1],"gone");
          v.appendChild(homes);
          const fc=document.createElement("section");fc.className="card-b card-pad";fc.appendChild(form);v.appendChild(fc);
          const sh=document.createElement("div");sh.className="sec__h";sh.innerHTML="<span>"+T.c_day+"</span><small>"+T.c_vn+"</small>";form.querySelector("[data-fields]").prepend(sh);
          form.querySelector("input[name=phone]").value=T.phone;
          const z=form.querySelector('[data-channel=zalo]');z.classList.add("chip--sel");z.setAttribute("aria-checked","true");
          form.querySelector("input[name=consent]").checked=true;
          const slot=form.querySelector('.slots:not([hidden]) .slot[data-band=morning]');slot.classList.add("slot--sel");slot.setAttribute("aria-pressed","true");
          form.querySelector("button[type=submit]").textContent=T.submit;
          form.querySelector("[data-phone-note]").textContent=T.phn;
          $$("#v-list,#v-can-1,#v-can-2,#v-can-3").forEach(e=>e.hidden=true);
          $1("main").appendChild(v);v.style.paddingBottom="40px";window.scrollTo(0,0);
          if(sent){
            form.querySelector("[data-fields]").hidden=true;homes.hidden=true;hd.hidden=true;
            const s=form.querySelector("[data-state=sent]");s.hidden=false;
            const ok=(x)=>li(x,"off").replace('<input type="checkbox">','<span class="ok">✓</span>');
            s.innerHTML='<div class="bk2-sentbox"><div class="sent__ic"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5 9-10"/></svg></div><h2>'+T.sent_h+'</h2><p class="sent__sum">'+T.sent_d+'</p></div>'+ok(I[0])+ok(I[2])+'<p style="margin-top:12px">'+T.sent_p+'</p><p class="meta">'+T.sent_n+'</p><button type="button" class="btn btn--sub btn--block" style="margin-top:10px">'+T.sent_b+'</button>';
          }
        }''',sent)
    if want('06'):
        pg=page(); confirm(pg); sp(pg,'06-confirm')
        pg.evaluate('()=>{window.scrollTo(0,640)}'); sp(pg,'06b-confirm-contact'); bottom(pg); sp(pg,'06c-confirm-submit'); pg.close()
    if want('07'):
        pg=page(); confirm(pg,True); sp(pg,'07-sent'); pg.close()
    if want('08'):
        pg=page(); pg.evaluate('()=>{single();document.querySelector("#book-1").scrollIntoView({block:"start"});window.scrollBy(0,-12)}'); sp(pg,'08-single-link'); pg.close()
    if want('09'):
        pg=page(); pg.evaluate('''()=>{mark([0,2]);const I=info();statCard("bk2-stat",'<div class="row"><b class="bk2-t" style="margin:0">'+T.p_t+'</b></div><p class="bk2-sub" style="margin:0 0 6px">'+T.p_l+'</p>'+hrow(I[0].img,I[0].name,"",T.pl_w)+hrow(I[2].img,I[2].name,"",T.pl_w)+'<p class="meta" style="margin-top:8px">'+T.p_n+'</p><button type="button" class="btn btn--sub btn--block" style="margin-top:10px">'+T.p_b+'</button>');}''')
        sp(pg,'09-list-pending'); pg.close()
    HERO='''()=>{mark([0,2]);const I=info();const E=extra();const mode=%s;
      const rows=mode===2?hrow(I[0].img,I[0].name,"chip--open",T.pl_y)+hrow(I[2].img,I[2].name,"chip--open",T.pl_y)+hrow(E.img,E.name,"chip--rented",T.pl_n):hrow(I[0].img,I[0].name,"chip--open",T.pl_y)+hrow(I[2].img,I[2].name,"chip--open",T.pl_y)+hrow(E.img,E.name,"",T.pl_w);
      statCard("bk2-hero",'<p class="k">'+(mode===2?T.k2_t:T.k3_t)+'</p><p class="d">'+T.k_l+'</p><p class="m">'+T.k_agent+'</p><div class="bk2-inner">'+rows+'</div><p class="n">'+(mode===2?T.k2_n:T.k3_n)+'</p><button type="button" class="btn btn--block">'+T.k_b+'</button>');}'''
    if want('10'):
        pg=page(); pg.evaluate(HERO%'2'); sp(pg,'10-list-confirmed'); pg.close()
    if want('10b'):
        pg=page(); pg.evaluate(HERO%'3'); sp(pg,'10b-list-confirmed-added'); pg.close()
    if want('11'):
        pg=page(); pg.evaluate('''()=>{mark([0,2]);statCard("bk2-late bk2-short",'<b class="bk2-t" style="margin:0">'+T.l_t+'</b><p style="margin:4px 0 0">'+T.l_p+'</p><div class="bk2-row2"><a class="btn">'+T.l_call+'</a><a class="btn btn--sub">'+T.l_zalo+'</a><a class="btn btn--sub">'+T.l_tg+'</a></div>');}''')
        sp(pg,'11-list-late'); pg.close()
    if want('12'):
        pg=page(); pg.evaluate('()=>{toolbar(true);mark([]);addBlock(blockHTML(0));}'); sp(pg,'12-grid-empty'); bottom(pg); sp(pg,'12b-grid-empty-block'); pg.close()
        pg=page(); pg.evaluate('()=>{toolbar(true);mark([0,2]);addBlock(blockHTML(2));}'); sp(pg,'13-grid-selected'); bottom(pg); sp(pg,'13b-grid-selected-block'); pg.close()
    b.close()
run()
