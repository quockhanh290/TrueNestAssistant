"""Man mini app DUNG TAY cho landing (thay anh chup). Idempotent. Nguon: src/scr/*.css (px theo khung 390px cua app v3,
doi sang calc(var(--u)*N), --u = 100cqw/390) + src/scr/*.js (LSCR[id] = ham tra HTML) + src/scr/map.json (img cu -> id man).
Ghi hai khoi giua marker vao webapp/static/landing/landing.css va demo.js; doi buoc 'app' trong demos.json sang truong 'scr'.
Mau CHI qua token --b-*; khong hex. Chay SAU cac gen_demos_*.py (demos.json bi gen_demos.py ghi de)."""
import re, json, pathlib
R = pathlib.Path(__file__).resolve().parents[3]
V4 = pathlib.Path(__file__).resolve().parent
S = V4 / 'src/scr'
L = R / 'webapp/static/landing'


def px_to_u(css):
    return re.sub(r'(-?\d+(?:\.\d+)?)px', lambda m: 'calc(var(--u)*%s)' % m.group(1) if float(m.group(1)) != 0 else '0', css)


def read_all(ext):
    return '\n'.join(p.read_text(encoding='utf-8').strip('\n') for p in sorted(S.glob('*.' + ext)))


# CSS
p = L / 'landing.css'
t = p.read_text(encoding='utf-8')
cb, ce = '/* SCR-BEGIN gen_screens.py */', '/* SCR-END */'
blk = cb + '\n' + px_to_u(read_all('css')) + '\n' + ce
t = (t[:t.index(cb)] + blk + t[t.index(ce) + len(ce):]) if cb in t else t.rstrip('\n') + '\n' + blk + '\n'
p.write_text(t, encoding='utf-8')

# JS
p = L / 'demo.js'
t = p.read_text(encoding='utf-8')
jb, je = '  /* SCR-BEGIN gen_screens.py */', '  /* SCR-END */'
blk = jb + '\n' + read_all('js') + '\n' + je + '\n'
if jb in t:
    t = t[:t.index(jb)] + blk + t[t.index(je) + len(je) + 1:]
else:
    k = t.index('  Demo.prototype.reset')
    t = t[:k] + blk + t[k:]
hook = ("    } else if (s.k === 'app' && s.scr) {\n      this.bA.textContent = s.tab || 'Mini app';   /* vd Trang khach nhan */\n      this.app.innerHTML = '<div class=\"scr\">' + LSCR[s.scr]() + '</div>';\n"
        "      var tl = this.app.querySelector('.tall');\n"
        "      if (tl) { if (anim) setTimeout(function () { tl.classList.add('go'); }, 900); else { tl.style.transition = 'none'; tl.classList.add('go'); } }\n")
if "s.k === 'app' && s.scr" in t:
    a = t.index("    } else if (s.k === 'app' && s.scr) {")
    b = t.index("    } else if (s.k === 'app' && s.bar) {")
    t = t[:a] + hook + t[b:]
else:
    t = t.replace("    } else if (s.k === 'app' && s.bar) {", hook + "    } else if (s.k === 'app' && s.bar) {", 1)
p.write_text(t, encoding='utf-8')

# demos.json: buoc app co img trong map -> scr
BUILT = json.loads((S / 'map.json').read_text(encoding='utf-8'))
dp = L / 'demos.json'
D = json.loads(dp.read_text(encoding='utf-8'))
n = 0
for d in D.values():
    for s in d['steps']:
        if s.get('k') == 'app' and s.get('img') in BUILT:
            s.setdefault('scr', BUILT[s['img']]); n += 1  # buoc da co man rieng (gen_restructure) giu nguyen
            s.pop('bar', None); s.pop('e', None)
dp.write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('ok; man dung tay:', n, 'buoc;', len(BUILT), 'man')
