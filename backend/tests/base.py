from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from library import services
from library.models import Book
from orgs.models import Organization, OrgStatus, OrgType, Plan

PWD = "Kutubxona-2026!"


class Base(TestCase):
    def setUp(self):
        self.sent = []
        patcher = mock.patch("bot.telegram.api", side_effect=self._fake_api)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.org = self.make_org("Test maktab", "TM")
        self.admin = self.make_user("t.admin", self.org, admin=True)
        self.lib = self.make_user("t.lib", self.org, lib=True)
        self.owner = self.make_user("owner", None, sa=True)

    def _fake_api(self, method, **payload):
        self.sent.append((method, payload))
        if method == "sendMessage":
            return {"message_id": len(self.sent)}
        return True

    def messages(self, chat_id=None):
        return [p["text"] for m, p in self.sent if m == "sendMessage" and (chat_id is None or p["chat_id"] == chat_id)]

    def make_org(self, name, code, plan=Plan.STANDARD, type=OrgType.SCHOOL):
        org = Organization.objects.create(name=name, code=code, type=type, region="Toshkent sh.",
                                          district="Olmazor", plan=plan, status=OrgStatus.ACTIVE,
                                          expires_at=timezone.localdate() + timedelta(days=200))
        org.get_settings()
        return org

    def make_user(self, login, org, admin=False, lib=False, sa=False):
        u = User(username=login, full_name=login.title(), org=org, is_org_admin=admin, is_librarian=lib,
                 is_platform_admin=sa, must_change_password=False)
        u.set_password(PWD)
        u.save()
        return u

    def client_for(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def book(self, title="O'tkan kunlar", copies=1, org=None, user=None):
        org = org or self.org
        b = Book.objects.create(org=org, title=title, authors="A. Qodiriy", genre="Roman")
        services.add_copies(user or self.lib, b, count=copies)
        return b

    def member(self, name="Dilnoza Aliyeva", user=None):
        return services.register_member(user or self.lib, name, group="9-A")

    def backdate(self, loan, days_overdue):
        from library.models import Loan

        Loan.objects.filter(pk=loan.pk).update(due_date=timezone.localdate() - timedelta(days=days_overdue))
        loan.refresh_from_db()
        return loan
