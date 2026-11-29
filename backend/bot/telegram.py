"""Telegram Bot API bilan ishlash (requests orqali, qo'shimcha kutubxonasiz)."""
import logging

import requests
from django.conf import settings

logger = logging.getLogger("smartlibrary.telegram")


def api(method, **payload):
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.info("TELEGRAM_BOT_TOKEN yo'q, %s yuborilmadi", method)
        return None
    timeout = payload.pop("_timeout", 15)
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/{method}", json=payload, timeout=timeout)
        data = r.json()
    except (requests.RequestException, ValueError) as e:
        logger.warning("Telegram %s xatosi: %s", method, e)
        return None
    if not data.get("ok"):
        logger.warning("Telegram %s rad etdi: %s", method, data.get("description"))
        return None
    return data.get("result")


def inline(rows):
    """rows: [[(matn, callback_data), ...], ...]"""
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows]}


def send_message(chat_id, text, reply_markup=None):
    # Shaxsiy chat_id doim musbat. Manfiy = demo ma'lumot (seed_large), xabar yuborilmaydi.
    if not chat_id or int(chat_id) < 0:
        return None
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return api("sendMessage", **payload)


def answer_callback(callback_id, text=""):
    return api("answerCallbackQuery", callback_query_id=callback_id, text=text)
