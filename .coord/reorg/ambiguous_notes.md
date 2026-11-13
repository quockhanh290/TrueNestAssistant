# Xu ly cac dong trong ambiguous.txt (script khong tu sua; ly do tung nhom)

- `dotted` o `tests/acceptance/multicity1/golden_common.py` (17 dong, 'locations.client_area_options', ...): NHAN khoa cua
  tep golden (digest theo ten ham), khong phai ten module de import -> GIU NGUYEN. Doi se lech tep golden.
- `dotted` o `test_multicity1.py:454`, `mapfix2/test_mapfix2.py:445`, `cb2a/phantom_probe_cb2a.py:137`: nhan/khoa du lieu trong
  bao cao hoac golden -> GIU NGUYEN.
- `dotted` `multicity1/run_mutations.py:91,106`: doan MA NGUON de thay trong tep san pham (`locations.infer_city(`...) —
  ten bien trong than ham khong doi -> GIU NGUYEN.
- `dotted` `test_smallfix1_*.py` ('parser._norm', 'locations._accents_contradict'): nhan dot bien di (mutation) chi de in bao cao -> GIU.
- `dotted` `test_staleq.py`, `test_tg_rate_limit.py`, `test_miniapp_gallery.py`, `c2/test_c2_hub_api.py`: cau van/chuoi tim trong
  nguon (`"tg_safe.install()" in source`), thong diep assert -> GIU.
- `container` `sec3/test_sec3_budget.py` (['listing_ai','desc_ai','reply_ai','translate']): khoa NGAN SACH AI (ai_budget.reserve("listing_ai")),
  khong phai ten module -> GIU.
- `container` `clientbot/test_cb1.py:140,640,978`: ten di qua bien `name` vao `prod(name)` / `sys.modules[name]` -> SUA TAY bang MANUAL
  trong apply_packages.py (3 cho). Dong 140 con `ROOT / (name + ".py")` da hong tu ban sys.path (tep nam trong thu muc chu de) — giu nguyen.
- `string-import-list` (cf_harness, simshape, textfirst): da duoc script xu ly (tach `import a, b` thanh `from p import a; from q import b`).
