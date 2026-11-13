"""Commit theo chu de, danh sach tep tuong minh. Chay tai goc repo sau khi apply_reorg.py da chay."""
import json
import subprocess
import sys

CO = '\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>'
M = json.load(open('.coord/reorg/mapping.json', encoding='utf-8'))['folders']


def git(*a, check=True):
    return subprocess.run(['git', *a], check=check, capture_output=True, text=True, encoding='utf-8')


def commit(paths, msg, force=False):
    git('add', *(['-f'] if force else []), '--', *paths)
    r = git('commit', '-q', '-m', msg + CO, check=False)
    print(msg.splitlines()[0], '->', (r.stdout + r.stderr).strip().splitlines()[:1])


git('reset', '-q')
commit(['_layout.py', 'bot.py', 'renter_bot.py', 'tests/conftest.py'],
       'reorg: them _layout.py dua thu muc chu de vao sys.path (diem vao + conftest)')
for folder, spec in M.items():
    paths = []
    for m in spec['files']:
        paths += [f'{folder}/{m}.py', f'{m}.py']
    commit(paths, f'reorg: dom {len(spec["files"])} module vao {folder}/ ({spec["why"]})')
mod = [l for l in git('diff', '--name-only').stdout.splitlines() if l]
commit(mod, f'reorg: cap nhat duong dan tep trong tests/scripts ({len(mod)} tep): chuoi "mod.py", quet *.py o goc, header _layout')
commit(['.coord/reorg/mapping.json', '.coord/reorg/apply_reorg.py', '.coord/reorg/run_files.py',
        '.coord/reorg/import_check.py', '.coord/reorg/gen_list.py', '.coord/reorg/commit_topics.py',
        '.coord/reorg/apply_log.txt'], 'reorg: cong cu + anh xa + nhat ky ap dung', force=True)
print(git('log', '--oneline', '-18').stdout)
