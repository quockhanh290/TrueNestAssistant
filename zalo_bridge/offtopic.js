"use strict";
/* BRIDGEOFFTOPIC (Khanh 28/11): the one fixed answer to a non-rental text on the Zalo bridge.
 * Same meaning as the broker bot's off-topic redirect (moderation/broker_offtopic.py).
 * Language: the language of the text, Vietnamese when the text gives no sign (OFFTOPICLANG 16/11).
 * Mirror of whatsapp_bridge/offtopic.py; Zalo has no broker address, so "anh/chị" as everywhere here. */

const OFFTOPIC_INTERVAL = 600;   // seconds between two answers to the same sender

const TEXTS = {
  vi: "Em chỉ xử lý tin nhắn liên quan đến công việc thuê nhà thôi ạ 🏠 Anh/chị chuyển tiếp tin căn (chữ + ảnh) hoặc nhu cầu của khách thuê vào đây giúp em nhé.",
  en: "I only handle messages about rental work 🏠 Please forward a listing (text + photos) or a renter's request here.",
  ru: "Я обрабатываю только сообщения, связанные с арендой жилья 🏠 Пересылайте сюда объявления (текст + фото) или запросы арендаторов.",
  zh: "我只处理与租房工作相关的消息 🏠 请把房源（文字 + 照片）或租客需求转发到这里。",
  ko: "저는 임대 업무와 관련된 메시지만 처리해요 🏠 매물(텍스트 + 사진)이나 임차인 요청을 여기로 전달해 주세요.",
};

const EN_WORDS = new Set(["the", "is", "are", "what", "how", "why", "who", "when", "where", "you", "your",
  "can", "do", "does", "please", "weather", "tell", "me", "about", "price", "joke", "hello", "thanks"]);

function languageOf(text) {
  const v = String(text || "");
  if (/[\uac00-\ud7af\u1100-\u11ff]/.test(v)) return "ko";
  if (/[\u3040-\u30ff]/.test(v)) return "en";          // kana: unsupported, English fallback (LANGFIX)
  if (/[\u4e00-\u9fff]/.test(v)) return "zh";
  if (/[\u0400-\u04ff]/.test(v)) return "ru";
  if (/[ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]/i.test(v)) return "vi";
  const words = v.toLowerCase().match(/[a-z]+/g) || [];
  if (/^[\x00-\x7f]*$/.test(v) && words.filter((w) => EN_WORDS.has(w)).length >= 2) return "en";
  return "vi";
}

/* FIX3 (28/11): the sentence stays; one plain line under it opens the mini app's Guide page («Hướng dẫn», renamed from «Trợ giúp» 07/12)
 * (https://t.me/<bot>?startapp=help, router.js "help" -> /help). No number, no question. */
const HELP_START = "help";
const HELP_LABEL = { vi: "Hướng dẫn", en: "Guide", ru: "Помощь", zh: "帮助", ko: "도움말" };

function helpLine(lang, helpUrl) {
  return helpUrl ? `${HELP_LABEL[lang] || HELP_LABEL.vi}: ${helpUrl}` : "";
}

function offTopicText(text, helpUrl) {
  const lang = TEXTS[languageOf(text)] ? languageOf(text) : "vi";
  const line = helpLine(lang, helpUrl);
  return TEXTS[lang] + (line ? "\n" + line : "");
}

const SHORT_CHAT_TEXTS = {
  vi: "Dạ em chưa rõ {pn} cần em làm gì ạ 🙂 Muốn thêm căn, {pn} chuyển tiếp tin đăng (chữ + ảnh) vào đây giúp em nhé.",
  en: "I'm not sure what you need yet 🙂 To add a listing, forward the post (text + photos) here.",
};
const DEFAULT_PRONOUN = TEXTS.vi.split(/\s+/)
  .find((word) => word.includes("/"))
  .replace(/[^\p{L}/]/gu, "").toLowerCase();

function shortChatText(text, pronoun) {
  const lang = languageOf(text) === "en" ? "en" : "vi";
  return SHORT_CHAT_TEXTS[lang].replaceAll("{pn}", pronoun || DEFAULT_PRONOUN);
}

module.exports = { offTopicText, shortChatText, languageOf, OFFTOPIC_INTERVAL, TEXTS, SHORT_CHAT_TEXTS,
  DEFAULT_PRONOUN, HELP_START, HELP_LABEL, helpLine };
