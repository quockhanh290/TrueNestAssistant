"""Mot lan: doi mau v3/index.html thanh template that cho webapp (landing_template.html) + tai nguyen tinh."""
import pathlib, re, shutil

R = pathlib.Path(r'D:\TrueNest\TrueNestAssistant\.claude\worktrees\qa2-red-915eef')
M = R / 'ui/mock-landing-2026-11-29'
S = R / 'webapp/static/landing'
(S / 'img').mkdir(parents=True, exist_ok=True)
h = (M / 'v3/index.html').read_text(encoding='utf-8')

# anh
for src in sorted(set(re.findall(r'src="([^"]+\.jpg)"', h))):
    base = pathlib.Path(src).name
    shutil.copyfile((M / 'v3' / src).resolve(), S / 'img' / base)
h = re.sub(r'src="(?:\.\./)?assets/([^"]+\.jpg)"', r'src="/static/landing/img/\1"', h)

body = re.search(r'<body>(.*)</body>', h, re.S).group(1)
body = re.sub(r'<script>.*?</script>', '', body, flags=re.S)
# nut: link bot / kho thanh cho trong
body = body.replace('https://t.me/truenest_assistant_stagingbot', '{{DAISY}}').replace('https://t.me/truenest_sale_stagingbot', '{{EMBER}}')
# bo dong lien he cho Khanh (khong dua len trang that)
body = re.sub(r'<p class="mono-h">.*?</p>', '', body, flags=re.S)
assert '[chờ' not in body and 'chờ Khanh' not in body
(R / 'webapp/landing_template.html').write_text(body, encoding='utf-8')

# CSS = phong + v3.css
fonts = (M / 'v2/fonts.css').read_text(encoding='utf-8').replace('../../../webapp/static/v2/fonts/', '/static/v2/fonts/')
css = (M / 'v3/v3.css').read_text(encoding='utf-8')
(S / 'landing.css').write_text(fonts.strip() + '\n' + css, encoding='utf-8')
print('ok', len(body))
