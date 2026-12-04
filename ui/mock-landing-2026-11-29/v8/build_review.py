"""Trang duyet cau chu (Copy Polish 03/12): TrueNest-copy-review.html, mot tep doc lap, khong CDN, khong backend.
Du lieu = copy_items.ITEMS (cung nguon voi apply_copy.py va bao cao), nen trang duyet, ban sua nguon va bao cao luon khop.
Chay (o thu muc v8): python build_review.py"""
import html
import json
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
V8 = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(V8))
from copy_items import ITEMS, TABS, PRIO, STATUS  # noqa: E402

for it in ITEMS:
    assert it['tab'] in TABS and it['prio'] in PRIO and it['status'] in STATUS, it['id']
ids = [it['id'] for it in ITEMS]
assert len(ids) == len(set(ids)), 'trung ID'

SHOW = [{k: (v.replace("\\'", "'") if isinstance(v, str) else [a.replace("\\'", "'") for a in v] if k == 'alts' else v)
         for k, v in it.items() if k != 'src'} for it in ITEMS]   # bo dau thoat Python khi hien
DATA = json.dumps({'items': SHOW, 'tabs': TABS, 'prio': PRIO, 'status': STATUS}, ensure_ascii=False)
DATA = DATA.replace('</', '<\\/')

CSS = r"""
:root{--bg:#faf7f2;--card:#fff;--ink:#1f1b16;--mute:#6b6257;--line:#e6dfd4;--acc:#b8572f;--acc2:#f3e3d9;
--ok:#2f7d4f;--okb:#e1f1e6;--warn:#9a6a00;--warnb:#fbf0d4;--bad:#b3261e;--badb:#fbe3e1;--blu:#2a5d9f;--blub:#e1ebf7;
--old:#fbe9e7;--new:#e8f4ea;--mono:ui-monospace,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#1b1916;--card:#25221e;--ink:#efe9e0;--mute:#a99f92;--line:#3a352f;
--acc:#e08a5f;--acc2:#3b2a21;--ok:#7cc79a;--okb:#1f3327;--warn:#e3b75a;--warnb:#3a3020;--bad:#f08a80;--badb:#3d2422;
--blu:#8db4e8;--blub:#1f2b3b;--old:#3a2724;--new:#1f3326}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 18px}
h1{font-size:18px;margin:0 0 4px}.sub{color:var(--mute);font-size:13px;margin:0}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.tabs button,.bar button,.bar select,.bar label.btn{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--card);
color:var(--ink);border-radius:999px;padding:5px 12px;cursor:pointer}
.tabs button[aria-selected=true]{background:var(--acc);border-color:var(--acc);color:#fff}
.tabs .n{opacity:.7;margin-left:4px}
.prog{flex:1;min-width:180px;height:8px;background:var(--line);border-radius:4px;overflow:hidden}
.prog i{display:block;height:100%;background:var(--ok);width:0}
.ptxt{font-size:13px;color:var(--mute)}
main{max-width:1100px;margin:0 auto;padding:16px 18px 80px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:0 0 14px}
.card.dec-approve{border-left:5px solid var(--ok)}.card.dec-keep{border-left:5px solid var(--blu)}
.card.dec-edit{border-left:5px solid var(--warn)}.card.dec-review{border-left:5px solid var(--bad)}
.hd{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:8px}
.id{font-family:var(--mono);font-size:12px;color:var(--mute)}
.b{font-size:11px;font-weight:600;border-radius:6px;padding:2px 7px}
.P0{background:var(--badb);color:var(--bad)}.P1{background:var(--warnb);color:var(--warn)}.P2{background:var(--blub);color:var(--blu)}
.KEEP{background:var(--okb);color:var(--ok)}.NEEDS_OWNER_DECISION{background:var(--acc2);color:var(--acc)}
.LEGAL_REVIEW_REQUIRED{background:var(--badb);color:var(--bad);outline:1px solid var(--bad)}
.st{background:var(--line);color:var(--ink)}
.sec{font-weight:600;font-size:14px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
@media (max-width:760px){.grid{grid-template-columns:1fr}}
.col h4{margin:0 0 4px;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute)}
.txt{border-radius:8px;padding:8px 10px;white-space:pre-wrap;word-break:break-word}
.old .txt{background:var(--old)}.new .txt{background:var(--new)}
.en{font-size:13px;color:var(--mute);margin-top:6px;padding-top:6px;border-top:1px dashed var(--line)}
.en b{font-weight:600;color:var(--ink)}
textarea{width:100%;min-height:70px;font:inherit;border:1px solid var(--acc);border-radius:8px;padding:8px;background:var(--card);color:var(--ink)}
.why{margin:10px 0 0;font-size:14px}.ev{font-family:var(--mono);font-size:12px;color:var(--mute);margin-top:4px;word-break:break-all}
.alts{margin-top:10px;font-size:14px}.alts label{display:block;padding:4px 0;cursor:pointer}
.acts{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
.acts button{font:inherit;font-size:13px;border-radius:8px;padding:6px 12px;cursor:pointer;border:1px solid var(--line);background:var(--card);color:var(--ink)}
.acts button.on[data-d=approve]{background:var(--ok);border-color:var(--ok);color:#fff}
.acts button.on[data-d=keep]{background:var(--blu);border-color:var(--blu);color:#fff}
.acts button.on[data-d=edit]{background:var(--warn);border-color:var(--warn);color:#fff}
.acts button.on[data-d=review]{background:var(--bad);border-color:var(--bad);color:#fff}
.note{width:100%;margin-top:8px;font:inherit;font-size:13px;border:1px solid var(--line);border-radius:8px;padding:6px 8px;background:var(--card);color:var(--ink)}
.empty{color:var(--mute);text-align:center;padding:40px}
.intro{font-size:14px;color:var(--mute);margin:0 0 14px}
"""

JS = r"""
(function(){
var D=JSON.parse(document.getElementById('data').textContent), KEY='truenest-copy-review-v1';
var S=load(), cur='daisy';
var NOSTORE=false;function load(){try{return JSON.parse(localStorage.getItem(KEY))||{}}catch(e){NOSTORE=true;return {}}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){} prog();}
function st(id){return S[id]||(S[id]={})}
function esc(t){return String(t==null?'':t).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
var DEC={approve:'Duyệt',keep:'Giữ nguyên',edit:'Chỉnh sửa',review:'Cần xem lại'};
function tabs(){var h='';Object.keys(D.tabs).forEach(function(k){var n=D.items.filter(function(i){return i.tab===k}).length;
 h+='<button type="button" role="tab" aria-selected="'+(k===cur)+'" data-t="'+k+'">'+esc(D.tabs[k])+'<span class="n">'+n+'</span></button>'});
 document.getElementById('tabs').innerHTML=h;}
function card(it){var s=st(it.id),d=s.d||'';
 var alts='';if(it.alts&&it.alts.length){alts='<div class="alts"><b>Chọn phương án:</b>';
  [it.new_vi].concat(it.alts).forEach(function(a,i){alts+='<label><input type="radio" name="a-'+it.id+'" value="'+i+'"'+((s.alt||0)==i?' checked':'')+'> '+(i?'Phương án '+(i+1)+': ':'Đề xuất chính: ')+esc(a)+'</label>'});alts+='</div>';}
 var chosen=s.alt?it.alts[s.alt-1]:it.new_vi;
 var neu=d==='edit'?'<textarea data-e="'+it.id+'">'+esc(s.txt!=null?s.txt:chosen)+'</textarea>':'<div class="txt">'+esc(chosen||'(giữ nguyên)')+'</div>';
 var en='';if(it.old_en||it.new_en){en='<div class="en">EN hiện tại: '+esc(it.old_en||'—')+(it.new_en?'<br><b>EN đề xuất:</b> '+esc(it.new_en):'')+'</div>';}
 return '<div class="card'+(d?' dec-'+d:'')+'" id="c-'+it.id+'"><div class="hd"><span class="id">'+it.id+'</span>'+
  '<span class="b '+it.prio+'">'+it.prio+'</span><span class="b st">'+esc(D.status[it.status])+'</span>'+
  '<span class="sec">'+esc(it.section)+'</span></div>'+
  '<div class="grid"><div class="col old"><h4>Câu hiện tại</h4><div class="txt">'+esc(it.old_vi||'—')+'</div></div>'+
  '<div class="col new"><h4>Đề xuất</h4>'+neu+'</div></div>'+en+alts+
  '<p class="why"><b>Lý do:</b> '+esc(it.why)+'</p>'+(it.ev?'<div class="ev">Bằng chứng: '+esc(it.ev)+'</div>':'')+
  '<div class="acts">'+Object.keys(DEC).map(function(k){return '<button type="button" data-id="'+it.id+'" data-d="'+k+'"'+(d===k?' class="on"':'')+'>'+DEC[k]+'</button>'}).join('')+'</div>'+
  '<input class="note" data-n="'+it.id+'" placeholder="Ghi chú cho người sửa (tuỳ chọn)" value="'+esc(s.note||'')+'"></div>';}
function render(){tabs();var fp=document.getElementById('fp').value,fs=document.getElementById('fs').value,fd=document.getElementById('fd').value;
 var L=D.items.filter(function(i){return i.tab===cur&&(!fp||i.prio===fp)&&(!fs||i.status===fs)&&
  (!fd||(fd==='none'?!st(i.id).d:st(i.id).d===fd))});
 document.getElementById('intro').textContent=D.intro&&D.intro[cur]||'';
 document.getElementById('list').innerHTML=L.length?L.map(card).join(''):'<div class="empty">Không có mục nào khớp bộ lọc.</div>';}
function prog(){var n=D.items.length,k=D.items.filter(function(i){return S[i.id]&&S[i.id].d}).length;
 document.querySelector('.prog i').style.width=(100*k/n)+'%';document.getElementById('ptxt').textContent='Đã quyết '+k+'/'+n;}
document.addEventListener('click',function(e){var t=e.target;
 if(t.dataset.t){cur=t.dataset.t;render();scrollTo(0,0);return;}
 if(t.dataset.d&&t.dataset.id){var s=st(t.dataset.id);s.d=s.d===t.dataset.d?'':t.dataset.d;save();render();}});
document.addEventListener('change',function(e){var t=e.target;
 if(t.type==='radio'&&t.name.indexOf('a-')===0){st(t.name.slice(2)).alt=+t.value;delete st(t.name.slice(2)).txt;save();render();}
 if(t.tagName==='SELECT')render();});
document.addEventListener('input',function(e){var t=e.target;
 if(t.dataset.e){st(t.dataset.e).txt=t.value;save();}
 if(t.dataset.n){st(t.dataset.n).note=t.value;save();}});
document.getElementById('exp').onclick=function(){var out={exported:new Date().toISOString(),decisions:D.items.map(function(i){var s=S[i.id]||{};
  return {id:i.id,tab:i.tab,prio:i.prio,status:i.status,decision:s.d||null,chosen_alt:s.alt||0,
   final_vi:s.d==='keep'?i.old_vi:(s.txt!=null?s.txt:(s.alt?i.alts[s.alt-1]:i.new_vi)),note:s.note||''}})};
 var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}));
 a.download='truenest-copy-review.json';document.body.appendChild(a);a.click();a.remove();};
document.getElementById('imp').onchange=function(e){var f=e.target.files[0];if(!f)return;var r=new FileReader();
 r.onload=function(){try{var j=JSON.parse(r.result);S={};(j.decisions||[]).forEach(function(x){if(!x.id)return;var s={};
   if(x.decision)s.d=x.decision;if(x.chosen_alt)s.alt=x.chosen_alt;if(x.note)s.note=x.note;
   var it=D.items.filter(function(i){return i.id===x.id})[0];if(it&&x.decision==='edit')s.txt=x.final_vi;S[x.id]=s;});save();render();}
  catch(err){alert('Tệp JSON không đọc được: '+err.message)}};r.readAsText(f);e.target.value='';};
document.getElementById('rst').onclick=function(){if(confirm('Xoá mọi lựa chọn đã lưu trên máy này?')){S={};save();render();}};
if(NOSTORE)document.getElementById('intro').insertAdjacentHTML('beforebegin','<p class="intro" style="color:var(--bad)"><b>Trình duyệt này không cho lưu lựa chọn.</b> Bấm «Xuất JSON» trước khi đóng trang.</p>');
render();prog();})();
"""

opt = lambda d: ''.join('<option value="%s">%s</option>' % (k, html.escape(v)) for k, v in d.items())
page = ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>TrueNest · Duyệt câu chữ (03/12/2026)</title><style>' + CSS + '</style></head><body>'
        '<header><h1>TrueNest · Duyệt câu chữ ba trang</h1>'
        '<p class="sub">Landing Daisy, Landing Ember, Câu hỏi thường gặp, Điều khoản sử dụng. Lựa chọn tự lưu trên máy này; '
        'xuất JSON để gửi lại, mở JSON để khôi phục.</p>'
        '<nav class="tabs" id="tabs" role="tablist"></nav>'
        '<div class="bar"><select id="fp" aria-label="Lọc theo mức"><option value="">Mọi mức</option>' + opt(PRIO) + '</select>'
        '<select id="fs" aria-label="Lọc theo trạng thái"><option value="">Mọi trạng thái</option>' + opt(STATUS) + '</select>'
        '<select id="fd" aria-label="Lọc theo quyết định"><option value="">Mọi quyết định</option><option value="none">Chưa quyết</option>'
        '<option value="approve">Duyệt</option><option value="keep">Giữ nguyên</option><option value="edit">Chỉnh sửa</option>'
        '<option value="review">Cần xem lại</option></select>'
        '<div class="prog"><i></i></div><span class="ptxt" id="ptxt"></span>'
        '<button type="button" id="exp">Xuất JSON</button><label class="btn">Mở JSON<input type="file" id="imp" accept="application/json,.json" hidden></label>'
        '<button type="button" id="rst">Xoá lựa chọn</button></div></header>'
        '<main><p class="intro" id="intro"></p><div id="list"></div></main>'
        '<script type="application/json" id="data">' + DATA + '</script><script>' + JS + '</script></body></html>')
# intro tung tab nam trong du lieu
page = page.replace('"status": {', '"intro": ' + json.dumps(__import__('copy_items').INTRO, ensure_ascii=False) + ', "status": {', 1)
for bad in ('http://', 'https://', 'AIza', 'signature=', 'googleapis'):
    assert bad not in page.replace('https://t.me/', ''), bad
out = V8 / 'TrueNest-copy-review.html'
out.write_text(page, encoding='utf-8')
c = {}
for it in ITEMS:
    c[it['prio']] = c.get(it['prio'], 0) + 1
print(out, round(out.stat().st_size / 1e3), 'KB;', len(ITEMS), 'muc;', c)
