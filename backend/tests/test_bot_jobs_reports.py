import json
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bot.handlers import handle_update
from bot.webapp import sign_init_data, verify_init_data
from library import jobs, services
from library.models import Loan, Member, RatingSession, Review, ReviewStatus
from orgs.models import Plan

from .base import Base

TOKEN = "123456:TEST"
CHAT = 5001


def msg(text, chat=CHAT):
    return {"update_id": 1, "message": {"message_id": 1, "chat": {"id": chat, "type": "private"}, "text": text}}


def cb(data, chat=CHAT):
    return {"update_id": 2, "callback_query": {"id": "c1", "from": {"id": chat}, "data": data,
                                               "message": {"chat": {"id": chat}}}}


class BotTests(Base):
    def setUp(self):
        super().setUp()
        self.m = self.member()
        self.b = self.book(copies=1)

    def test_link_with_one_time_code(self):
        """FR-09."""
        code = self.m.link_code
        handle_update(msg(f"/start {code}"))
        self.m.refresh_from_db()
        self.assertEqual(self.m.telegram_chat_id, CHAT)
        self.assertEqual(self.m.link_code, "")
        self.assertIn("ulandi", self.messages(CHAT)[-1])
        handle_update(msg(f"/start {code}", chat=7777))
        self.assertIn("noto'g'ri", self.messages(7777)[-1])

    def test_loans_search_and_reserve(self):
        Member.objects.filter(pk=self.m.pk).update(telegram_chat_id=CHAT)
        other = self.member("Boshqa O'quvchi")
        services.lend(self.lib, other.card_number, self.b.copies.first().barcode)
        handle_update(msg("📚 Qarzlarim"))
        self.assertIn("Qo'lingizda kitob yo'q", self.messages(CHAT)[-1])
        handle_update(msg("kunlar"))
        self.assertIn("O&#x27;tkan kunlar", self.messages(CHAT)[-1])
        handle_update(cb(f"res:{self.b.id}"))
        self.assertIn("band qilindi", self.messages(CHAT)[-1])
        handle_update(msg("/bandlarim"))
        self.assertIn("navbatda: 1", self.messages(CHAT)[-1])

    def test_rating_flow_after_return(self):
        """UC-02 5-qadam va FR-10: qaytarilgach botda 5 mezon bo'yicha baholash."""
        Member.objects.filter(pk=self.m.pk).update(telegram_chat_id=CHAT)
        bc = self.b.copies.first().barcode
        services.lend(self.lib, self.m.card_number, bc)
        with self.captureOnCommitCallbacks(execute=True):
            r = services.return_copy(self.lib, bc)
        self.assertTrue(r["rating_requested"])
        s = RatingSession.objects.get()
        self.assertIn("1/5", self.messages(CHAT)[-1])
        for n in (5, 4, 5, 4):
            handle_update(cb(f"rate:{s.id}:{n}"))
        self.assertIn("5/5", self.messages(CHAT)[-1])
        handle_update(cb(f"rate:{s.id}:3"))
        self.assertIn("sharh yozing", self.messages(CHAT)[-1])
        handle_update(msg("Juda yoqdi"))
        rv = Review.objects.get()
        self.assertEqual((rv.scores, rv.text, rv.status), ([5, 4, 5, 4, 3], "Juda yoqdi", ReviewStatus.PENDING))
        # boshqa chat bu sessiyani ishlata olmaydi
        handle_update(cb(f"rate:{s.id}:5", chat=999))
        self.assertEqual(Review.objects.count(), 1)

    def test_loan_notification_sent(self):
        Member.objects.filter(pk=self.m.pk).update(telegram_chat_id=CHAT)
        with self.captureOnCommitCallbacks(execute=True):
            services.lend(self.lib, self.m.card_number, self.b.copies.first().barcode)
        self.assertIn("sizga berildi", self.messages(CHAT)[-1])


@override_settings(TELEGRAM_BOT_TOKEN=TOKEN)
class MiniAppTests(Base):
    def init(self, user_id=CHAT, age=0):
        return sign_init_data({"auth_date": str(int(time.time()) - age), "query_id": "q",
                               "user": json.dumps({"id": user_id, "first_name": "D"})}, TOKEN)

    def test_verify(self):
        self.assertEqual(verify_init_data(self.init())["id"], CHAT)
        self.assertIsNone(verify_init_data(self.init().replace("first_name", "first_nam")))
        self.assertIsNone(verify_init_data(self.init(age=200000)))
        self.assertIsNone(verify_init_data(self.init(), token="other:token"))

    def test_api(self):
        m = self.member()
        Member.objects.filter(pk=m.pk).update(telegram_chat_id=CHAT)
        b = self.book(copies=1)
        c = APIClient()
        self.assertEqual(c.get("/api/miniapp/me").status_code, 401)
        h = {"HTTP_X_TELEGRAM_INIT_DATA": self.init()}
        self.assertEqual(c.get("/api/miniapp/me", **h).json()["card_number"], m.card_number)
        self.assertEqual(len(c.get("/api/miniapp/books?q=kun", **h).json()), 1)
        r = c.post(f"/api/miniapp/books/{b.id}/reserve", **h)
        self.assertEqual(r.status_code, 201)
        self.assertTrue(c.get(f"/api/miniapp/books/{b.id}", **h).json()["reserved"])
        self.assertEqual(c.get("/api/miniapp/me", **{"HTTP_X_TELEGRAM_INIT_DATA": self.init(4242)}).status_code, 403)


class JobTests(Base):
    def test_should_remind(self):
        self.assertEqual([d for d in range(-15, 5) if jobs.should_remind(d, 2)], [-14, -7, -1, 0, 2])

    def test_send_reminders_once_per_day(self):
        """FR-08."""
        m = self.member()
        Member.objects.filter(pk=m.pk).update(telegram_chat_id=CHAT)
        b = self.book()
        loan = services.lend(self.lib, m.card_number, b.copies.first().barcode)
        Loan.objects.filter(pk=loan.pk).update(due_date=timezone.localdate() + timedelta(days=2))
        self.assertEqual(jobs.send_reminders(), 1)
        self.assertIn("2 kun qoldi", self.messages(CHAT)[-1])
        self.assertEqual(jobs.send_reminders(), 0)
        self.backdate(loan, 1)
        self.assertEqual(jobs.send_reminders(timezone.localdate() + timedelta(days=0)), 0)  # bugun yuborilgan
        Loan.objects.filter(pk=loan.pk).update(last_reminder_on=None)
        self.assertEqual(jobs.send_reminders(), 1)
        self.assertIn("kun oldin tugagan", self.messages(CHAT)[-1])

    def test_backup_keeps_30_days(self):
        """NFR-04."""
        with tempfile.TemporaryDirectory() as d, override_settings(BACKUP_DIR=Path(d)):
            from django.db import connection

            if connection.vendor != "sqlite":
                self.skipTest("pg_dump testi docker'da tekshiriladi")
            now = timezone.make_aware(datetime(2026, 11, 29, 2, 0))
            for i in range(1, 40):
                (Path(d) / f"smartlibrary-{(now - timedelta(days=i)):%Y%m%d}.sqlite3").write_text("x")
            # test bazasi xotirada bo'lishi mumkin, shuning uchun nusxalashni soxta fayl bilan almashtiramiz
            from unittest import mock

            with mock.patch("library.jobs.shutil.copy2", lambda src, dst: Path(dst).write_text("db")):
                jobs.backup(now)
            files = sorted(p.name for p in Path(d).iterdir())
            self.assertEqual(len(files), 30)
            self.assertIn("smartlibrary-20261129.sqlite3", files)
            self.assertNotIn("smartlibrary-20261030.sqlite3", files)


class ReportTests(Base):
    def setUp(self):
        super().setUp()
        b = self.book(copies=2)
        m = self.member()
        bc1, bc2 = b.copies.values_list("barcode", flat=True)
        loan = services.lend(self.lib, m.card_number, bc1)
        self.backdate(loan, 5)
        loan2 = services.lend(self.lib, self.member("Ikkinchi").card_number, bc2)
        services.return_copy(self.lib, loan2.copy.barcode)

    def test_reports_json(self):
        a = self.client_for(self.admin)
        d = a.get("/api/reports/debtors").json()
        self.assertEqual(len(d["rows"]), 1)
        self.assertEqual(d["rows"][0][-1], 5)
        self.assertEqual(a.get("/api/reports/popular").json()["rows"][0][3], 2)
        self.assertEqual(len(a.get("/api/reports/rating").json()["rows"]), 1)
        monthly = a.get("/api/reports/monthly").json()["rows"]
        self.assertEqual(len(monthly), 12)
        self.assertEqual(monthly[-1][1], 2)
        self.assertEqual(self.client_for(self.lib).get("/api/reports/debtors").status_code, 403)

    def test_exports(self):
        a = self.client_for(self.admin)
        x = a.get("/api/reports/debtors?format=xlsx")
        self.assertEqual(x.status_code, 200)
        self.assertTrue(x.content.startswith(b"PK"))
        p = a.get("/api/reports/popular?format=pdf")
        self.assertTrue(p.content.startswith(b"%PDF"))
        self.assertTrue(a.get("/api/reports/data-export").content.startswith(b"PK"))

    def test_basic_plan_no_export_but_data_export(self):
        self.org.plan = Plan.BASIC
        self.org.type = "private_school"
        self.org.save()
        a = self.client_for(self.admin)
        self.assertEqual(a.get("/api/reports/debtors?format=xlsx").status_code, 403)
        self.assertEqual(a.get("/api/reports/debtors").status_code, 200)
        self.assertEqual(a.get("/api/reports/data-export").status_code, 200)

    def test_dashboard_and_audit(self):
        d = self.client_for(self.lib).get("/api/dashboard").json()
        self.assertEqual((d["issued_today"], d["returned_today"], d["overdue"]), (2, 1, 1))
        log = self.client_for(self.admin).get("/api/audit").json()
        actions = {e["action"] for e in log}
        self.assertTrue({"loan.issued", "loan.returned", "member.created"} <= actions)
        self.assertEqual(self.client_for(self.lib).get("/api/audit").status_code, 403)
