import re, io
from playwright.sync_api import sync_playwright
h=open('_real.html',encoding='utf-8').read()
h=re.sub(r'<script.*?</script>','',h,flags=re.S)
h=h.replace('<head>','<head><base href="https://staging.truenest.vn/">',1)
open('m.html','w',encoding='utf-8').write(h)
CSS='''
.bk-chk{position:absolute;left:8px;top:8px;width:24px;height:24px;border-radius:50%;border:2px solid #fff;background:rgba(0,0,0,.28);display:flex;align-items:center;justify-content:center;z-index:3;box-shadow:0 0 0 1px rgba(0,0,0,.15)}
.bk-chk.on{background:var(--btn,#c15f3c);border-color:#fff}
.bk-chk.on:after{content:"";width:6px;height:11px;border:solid #fff;border-width:0 2.5px 2.5px 0;transform:rotate(45deg) translate(-1px,-1px)}
.bk-chk.off{background:rgba(255,255,255,.7);border-color:#999}
.lrow{position:relative}
.bk-sel{display:flex;justify-content:space-between;align-items:center;padding:6px 16px 8px;font-size:14px;color:var(--text,#333)}
.bk-sel b{font-weight:600}.bk-sel a{color:var(--link,#c15f3c);font-weight:600}
.bk-note{font-size:12.5px;color:var(--hint,#777);padding:2px 16px 0}
.bk-bar{position:fixed;left:0;right:0;bottom:0;padding:10px 16px 22px;background:var(--bg,#faf7f2);border-top:1px solid rgba(0,0,0,.08);z-index:20}
.bk-bar small{display:block;text-align:center;margin-top:6px;color:var(--hint,#777);font-size:12px}
.bk-sum{margin:8px 16px 4px;border-radius:16px;background:var(--card,#fff);border:1px solid rgba(0,0,0,.07);overflow:hidden}
.bk-sum h3{margin:0;padding:12px 14px 4px;font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--hint,#777)}
.bk-li{display:flex;gap:10px;align-items:center;padding:8px 14px;border-top:1px solid rgba(0,0,0,.06)}
.bk-li img{width:44px;height:44px;border-radius:10px;object-fit:cover}
.bk-li .t{flex:1;font-weight:600;font-size:14px}.bk-li .t small{display:block;font-weight:400;color:var(--hint,#777)}
.bk-li .ok{color:#2e7d32;font-weight:700}
.bk-li.gone{opacity:.55}.bk-li.gone .t{text-decoration:line-through}
.bk-li.gone .why{font-size:12px;color:#b3261e;font-weight:600}
'''
def go(pg,js): return pg.evaluate(js)
with sync_playwright() as p:
    b=p.chromium.launch()
    def page():
        pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
        pg.goto('file:///'+__import__('os').path.abspath('m.html').replace('\\','/'),wait_until='networkidle')
        pg.add_style_tag(content=CSS); pg.wait_for_timeout(500); return pg
    # 01
    pg=page()
    pg.evaluate('''()=>{
      const rows=[...document.querySelectorAll('.s2-lrow')];
      rows.forEach(r=>{const rented=r.dataset.rented==='1';const c=document.createElement('span');c.className='bk-chk '+(rented?'off':'on');r.appendChild(c);});
      const host=document.querySelector('.s2-rows');
      const s=document.createElement('div');s.className='bk-sel';s.innerHTML='<span><b>Pick homes to view</b></span><a>Select all available</a>';host.parentNode.insertBefore(s,host);
      const n=document.createElement('div');n.className='bk-note';n.textContent='Rented homes cannot be selected.';host.parentNode.insertBefore(n,host);
      document.querySelector('main').style.paddingBottom='120px';
      const bar=document.createElement('div');bar.className='bk-bar';bar.innerHTML='<button class="btn btn--block">Book viewing for 2 selected homes</button><small>One date and time for all of them</small>';document.body.appendChild(bar);
    }''')
    pg.screenshot(path='01-list-checkboxes.png'); pg.close()
    # 02, 03
    for name in ('02-form','03-sent'):
        pg=page()
        pg.evaluate('''(name)=>{
          const list=document.getElementById('v-list');
          const form=document.getElementById('book-1').cloneNode(true);
          const imgs=[...document.querySelectorAll('.s2-lrow img')].map(i=>i.src);
          const names=[...document.querySelectorAll('.s2-lrow__n')].map(i=>i.textContent);
          const prices=[...document.querySelectorAll('.s2-lrow .price')].map(i=>i.textContent.replace('VND','').trim());
          const top=list.querySelector('header').cloneNode(true);
          const v=document.createElement('div');v.className='view';v.id='v-bk';
          v.appendChild(top);
          const h=document.createElement('div');h.className='s2-mh';h.innerHTML='<h1>Book a viewing</h1><p class="s2-mh__sub">3 homes on this link, 2 can be booked</p>';v.appendChild(h);
          const sum=document.createElement('div');sum.className='bk-sum';
          const li=(i,gone)=>`<div class="bk-li ${gone?'gone':''}"><img src="${imgs[i]}"><div class="t">${names[i]}<small>${prices[i]}</small>${gone?'<span class="why">Rented - not included</span>':''}</div>${gone?'':'<span class="ok">&#10003;</span>'}</div>`;
          sum.innerHTML='<h3>Homes to view (2)</h3>'+li(0,false)+li(2,false)+li(1,true);
          v.appendChild(sum);
          form.style.margin='0';
          v.appendChild(form);
          list.hidden=true;list.parentNode.appendChild(v);
          const sec=form;
          sec.querySelector('.sec__h span').textContent='Date and time for all 2 homes';
          const sb=sec.querySelector('button[type=submit]'); sb.textContent='Send request for 2 homes \u2192';
          const chips=sec.querySelectorAll('.chips .chip[data-day]');
          chips.forEach((c,i)=>{c.classList.toggle('chip--sel',i===1);c.setAttribute('aria-pressed',i===1?'true':'false')});
          sec.querySelectorAll('.slots').forEach(s=>s.hidden=true);
          const day=chips[1].dataset.day; const g=sec.querySelector('.slots[data-slots-for="'+day+'"]'); if(g){g.hidden=false; const sl=g.querySelector('.slot:not([disabled])'); if(sl){sl.setAttribute('aria-pressed','true');sl.classList.add('slot--sel','is-sel','on');}}
          const fn=sec.querySelector('input[name=name]'); fn.value='Emma Wilson';
          if(name==='03-sent'){
            sec.querySelector('[data-fields]').hidden=true;
            const s=sec.querySelector('[data-state=sent]'); s.hidden=false;
            s.querySelector('h2').textContent='Request sent for 2 homes';
            s.querySelector('[data-slot=day]').textContent='Tomorrow';s.querySelector('[data-slot=band]').textContent='Morning';
            s.querySelector('.sent__sum').insertAdjacentHTML('afterend','<div class="bk-sum" style="margin:8px 0">'+li(0,false)+li(2,false)+'</div>');
            s.querySelectorAll('p')[1].textContent='The agent will contact you to set the exact time for both homes. Nothing is held until then.';
            sec.querySelector('.sec__h').hidden=true; sum.hidden=true;
            h.hidden=true;
          }
        }''',name)
        pg.wait_for_timeout(300); pg.screenshot(path=name+'.png',full_page=(name=='02-form')); pg.close()
    b.close()
