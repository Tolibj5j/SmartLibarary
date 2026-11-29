import logging
import time

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import close_old_connections
from django.utils import timezone

from library import jobs

logger = logging.getLogger("smartlibrary.jobs")


class Command(BaseCommand):
    help = "Kunlik ishlarni (eslatma, zaxira nusxa) belgilangan soatda bajaradi"

    def handle(self, *args, **opts):
        last = {"daily": None, "backup": None}
        self.stdout.write(f"Rejalashtiruvchi: eslatmalar {settings.REMINDER_HOUR}:00, zaxira {settings.BACKUP_HOUR}:00")
        while True:
            now = timezone.localtime()
            today = now.date()
            close_old_connections()
            try:
                if now.hour >= settings.REMINDER_HOUR and last["daily"] != today:
                    jobs.daily(today)
                    last["daily"] = today
                if now.hour >= settings.BACKUP_HOUR and last["backup"] != today:
                    if not list(settings.BACKUP_DIR.glob(f"smartlibrary-{today:%Y%m%d}.*")):
                        jobs.backup(now)
                    last["backup"] = today
            except Exception:
                logger.exception("Rejalashtirilgan ish bajarilmadi")
            time.sleep(60)
