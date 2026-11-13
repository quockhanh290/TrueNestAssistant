import glob, os, re, random
mods = sorted(f[:-3] for f in glob.glob('*.py'))
rx = re.compile(r'\b(?:' + '|'.join(mods) + r')\.py\b')
hit, other = [], []
for r, d, fs in os.walk('tests'):
    d[:] = [x for x in d if x != '__pycache__']
    for f in fs:
        if f.startswith('test_') and f.endswith('.py'):
            p = os.path.join(r, f).replace(chr(92), '/')
            (hit if rx.search(open(p, encoding='utf-8', errors='ignore').read()) else other).append(p)
random.seed(7)
sample = random.sample(other, 40)
open('.coord/reorg/list_all.txt', 'w').write('\n'.join(sorted(hit + sample)))
print(len(hit), len(other), len(sample))
