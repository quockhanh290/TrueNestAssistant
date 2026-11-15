import json, sys, time
t0 = time.time()
limit = float(sys.argv[1])
while time.time() - t0 < limit:
    try:
        a = len(json.load(open('.coord/reorg/base_results.json', encoding='utf-8')))
        b = len(json.load(open('.coord/reorg/after_results.json', encoding='utf-8')))
    except Exception:
        a = b = 0
    if a >= 349 and b >= 349:
        break
    time.sleep(20)
print('base', a, 'after', b)
