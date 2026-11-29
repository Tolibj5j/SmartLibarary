"""Kunlik ishlar: eslatmalar (FR-08), band qilish muddati, zaxira nusxa (NFR-04)."""
import logging
import os
import shutil
import subprocess
from datetime import datetime, timedelta

from django.conf import settings
from django.db import connection
from django.utils import timezone

from bot import notify

from .models import Loan
from .services import expire_holds

logger = logging.getLogger("smartlibrary.jobs")


def should_remind(days_left, before):
    if days_left == before or days_left == 0:
        return True
    late = -days_left
    return late == 1 or (late > 0 and late % 7 == 0)


def send_reminders(today=None):
    today = today or timezone.localdate()
    sent = 0
    qs = Loan.objects.filter(returned_at__isnull=True, member__telegram_chat_id__isnull=False,
                             member__is_active=True).exclude(last_reminder_on=today).select_related(
        "member__org", "copy__book")
    for loan in qs:
        org = loan.member.org
        if not org.can_work:
            continue
        days_left = (loan.due_date - today).days
        if not should_remind(days_left, org.get_settings().reminder_days_before):
            continue
        notify.reminder(loan, days_left)
        loan.last_reminder_on = today
        loan.save(update_fields=["last_reminder_on"])
        sent += 1
    return sent


def daily(today=None):
    expired = expire_holds(today)
    sent = send_reminders(today)
    logger.info("Kunlik ish: %s eslatma, %s band qilish muddati o'tdi", sent, expired)
    return {"reminders": sent, "expired_holds": expired}


def backup(now=None):
    """Butun bazaning zaxira nusxasi. BACKUP_KEEP_DAYS kundan eskilari o'chiriladi."""
    now = now or timezone.localtime()
    d = settings.BACKUP_DIR
    d.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y%m%d")
    db = settings.DATABASES["default"]
    if connection.vendor == "postgresql":
        target = d / f"smartlibrary-{stamp}.dump"
        env = {**os.environ, "PGPASSWORD": str(db.get("PASSWORD") or "")}
        cmd = ["pg_dump", "-Fc", "-f", str(target), "-h", str(db.get("HOST") or "localhost"),
               "-p", str(db.get("PORT") or 5432), "-U", str(db.get("USER") or "postgres"), str(db["NAME"])]
        subprocess.run(cmd, check=True, env=env, capture_output=True, timeout=3600)
    elif connection.vendor == "sqlite":
        target = d / f"smartlibrary-{stamp}.sqlite3"
        shutil.copy2(db["NAME"], target)
    else:
        raise RuntimeError(f"{connection.vendor} uchun zaxira qo'llab-quvvatlanmaydi")
    removed = prune_backups(now)
    logger.info("Zaxira nusxa: %s (%s ta eski o'chirildi)", target.name, removed)
    return target


def prune_backups(now=None):
    now = now or timezone.localtime()
    limit = (now - timedelta(days=settings.BACKUP_KEEP_DAYS)).date()
    removed = 0
    for f in settings.BACKUP_DIR.glob("smartlibrary-*"):
        try:
            day = datetime.strptime(f.name.split("-")[1].split(".")[0], "%Y%m%d").date()
        except (IndexError, ValueError):
            continue
        if day <= limit:  # bugun bilan birga oxirgi BACKUP_KEEP_DAYS kun qoladi
            f.unlink()
            removed += 1
    return removed
