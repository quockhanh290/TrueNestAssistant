"""Sinh TRUENEST_COPY_POLISH_REPORT.md tu copy_items.ITEMS + phan viet tay REPORT_HEAD/REPORT_TAIL. Chay: python build_report.py"""
import collections
import pathlib
import sys

sys.stdout.reconfigure(encoding='utf-8')
V8 = pathlib.Path(__file__).resolve().parent
from copy_items import ITEMS, TABS, PRIO, STATUS  # noqa: E402


def cell(s):
    return (s or '').replace("\\'", "'").replace('|', '\\|').replace('\n', ' ')


cnt = collections.Counter(i['prio'] for i in ITEMS)
cst = collections.Counter(i['status'] for i in ITEMS)
nsrc = sum(len(i['src']) for i in ITEMS)
head = (V8 / 'report_head.md').read_text(encoding='utf-8')
head = head.replace('{{COUNTS}}', ' · '.join('%s: %d' % (k, cnt[k]) for k in PRIO) + ' · tổng %d mục' % len(ITEMS))
head = head.replace('{{STATUS}}', ' · '.join('%s: %d' % (STATUS[k], cst[k]) for k in STATUS) + ' · %d chỗ thay trong nguồn' % nsrc)
out = [head, '\n## 2. Bảng chi tiết\n']
for tab in TABS:
    out.append('\n### %s\n\n| ID | Trang | Section | Câu hiện tại | Câu mới | Lý do | Priority | Evidence | Status |\n|---|---|---|---|---|---|---|---|---|' % TABS[tab])
    for i in ITEMS:
        if i['tab'] == tab:
            out.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                i['id'], TABS[tab], cell(i['section']), cell(i['old_vi']), cell(i['new_vi']) or '(giữ nguyên)', cell(i['why']),
                i['prio'], cell(i['ev']), STATUS[i['status']]))
out.append((V8 / 'report_tail.md').read_text(encoding='utf-8'))
p = V8 / 'TRUENEST_COPY_POLISH_REPORT.md'
p.write_text('\n'.join(out), encoding='utf-8')
print(p, dict(cnt), dict(cst))
