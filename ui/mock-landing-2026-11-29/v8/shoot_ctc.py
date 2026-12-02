"""Chup lai ct-c (man chi tiet can Coral Bay trong mini app that) voi anh bia living-11 thay living-08.
Chay dung real_text_two_way.py --shoot, chi: (1) doi anh L24 trong lan chay nay (khong sua seed_demo.py),
(2) ghi json + anh vao thu muc nhap thay vi de file trong repo."""
import sys, pathlib
SCR = pathlib.Path(__file__).parent / 'shots_ctc'; SCR.mkdir(exist_ok=True)
V4 = pathlib.Path(r'D:/TrueNest/TrueNestAssistant/.claude/worktrees/exciting-bhaskara-44721e/ui/mock-landing-2026-11-29/v4')
ROOT = V4.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'webapp'), str(ROOT / 'scripts' / 'dev')]
import seed_demo
rows = []
for r in seed_demo.LISTINGS:
    if r[0] == 'L24':
        assert r[1][0] == 'living-08.jpg', r[1]
        r = (r[0], ['living-11.jpg'] + list(r[1][1:])) + tuple(r[2:])
    rows.append(r)
seed_demo.LISTINGS[:] = rows
src = (V4 / 'real_text_two_way.py').read_text(encoding='utf-8')
a = 'Path(__file__).parent / "app_shots" / "two_way"'
b = 'Path(__file__).parent.joinpath("src", "two_way_real.json").write_text'
assert src.count(a) == 1 and src.count(b) == 2
src = src.replace(a, 'Path(%r)' % str(SCR)).replace(b, 'Path(%r).joinpath("two_way_real.json").write_text' % str(SCR))
sys.argv = ['real_text_two_way.py', '--shoot']
exec(compile(src, str(V4 / 'real_text_two_way.py'), 'exec'), {'__file__': str(V4 / 'real_text_two_way.py'), '__name__': '__main__'})
# ra: v8/shots_ctc/ct-c.jpg + ct-c-toi.jpg -> chep vao ../assets/ (build_v8.py doc tu do); khong commit shots_ctc/
