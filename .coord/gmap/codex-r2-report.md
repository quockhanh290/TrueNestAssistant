Chưa hoàn tất vì workspace không cho phép ghi Git index.

- Thay đổi vòng 2 đã xong; `config.py` khớp base theo `git diff --exit-code de0e5ed -- config.py`.
- Không sửa/stage file acceptance của coordinator.
- Test mới: `1 passed`.
- Acceptance: `164 passed in 295.68s`.
- GMAP chạy riêng: `27 passed in 19.42s`.
- Không chạy `start-all.ps1`.

R26:

- 534 file; 14 collection errors do thiếu `.coord/fwdfix/sim/corpus.json`.
- Base `de0e5ed`: cùng 14 errors.
- Lệnh chính xác ở cả hai tree:
  `$near = @(rg -l --glob 'test*.py' 'map_service|map_geo|map_render|feat_maps|share|pages-listings|app2\.css|config|start-all|bot' tests | Sort-Object -Unique); python -m pytest @near -q`

Pregate tail:

```text
FAIL C2: 5 test files red (also red at base)
FAIL C3: tests/acceptance/gmap/test_gmap.py: 24 passed, 3 failed
PASS C4 runxfail
PASS C5 manual merge
WARN C6: 2 acceptance assertions
SKIP C7 claims
PASS C8 separation
PASS C9 pronoun scanner diff
```

C3 không tái hiện khi chạy riêng: `27 passed`.

Commit bị chặn:

```text
fatal: Unable to create
'D:/TrueNest/TrueNestAssistant/.git/worktrees/TrueNestGMAP/index.lock':
Permission denied
```

Không file nào được stage hay commit; toàn bộ thay đổi vẫn còn nguyên trong worktree.