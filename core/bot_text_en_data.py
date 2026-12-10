"""BOTLANG dot 1 (Khanh 09/12): the approved vi -> en pairs of the broker bot, copied VERBATIM from the approved tables
(dot1, dot1b; dot1c is in db/referral.py). They live in bot_text_en_data.json (data, not Python source: the Vietnamese
keys carry address words the pronoun scanner forbids in code). Keys are the Vietnamese source strings as they appear in
the code (placeholders {x}, %s, __ADDRESS__ left in). Do not edit an English text without a new approval."""
import json
import pathlib

PAIRS = [tuple(item) for item in json.loads(
    (pathlib.Path(__file__).with_name("bot_text_en_data.json")).read_text(encoding="utf-8"))]
