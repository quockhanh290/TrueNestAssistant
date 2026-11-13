"""The send-message domain tables must stay aligned with the post writer."""

import db.send_message as send_message
from listings import feat_write


def _writer_tables():
    return (
        {
            "vi": feat_write.PTYPE_VI,
            "en": feat_write.PTYPE_EN,
            "ko": feat_write.PTYPE_KO,
            "zh": feat_write.PTYPE_ZH,
            "ru": feat_write.PTYPE_RU,
        },
        {
            "vi": feat_write.FURN_VI,
            "en": feat_write.FURN_EN,
            "ko": feat_write.FURN_KO,
            "zh": feat_write.FURN_ZH,
            "ru": feat_write.FURN_RU,
        },
    )


def test_send_message_tables_match_feat_write_tables():
    ptypes, furnishings = _writer_tables()
    # feat_write.py:29-45 defines the authoritative PTYPE/FURN tables.
    assert send_message.PTYPE_MAP == ptypes
    # feat_write.py:47-55 defines the authoritative furnishing tables.
    assert send_message.FURN_MAP == furnishings

