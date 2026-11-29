"""Har ishga tushishda bajariladi (Render'da shell yo'q). Takror chaqirilsa zarar qilmaydi.

- INITIAL_ADMIN_USERNAME + INITIAL_ADMIN_PASSWORD: super-admin hali yo'q bo'lsa yaratadi.
  Parol vaqtinchalik hisoblanadi: birinchi kirishda almashtirish so'raladi.
- DEMO_PASSWORD: demo muassasa hali yo'q bo'lsa uydirma ma'lumotlar yaratadi.
- TELEGRAM_BOT_TOKEN + TELEGRAM_WEBHOOK_SECRET: bot webhook'ini shu saytga ulaydi.
"""
import os

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from accounts.models import User
from audit.services import log


class Command(BaseCommand):
    help = "Birinchi super-admin, demo ma'lumot va Telegram webhook'ni sozlaydi"

    def handle(self, *args, **opts):
        login = os.environ.get("INITIAL_ADMIN_USERNAME", "").strip().lower()
        pwd = os.environ.get("INITIAL_ADMIN_PASSWORD", "")
        if login and pwd and not User.objects.filter(is_platform_admin=True).exists():
            if User.objects.filter(username=login).exists():
                self.stderr.write(f"«{login}» logini band, super-admin yaratilmadi")
            else:
                u = User(username=login, full_name="Asosiy super-admin", is_platform_admin=True,
                         must_change_password=True)
                u.set_password(pwd)
                u.save()
                log(None, "sa.created", f"Super-admin yaratildi (bootstrap): {login}", platform=True)
                self.stdout.write(f"Super-admin yaratildi: {login}")

        demo = os.environ.get("DEMO_PASSWORD", "")
        if demo:
            from orgs.models import Organization

            if not Organization.objects.filter(code="DEMO").exists():
                call_command("seed_demo", password=demo)

        if settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_WEBHOOK_SECRET and \
                settings.PUBLIC_BASE_URL.startswith("https://"):
            from bot import telegram

            ok = telegram.api("setWebhook", url=f"{settings.PUBLIC_BASE_URL}/api/telegram/webhook",
                              secret_token=settings.TELEGRAM_WEBHOOK_SECRET,
                              allowed_updates=["message", "callback_query"])
            telegram.api("setMyCommands", commands=[
                {"command": "qarzlarim", "description": "Qo'limdagi kitoblar va jarimalar"},
                {"command": "bandlarim", "description": "Band qilgan kitoblarim"},
                {"command": "qidir", "description": "Kitob qidirish: /qidir nomi"},
                {"command": "yordam", "description": "Yordam"},
            ])
            telegram.api("setChatMenuButton", menu_button={
                "type": "web_app", "text": "Katalog", "web_app": {"url": f"{settings.PUBLIC_BASE_URL}/miniapp/"}})
            self.stdout.write("Telegram webhook ulandi" if ok else "Telegram webhook ulanmadi (tokenni tekshiring)")
