"""Tim icon Lucide 1.89 giong nhat voi tung icon hien tai (so anh 32px, Chromium). Dung: nn.py items.json lucide_dir out.json"""
import glob, json, os, re, sys
from playwright.sync_api import sync_playwright
ITEMS, LUC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
items = json.load(open(ITEMS, encoding="utf-8"))
lib = {}
for f in glob.glob(os.path.join(LUC, "package", "icons", "*.svg")):
    s = open(f, encoding="utf-8").read()
    m = re.search(r"<svg[^>]*>(.*)</svg>", s, re.S)
    lib[os.path.basename(f)[:-4]] = re.sub(r"\s+", " ", m.group(1))
queries = []
for i, it in enumerate(items):
    queries.append(dict(i=i, vb=it.get("vb", "0 0 24 24"), inner=it["svg"]))
JS = """
async ([lib, queries]) => {
  const N = 32;
  const cv = document.createElement('canvas'); cv.width = N; cv.height = N;
  const cx = cv.getContext('2d', {willReadFrequently: true});
  async function ras(inner, vb) {
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="' + vb + '" width="' + N + '" height="' + N + '" fill="none" stroke="#000" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + inner + '</svg>';
    const img = new Image();
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    await img.decode();
    cx.clearRect(0, 0, N, N); cx.drawImage(img, 0, 0, N, N);
    const d = cx.getImageData(0, 0, N, N).data; const a = new Float32Array(N * N);
    for (let k = 0; k < N * N; k++) a[k] = d[k * 4 + 3] / 255;
    // lam mo 3x3
    const b = new Float32Array(N * N);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let s = 0, c = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const yy = y + dy, xx = x + dx; if (yy >= 0 && yy < N && xx >= 0 && xx < N) { s += a[yy * N + xx]; c++; } }
      b[y * N + x] = s / c; }
    return b;
  }
  const names = Object.keys(lib); const L = [];
  for (const n of names) L.push(await ras(lib[n], '0 0 24 24'));
  const res = [];
  for (const q of queries) {
    let v; try { v = await ras(q.inner, q.vb); } catch (e) { res.push({i: q.i, err: String(e)}); continue; }
    const ds = names.map((n, k) => { let s = 0; const l = L[k]; for (let t = 0; t < v.length; t++) { const e = v[t] - l[t]; s += e * e; } return [n, s]; });
    ds.sort((a, b) => a[1] - b[1]);
    let ink = 0; for (let t = 0; t < v.length; t++) ink += v[t] * v[t];
    res.push({i: q.i, top: ds.slice(0, 5).map(x => [x[0], +x[1].toFixed(2)]), ink: +ink.toFixed(1)});
  }
  // khoang cach toi tung ten: tra them map ten->khoang cach cho moi query khong tien; dung rieng
  return res;
}
"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge") if False else p.chromium.launch()
    pg = b.new_page()
    r = pg.evaluate(JS, [lib, queries])
    b.close()
json.dump(r, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print(len(r))
