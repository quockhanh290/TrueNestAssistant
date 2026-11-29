"""Cac man chat cua bot khach (Ember). Chuoi 'en' that tu renter/renter_text.py, feat_renter.py, feat_renter_outbox.py
(lay bang cach import renter_text sau moi lop .update). Ma nhu cau abc123, ten MG, SDT, gio xem la VI DU thay cho {placeholder}."""


def add_ember(CHATS, dict):
    EMBER = dict(name='TrueNest · Renter assistant', av='T', avc='#3a7bb8')
    CHATS['e11'] = dict(EMBER, events=[
        dict(d='bot', text='Please confirm: budget 15 million VND; bedrooms 2; area Son Tra; move-in 01/12.\n\nPlease finalise it now. You can edit it later in the mini app.', rows=[['Confirm', 'Rewrite', 'Cancel']]),
        dict(d='bot', text='Your rental request has been saved.\n\nRequest code: <b>abc123</b>', rows=[['Edit request'], ['Compare offers']]),
    ], time='09:41')
    CHATS['e12'] = dict(EMBER, events=[
        dict(d='bot', text='New home offers for you: 3.', rows=[['Compare offers']]),
        dict(d='bot', text='Your proposed homes are waiting for your comparison.', rows=[['Compare offers']]),
    ], time='10:15')
    CHATS['e13'] = dict(EMBER, events=[
        dict(d='bot', text='Your viewing is booked: Sat, 5 Dec, 14:00 · Lan Anh · 0901234567 · 2BR My An', rows=[['View schedule']]),
        dict(d='bot', text="Your viewing with Lan Anh at 14:00 starts in 30 minutes. Keep these 4 things in mind:\n✅ Ask to see the ownership certificate (pink book) or the landlord's letter of authorisation.\n✅ Never pay a holding deposit for a home you haven't seen in person.\n✅ Every amount you agree on must be written into the contract.\n✅ When you move in, take photos of every room as it is.", rows=[['View schedule']]),
    ], time='13:30')
    CHATS['e14'] = dict(EMBER, events=[
        dict(d='bot', text='Choose your language / Chọn ngôn ngữ / Выберите язык / 选择语言 / 언어를 선택하세요', rows=[['Tiếng Việt'], ['English'], ['Русский'], ['中文'], ['한국어']]),
    ], time='09:40')
