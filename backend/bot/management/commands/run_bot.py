import logging
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from bot import telegram
from bot.handlers import handle_update

logger = logging.getLogger("smartlibrary.bot")


class Command(BaseCommand):
    help = "Telegram botni long polling rejimida ishga tushiradi"

    def handle(self, *args, **opts):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError("TELEGRAM_BOT_TOKEN o'rnatilmagan")
        telegram.api("deleteWebhook")
        telegram.api("setMyCommands", commands=[
            {"command": "qarzlarim", "description": "Qo'limdagi kitoblar va jarimalar"},
            {"command": "bandlarim", "description": "Band qilgan kitoblarim"},
            {"command": "qidir", "description": "Kitob qidirish: /qidir nomi"},
            {"command": "yordam", "description": "Yordam"},
        ])
        self.stdout.write("Bot ishga tushdi")
        offset = None
        while True:
            payload = {"timeout": 30, "allowed_updates": ["message", "callback_query"], "_timeout": 40}
            if offset is not None:
                payload["offset"] = offset
            updates = telegram.api("getUpdates", **payload)
            if updates is None:
                time.sleep(5)
                continue
            for u in updates:
                offset = u["update_id"] + 1
                handle_update(u)
