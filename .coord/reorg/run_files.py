"""Chay tung tep test mot tien trinh. Dung: python run_files.py <tree> <listfile> <out.json> [parallel]
<listfile>: moi dong mot duong dan test tuong doi (tests/...). Moi tep: BOT_DB_PATH tam rieng, uu tien thap."""
import json, os, re, subprocess, sys, tempfile, concurrent.futures as cf

tree, listfile, out = sys.argv[1], sys.argv[2], sys.argv[3]
par = int(sys.argv[4]) if len(sys.argv) > 4 else 3
files = [l.strip() for l in open(listfile, encoding='utf-8') if l.strip()]
summ = re.compile(r'(\d+) (passed|failed|error|errors|skipped|xfailed|xpassed|deselected)')


def run(rel):
    tmp = tempfile.mkdtemp(prefix='reorg_')
    env = dict(os.environ, BOT_DB_PATH=os.path.join(tmp, 't.db'), PYTHONIOENCODING='utf-8')
    env.pop('PHOTO_DIR', None)
    env.pop('PYTHONPATH', None)
    try:
        p = subprocess.run([sys.executable, '-m', 'pytest', rel, '-q', '--no-header', '-p', 'no:cacheprovider',
                            '--maxfail=20', '--tb=line'],
                           cwd=tree, env=env, capture_output=True, text=True, timeout=120,
                           creationflags=0x00004000)  # BELOW_NORMAL
        tail = (p.stdout or '').strip().splitlines()[-1:] or ['']
        counts = {k: int(v) for v, k in summ.findall(tail[0])}
        return rel, {'rc': p.returncode, 'counts': counts, 'tail': tail[0][:200]}
    except subprocess.TimeoutExpired:
        return rel, {'rc': 'timeout', 'counts': {}, 'tail': 'timeout'}


res = {}
with cf.ThreadPoolExecutor(par) as ex:
    for rel, r in (f.result() for f in cf.as_completed([ex.submit(run, x) for x in files])):
        res[rel] = r
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=0)
print('done', len(res))
