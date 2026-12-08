import re, os
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__))
h=open(os.path.join(HERE,'_real_vi.html'),encoding='utf-8').read()
h=re.sub(r'<script.*?</script>','',h,flags=re.S)
h=h.replace('<head>','<head><base href="https://staging.truenest.vn/">',1)
M=os.path.join(HERE,'m_vi.html'); open(M,'w',encoding='utf-8').write(h)

CSS='''
.sq-t{font:var(--t-h2);margin:0 0 4px}
.sq-sub{font:var(--t-meta);color:var(--c-muted);margin:0 0 10px}
.sq-chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}
.sq-ans{border:1px solid var(--c-border);border-radius:12px;padding:10px 12px;margin:0 0 12px;background:var(--c-surface)}
.sq-ans .k{font:600 13px/18px var(--f-body);color:var(--c-muted);margin:0}
.sq-ans .v{font:600 16px/22px var(--f-body);margin:2px 0 0}
.sq-ans .btn{margin-top:10px}
.sq-cnt{font:var(--t-meta);color:var(--c-muted);text-align:right;margin:-4px 0 8px}
.sq-ok{border-radius:12px;padding:10px 12px;margin:0 0 12px;background:var(--st-open-bg,#e6f2e6);font:var(--t-meta)}
.sq-q{border-top:1px solid var(--c-border);padding:10px 0}
.sq-q:first-of-type{border-top:0}
.sq-q .row{display:flex;gap:8px;justify-content:space-between;align-items:flex-start}
.sq-q .q{font:600 15px/21px var(--f-body);margin:0}
.sq-q .a{margin:8px 0 0;padding:8px 10px;border-radius:10px;background:var(--c-surface);border:1px solid var(--c-border)}
.sq-q .a .k{font:600 12px/16px var(--f-body);color:var(--c-muted);margin:0}
.sq-q .a .v{font:400 15px/21px var(--f-body);margin:2px 0 0}
.sq-q .w{font:var(--t-meta);color:var(--c-muted);margin:6px 0 0}
.sq-q .when{font:var(--t-meta);color:var(--c-muted);margin:2px 0 0}
.sq-dis{opacity:.5}
.sq-gap{margin-top:12px}
.sq-sub{margin-bottom:12px!important}
.sq-chips .chip{min-height:36px;padding:0 12px;font-size:14px}
'''
QS=['Cọc mấy tháng?','Thuê tối thiểu bao lâu?','Điện, nước tính thế nào?','Giá đã gồm phí quản lý chưa?','Nuôi thú cưng được không?','Khi nào vào ở được?']
JS='''
window.$1=(s,r)=>(r||document).querySelector(s);
window.$$=(s,r)=>[...(r||document).querySelectorAll(s)];
window.go=(id)=>{$$('.view').forEach(v=>v.hidden=(v.id!==id));window.scrollTo(0,0)};
const QS=%s;
window.chips=(sel)=>'<div class="sq-chips">'+QS.map((q,i)=>'<button type="button" class="chip'+(i===sel?' chip--sel':'')+'" aria-pressed="'+(i===sel)+'">'+q+'</button>').join('')+'</div>';
window.field=(val,err,max)=>'<label class="field"><textarea rows="3" maxlength="300" placeholder="Gõ câu hỏi của bạn (tối đa 300 ký tự)">'+(val||'')+'</textarea>'+(err?'<small class="field-error" style="display:block">'+err+'</small>':'')+'</label>'+(val?'<p class="sq-cnt">'+val.length+'/300</p>':'');
window.sendBtn=(on)=>'<button type="button" class="btn btn--block'+(on?'':' sq-dis')+'"'+(on?'':' disabled aria-disabled="true"')+'>Gửi câu hỏi</button>';
window.item=(q,when,state,ans)=>{
  const chip=(state==='w'||state==='w2')?'<span class="chip chip--rented">Đang chờ trả lời</span>':'<span class="chip chip--open">Đã trả lời</span>';
  return '<div class="sq-q"><div class="row"><p class="q">«'+q+'»</p>'+chip+'</div><p class="when">'+when+'</p>'+(ans?'<div class="a"><p class="k">Môi giới trả lời:</p><p class="v">'+ans+'</p></div>':'')+(state==='w2'?'<p class="w">Môi giới chưa trả lời. Bạn có thể thêm căn này vào danh sách xem và đặt lịch để hỏi trực tiếp.</p>':'')+'</div>';};
window.list=(inner)=>'<h3 class="sq-t" style="font-size:15px;margin:14px 0 2px">Câu hỏi của bạn</h3>'+inner;
window.addAsk=(html)=>{go('v-can-1');$1('#v-can-1 .s2-mb')&&0;
  const old=$1('#v-can-1 .detail-actions');const s=document.createElement('section');s.className='card-b card-pad';s.id='ask-1';
  s.innerHTML='<h2 class="sq-t">Hỏi thêm về căn</h2>'+html;old.before(s);
  const pick=document.createElement('section');pick.className='card-b card-pad';pick.style.marginTop='12px';
  pick.innerHTML='<button type="button" class="btn btn--block">＋ Thêm vào danh sách xem</button><p class="meta" style="margin-top:8px">Thêm các căn bạn thích, rồi đặt một buổi xem cho tất cả từ trang danh sách.</p>';
  $1('#v-can-1 .s2-d').after(pick);
  const r=s.getBoundingClientRect();window.scrollTo(0,window.scrollY+r.top-70);};
''' % repr(QS).replace("'",'"')
SUB='<p class="sq-sub">Chọn câu hỏi hoặc tự gõ. Câu nào tin đăng đã có, bạn thấy câu trả lời ngay.</p>'
def run():
  with sync_playwright() as p:
    b=p.chromium.launch()
    def page():
        pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
        pg.goto('file:///'+M.replace('\\','/'),wait_until='networkidle')
        pg.add_style_tag(content=CSS); pg.evaluate(JS+';0'); pg.wait_for_timeout(300); return pg
    def shot(pg,name): pg.wait_for_timeout(200); pg.screenshot(path=os.path.join(HERE,name+'.png'))
    def scr(name,html,top=False):
        pg=page(); pg.evaluate('(h)=>addAsk(h)',html)
        if top: pg.evaluate('()=>window.scrollTo(0,0)')
        shot(pg,name); pg.close()
    # 01a: top of detail (add button position) and 01b: ask block idle
    pg=page(); pg.evaluate('()=>{addAsk(SUBX+chips(-1)+field("")+sendBtn(false));window.scrollTo(0,0)}'.replace('SUBX',repr(SUB))); shot(pg,'01a-detail-top'); pg.close()
    pg=page(); pg.evaluate('()=>addAsk(%r+chips(-1)+field("")+sendBtn(false))'%SUB); shot(pg,'01b-detail-ask-block'); pg.close()
    # 02 quick answer
    pg=page(); pg.evaluate('()=>addAsk(%r+chips(0)+\'<div class="sq-ans"><p class="k">Theo tin đăng:</p><p class="v">Cọc 2 tháng</p><button type="button" class="btn btn--sub btn--block">Vẫn hỏi môi giới</button></div>\'+field("")+sendBtn(false))'%SUB); shot(pg,'02-quick-answer'); pg.close()
    # 03 typing
    pg=page(); pg.evaluate('()=>addAsk(%r+chips(-1)+field("Căn này có chỗ để xe máy trong nhà không?")+sendBtn(true))'%SUB); shot(pg,'03-typing'); pg.close()
    # 04 sent
    pg=page(); pg.evaluate('()=>addAsk(\'<p class="sq-ok">Đã gửi. Môi giới trả lời thì câu trả lời hiện ở trang này. Bạn quay lại link này bất cứ lúc nào để xem.</p>\'+list(item("Căn này có chỗ để xe máy trong nhà không?","Hôm nay 09:12","w"))+\'<div class="sq-gap"></div>\'+%r+chips(-1)+field("")+sendBtn(false))'%SUB); shot(pg,'04-sent-waiting'); pg.close()
    # 05 reopen
    pg=page(); pg.evaluate('()=>addAsk(list(item("Căn này có chỗ để xe máy trong nhà không?","Hôm qua 09:12","a","Có, nhà có chỗ để xe máy tầng trệt, miễn phí.")+item("Nuôi thú cưng được không?","Hôm nay 07:40","w2"))+\'<div class="sq-gap"></div>\'+%r+chips(-1)+field("")+sendBtn(false))'%SUB); shot(pg,'05-reopen-answer'); pg.close()
    # 07 error
    pg=page(); pg.evaluate('()=>addAsk(%r+chips(-1)+field("Gọi mình số 0905 123 456 nhé","Câu hỏi có số điện thoại, tài khoản hoặc đường link nên chưa gửi được. Bạn bỏ phần đó rồi gửi lại nhé.")+sendBtn(true))'%SUB); shot(pg,'07-error-contact'); pg.close()
    b.close()
run()
