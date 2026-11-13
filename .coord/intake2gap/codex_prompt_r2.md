INTAKE2GAP round 2. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestIG (round 1 work is uncommitted there; keep it).

One correction. `_tell_album_target_gone` (feat_intake.py:60-74) is a reply to a BROKER, but it takes its sentence from renter_text (the renter bot's table) in the Telegram language. Broker intake replies in feat_intake.py are Vietnamese f-strings with get_pronoun(uid), like the line "Nhận {n} ảnh! {get_pronoun(uid).capitalize()} gửi thêm ..." near the end of the file. My round 1 prompt was wrong to ask for other languages.
- Revert every change to renter_text.py (git checkout renter_text.py).
- Make `_tell_album_target_gone` send: f"Ảnh này em không lưu được vì tin đăng đã bị xoá rồi {get_pronoun(uid)} ạ." where uid is entry["uid"]. Drop the renter_rules/renter_text imports there.
Nothing else changes.

Before you finish, PYTHONUTF8=1 from the tree root:
  python -m pytest tests/acceptance/intake2gap tests/test_flows.py -q -p no:cacheprovider
Report in under 8 lines.
