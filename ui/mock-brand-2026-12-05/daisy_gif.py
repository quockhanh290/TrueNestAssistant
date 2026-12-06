"""06/12: ghep 3 khung anh gioi thieu Daisy (147-149) thanh GIF 640x360 lap mai (3 s moi khung, mo dan 0,3 s) + MP4 de so.
Chay: python daisy_gif.py [daisy|ember]  (sau khi ONLY=147,148,149 python build.py)"""
import pathlib, subprocess, sys
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "png"
SETS = {"daisy": (("147-daisy-slide-1", "148-daisy-slide-2", "149-daisy-slide-3"), "150-daisy-gioi-thieu-slide"),
        "ember": (("152-ember-slide-1", "153-ember-slide-2", "154-ember-slide-3"), "155-ember-gioi-thieu-slide"),
        "daisy2": (("156-daisy-slide-1", "157-daisy-slide-2", "158-daisy-slide-3"), "159-daisy-gioi-thieu-slide-nhan"),
        "ember2": (("160-ember-slide-1", "161-ember-slide-2", "162-ember-slide-3"), "163-ember-gioi-thieu-slide-nhan"),
        "daisy3": (("164-daisy-slide-1", "165-daisy-slide-2", "166-daisy-slide-3"), "167-daisy-gioi-thieu-slide-v3"),
        "ember3": (("168-ember-gioi-thieu-640x360", "169-ember-slide-2", "170-ember-slide-3"), "171-ember-gioi-thieu-slide-v3"),
        "ember4": (("172-ember-gioi-thieu-640x360", "169-ember-slide-2", "170-ember-slide-3"), "173-ember-gioi-thieu-slide-v4"),
        "daisy960": (("174-daisy-slide-960-1", "175-daisy-slide-960-2", "176-daisy-slide-960-3"), "177-daisy-gioi-thieu-slide-960x540"),
        "ember960": (("178-ember-slide-960-1", "179-ember-slide-960-2", "180-ember-slide-960-3"), "181-ember-gioi-thieu-slide-960x540")}
NAMES, BASE = SETS[sys.argv[1] if len(sys.argv) > 1 else "daisy"]
HOLD, STEPS, STEP_MS = 3000, 6, 60          # 5 khung giua x 60 ms = 0,3 s mo dan (ban dau 50 ms = 0,25 s)
HD = "-960-" in NAMES[0]             # ban 960x540: GIF duoc vuot 1 MB -> giu 6 buoc cho ca hai; MP4 CRF 18
if "ember" in NAMES[0] and not HD:  # Ember 640: anh nhieu hon, 6 buoc vuot 1 MB -> 3 khung giua x 100 ms = 0,3 s
    STEPS, STEP_MS = 4, 100

frames = [Image.open(OUT / (n + ".png")).convert("RGB") for n in NAMES]
seq, dur = [], []
for i, a in enumerate(frames):
    b = frames[(i + 1) % len(frames)]
    seq.append(a); dur.append(HOLD)
    for k in range(1, STEPS):
        seq.append(Image.blend(a, b, k / STEPS)); dur.append(STEP_MS)

# mot bang mau chung cho ca chuoi (lay tu ca 3 khung) de khong nhay mau giua cac khung
W, H = frames[0].size
sheet = Image.new("RGB", (W, H * 3))
for i, f in enumerate(frames):
    sheet.paste(f, (0, H * i))
pal = sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
# khung giu 3 s: bang mau rieng tung khung (anh can it nhieu hat hon); khung mo dan: bang mau chung
q = [f.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG) if d == HOLD
     else f.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG) for f, d in zip(seq, dur)]
gif = OUT / (BASE + ".gif")
q[0].save(gif, save_all=True, append_images=q[1:], duration=dur, loop=0, optimize=True, disposal=1)
print(gif.name, gif.stat().st_size, "byte,", len(q), "khung")

# MP4 (H.264) tu cung chuoi khung, 20 khung/giay
tmp = OUT / "_mp4"
tmp.mkdir(exist_ok=True)
n = 0
for f, d in zip(seq, dur):
    for _ in range(max(1, round(d / 25))):
        f.save(tmp / ("%04d.png" % n)); n += 1
mp4 = OUT / (BASE + ".mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "40", "-i", str(tmp / "%04d.png"),
                "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18" if HD else "20", "-movflags", "+faststart", str(mp4)], check=True)
for p in tmp.iterdir():
    p.unlink()
tmp.rmdir()
print(mp4.name, mp4.stat().st_size, "byte,", n / 40, "giay")
