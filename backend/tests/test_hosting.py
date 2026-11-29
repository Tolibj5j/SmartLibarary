import json
import os
from unittest import mock

from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APIClient

from accounts.models import User
from library.models import Member
from orgs.models import Organization

from .base import Base


class HostingHooksTests(Base):
    @override_settings(TELEGRAM_WEBHOOK_SECRET="s3cret")
    def test_webhook_requires_secret_and_handles_update(self):
        m = self.member()
        c = APIClient()
        upd = {"update_id": 1, "message": {"message_id": 1, "chat": {"id": 77, "type": "private"},
                                           "text": f"/start {m.link_code}"}}
        r = c.post("/api/telegram/webhook", json.dumps(upd), content_type="application/json")
        self.assertEqual(r.status_code, 403)
        r = c.post("/api/telegram/webhook", json.dumps(upd), content_type="application/json",
                   HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN="s3cret")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Member.objects.get(pk=m.pk).telegram_chat_id, 77)

    def test_hooks_disabled_without_secrets(self):
        c = APIClient()
        self.assertEqual(c.post("/api/telegram/webhook", "{}", content_type="application/json").status_code, 404)
        self.assertEqual(c.get("/api/cron/daily?key=x").status_code, 404)

    @override_settings(CRON_SECRET="k")
    def test_cron(self):
        c = APIClient()
        self.assertEqual(c.get("/api/cron/daily?key=no").status_code, 403)
        r = c.get("/api/cron/daily", HTTP_X_CRON_KEY="k")
        self.assertEqual(r.json(), {"reminders": 0, "expired_holds": 0})


class BootstrapTests(Base):
    def test_creates_superadmin_once_and_demo(self):
        User.objects.filter(is_platform_admin=True).delete()
        env = {"INITIAL_ADMIN_USERNAME": "Owner2", "INITIAL_ADMIN_PASSWORD": "Boshlangich-77",
               "DEMO_PASSWORD": "Demo-parol-2026"}
        with mock.patch.dict(os.environ, env):
            call_command("bootstrap")
            call_command("bootstrap")  # takror chaqirish xato bermaydi
        u = User.objects.get(username="owner2")
        self.assertTrue(u.is_platform_admin and u.must_change_password)
        self.assertTrue(u.check_password("Boshlangich-77"))
        self.assertEqual(Organization.objects.filter(code="DEMO").count(), 1)
        self.assertEqual(User.objects.filter(is_platform_admin=True).count(), 2)  # owner2 + demo.owner

    @override_settings(TELEGRAM_BOT_TOKEN="1:x", TELEGRAM_WEBHOOK_SECRET="abc",
                       PUBLIC_BASE_URL="https://smartlibrary.onrender.com")
    def test_sets_webhook(self):
        call_command("bootstrap")
        hook = [p for m, p in self.sent if m == "setWebhook"][0]
        self.assertEqual(hook["url"], "https://smartlibrary.onrender.com/api/telegram/webhook")
        self.assertEqual(hook["secret_token"], "abc")
