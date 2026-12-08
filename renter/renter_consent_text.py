"""Approved renter-consent copy (Khanh, 07/12/2026).

Vietnamese rows address the renter through {you}/{You}, filled by renter_text.renter_address()
(same mechanism as renter_askq); the rendered sentences stay word-for-word as approved.
"""
from renter import renter_text

LANGS = ("vi", "en", "ru", "zh", "ko")

TEXT = {
    "RC1": {
        "vi": "Chào {you}, mình là Ember, trợ lý tìm nhà thuê của TrueNest. Để tìm căn hợp với {you}, mình lưu nhu cầu thuê {you} gửi, tên Telegram, ngôn ngữ, và thông tin liên lạc nếu {you} nhập. Tin {you} gửi được AI Claude (Anthropic, Hoa Kỳ) đọc để hiểu nhu cầu. Môi giới nhận nhu cầu của {you}, không kèm thông tin liên lạc; thông tin liên lạc chỉ được chia cho môi giới khi môi giới xác nhận giờ xem. {You} xem hoặc xoá hồ sơ bất cứ lúc nào ở «Riêng tư & hồ sơ». Chi tiết ở Điều khoản sử dụng và Chính sách quyền riêng tư. {You} bấm «Tôi đồng ý» để bắt đầu.",
        "en": "Hi, I'm Ember, TrueNest's rental assistant. To find homes that fit you, I keep the rental needs you send, your Telegram name, your language, and your contact details if you enter them. Your messages are read by the Claude AI (Anthropic, USA) to understand what you need. Agents receive your needs without your contact details; your contact details go to an agent only when the agent confirms a viewing time. You can see or delete your profile at any time under «Privacy & profile». Details are in the Terms of use and the Privacy policy. Tap «I agree» to start.",
        "ru": "Здравствуйте, я Ember, помощник TrueNest по аренде жилья. Чтобы подобрать вам жильё, я сохраняю ваш запрос, имя в Telegram, язык и контактные данные, если вы их укажете. Ваши сообщения читает ИИ Claude (Anthropic, США), чтобы понять запрос. Риелторы получают ваш запрос без контактных данных; контактные данные передаются риелтору только после того, как он подтвердит время просмотра. Посмотреть или удалить профиль можно в любой момент в разделе «Приватность и профиль». Подробности — в Условиях использования и Политике конфиденциальности (на английском). Нажмите «Принимаю», чтобы начать.",
        "zh": "您好，我是 Ember，TrueNest 的租房助手。为了帮您找到合适的房源，我会保存您发送的租房需求、Telegram 名称、语言，以及您填写的联系信息。您的消息会由 AI Claude（Anthropic，美国）读取，以理解您的需求。经纪人收到的需求不含您的联系信息；只有在经纪人确认看房时间后，联系信息才会提供给该经纪人。您可以随时在「隐私与资料」中查看或删除资料。详情见使用条款和隐私政策（英文）。请点击「我同意」开始。",
        "ko": "안녕하세요, TrueNest 임대 도우미 Ember입니다. 맞는 집을 찾기 위해 보내 주신 임대 조건, 텔레그램 이름, 언어, 그리고 입력하신 경우 연락처 정보를 저장합니다. 보내신 메시지는 조건을 이해하기 위해 AI Claude(Anthropic, 미국)가 읽습니다. 중개인은 연락처 정보 없이 조건만 받으며, 연락처 정보는 중개인이 방문 시간을 확정할 때만 그 중개인에게 전달됩니다. 「개인정보 및 프로필」에서 언제든지 프로필을 보거나 삭제할 수 있습니다. 자세한 내용은 이용약관과 개인정보 처리방침(영문)에 있습니다. 시작하려면 「동의합니다」를 눌러 주세요.",
    },
    "RC2": {"vi": "Tôi đồng ý", "en": "I agree", "ru": "Принимаю", "zh": "我同意", "ko": "동의합니다"},
    "RC3": {"vi": "Điều khoản & chính sách", "en": "Terms & privacy", "ru": "Условия и политика", "zh": "条款与隐私政策", "ko": "약관 및 개인정보 처리방침"},
    "RC4": {"vi": "{You} bấm «Tôi đồng ý» giúp mình trước, rồi gửi lại tin vừa rồi nhé. Mình chưa lưu tin đó.", "en": "Please tap «I agree» first, then send that message again. I haven't kept it.", "ru": "Сначала нажмите «Принимаю», затем отправьте сообщение ещё раз. Я его не сохранил.", "zh": "请先点击「我同意」，然后重新发送刚才的消息。我没有保存那条消息。", "ko": "먼저 「동의합니다」를 누르신 뒤 방금 메시지를 다시 보내 주세요. 그 메시지는 저장하지 않았습니다."},
    "RC5": {"vi": "{You} bấm «Tôi đồng ý» trước giúp mình nhé.", "en": "Please tap «I agree» first.", "ru": "Сначала нажмите «Принимаю».", "zh": "请先点击「我同意」。", "ko": "먼저 「동의합니다」를 눌러 주세요."},
    "RC6": {"vi": "Cảm ơn {you} đã đồng ý. {You} đổi ý thì vào «Riêng tư & hồ sơ» xoá hồ sơ bất cứ lúc nào.", "en": "Thanks for agreeing. If you change your mind, you can delete your profile under «Privacy & profile» at any time.", "ru": "Спасибо за согласие. Если передумаете, удалите профиль в разделе «Приватность и профиль» в любой момент.", "zh": "感谢您的同意。如果改变主意，可随时在「隐私与资料」中删除资料。", "ko": "동의해 주셔서 감사합니다. 마음이 바뀌시면 「개인정보 및 프로필」에서 언제든지 프로필을 삭제할 수 있습니다."},
    "RC8": {"vi": "TrueNest vừa có Chính sách quyền riêng tư. Để mình tiếp tục gửi căn hợp với yêu cầu của {you}, {you} đọc và bấm «Tôi đồng ý». Trong lúc chờ, mình tạm dừng gửi căn mới.", "en": "TrueNest now has a Privacy policy. To keep sending you homes for your request, please read it and tap «I agree». Until then, I've paused new homes.", "ru": "У TrueNest появилась Политика конфиденциальности. Чтобы я и дальше присылал жильё по вашему запросу, прочитайте её и нажмите «Принимаю». До этого новые варианты приостановлены.", "zh": "TrueNest 已发布隐私政策。为了继续为您的需求推荐房源，请阅读并点击「我同意」。在此之前，我暂停推荐新房源。", "ko": "TrueNest에 개인정보 처리방침이 생겼습니다. 요청에 맞는 집을 계속 보내 드리려면 읽어 보시고 「동의합니다」를 눌러 주세요. 그 전까지 새 매물 전송을 잠시 멈춥니다."},
    "RC9": {"vi": "{You} mở chat với Ember và bấm «Tôi đồng ý» trước giúp mình nhé.", "en": "Please open the chat with Ember and tap «I agree» first.", "ru": "Откройте чат с Ember и сначала нажмите «Принимаю».", "zh": "请打开与 Ember 的对话，先点击「我同意」。", "ko": "Ember 채팅을 열어 먼저 「동의합니다」를 눌러 주세요."},
}


def get(code, lang):
    """Return approved copy, falling back to English for unknown languages."""
    table = TEXT.get(code, {})
    return table.get(lang, table.get("en", "")).format(
        you=renter_text.renter_address(), You=renter_text.renter_address(capital=True))
