MSGSHAPE. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestSHAPE (detached at main 9d5dda8).

Goal: the bot logs the SHAPE of every incoming broker message (which Telegram fields are present), never its content, so tests can later copy real Telegram shapes. Today bot.py on_text (~line 643) and feat_intake.py on_photo (~line 3380) log only uid, media_group_id, forward_origin as a bool, and a length.

Contract (acceptance tests are written against exactly this; do not rename):
1. New module msg_shape.py at the repo root with `describe(msg) -> str`. It returns space-separated key=value tokens in this fixed order:
   kind=<text|photo|document|video|contact|location|other>
   media_group_id=<the id or none>
   forward_origin=<none|user|hidden_user|chat|channel|legacy>   (use msg.forward_origin.type when present; "legacy" when forward_origin is missing but forward_from / forward_from_chat / forward_sender_name / forward_date is set)
   auto_forward=<0|1>   (msg.is_automatic_forward)
   reply=<0|1>          (msg.reply_to_message is not None)
   text_length=<len(msg.text or "")>
   caption_length=<len(msg.caption or "")>
   entities=<len(entities or []) + len(caption_entities or [])>
   photo_sizes=<len(msg.photo or [])>
   via_bot=<0|1>
   It must work on real telegram.Message objects (python-telegram-bot 21.6) and on simple fakes that lack some attributes (use getattr with defaults). It never returns text, caption, chat titles, usernames, names, phone numbers or file ids.
2. bot.py on_text logs: "intake text uid=%s %s" with describe(update.message). feat_intake.py on_photo logs: "intake photo uid=%s %s" with describe(msg). Keep the log level INFO and keep the call at the same place (before any early return).
3. Any other handler in bot.py that receives a broker message of another kind (document, video, contact, location — find the registered MessageHandlers) logs "intake <kind> uid=%s %s" the same way, at its top. If there is no such handler, do nothing for that kind.
No behaviour change beyond logging. Bot and web: the web has no Telegram messages; no web path.

Acceptance (do not edit; may appear while you work): tests/acceptance/msgshape/test_msgshape.py. tests/acceptance/fwdalbum/test_fwdalbum.py test_6 must stay green.
Before you finish, PYTHONUTF8=1 from the tree root:
  python -m pytest tests/acceptance/msgshape tests/acceptance/fwdalbum tests/acceptance/intake2gap tests/test_flows.py -q -p no:cacheprovider
  python -m pytest tests -q -p no:cacheprovider -k "forward or fwd or album or intake or paste or contact"
Report in under 15 lines: files changed and counts.
