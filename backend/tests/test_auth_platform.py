from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from audit.models import AuditLog
from orgs.models import Organization, OrgStatus

from .base import PWD, Base


class AuthTests(Base):
    def login(self, username, password):
        return APIClient().post("/api/auth/login", {"username": username, "password": password}, format="json")

    def test_login_and_me(self):
        r = self.login("t.lib", PWD)
        self.assertEqual(r.status_code, 200)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION="Token " + r.data["token"])
        me = c.get("/api/auth/me").json()
        self.assertEqual(me["roles"], ["librarian"])
        self.assertEqual(me["org"]["code"], "TM")

    def test_lockout_after_five_failures(self):
        """NFR-02: 5 marta noto'g'ri parol -> 15 daqiqa blok."""
        for _ in range(5):
            self.assertEqual(self.login("t.lib", "xato-parol").status_code, 401)
        r = self.login("t.lib", PWD)
        self.assertEqual(r.status_code, 423)
        u = User.objects.get(username="t.lib")
        self.assertGreater(u.locked_until, timezone.now() + timedelta(minutes=14))
        User.objects.filter(pk=u.pk).update(locked_until=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.login("t.lib", PWD).status_code, 200)

    def test_temp_password_must_be_changed(self):
        u = User.objects.get(username="t.lib")
        tmp = u.set_temp_password()
        u.save()
        r = self.login("t.lib", tmp)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION="Token " + r.data["token"])
        self.assertTrue(r.data["user"]["must_change_password"])
        self.assertEqual(c.get("/api/books").status_code, 403)
        r2 = c.post("/api/auth/change-password", {"old_password": tmp, "new_password": "Yangi-parol-77"},
                    format="json")
        self.assertEqual(r2.status_code, 200)
        c.credentials(HTTP_AUTHORIZATION="Token " + r2.data["token"])
        self.assertEqual(c.get("/api/books").status_code, 200)

    def test_suspended_org_cannot_login(self):
        Organization.objects.filter(pk=self.org.pk).update(status=OrgStatus.SUSPENDED)
        r = self.login("t.lib", PWD)
        self.assertEqual(r.status_code, 403)
        self.assertIn("to'xtatilgan", r.data["detail"])

    def test_token_rejected_after_suspension(self):
        token = self.login("t.lib", PWD).data["token"]
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION="Token " + token)
        self.client_for(self.owner).post(f"/api/platform/orgs/{self.org.id}/set-status", {"status": "suspended"},
                                         format="json")
        self.assertEqual(c.get("/api/books").status_code, 401)


class PlatformTests(Base):
    def org_payload(self, **kw):
        d = {"name": "21-maktab", "code": "21m", "type": "school", "region": "Toshkent sh.", "district": "Olmazor",
             "phone": "90 123 45 67", "plan": "standard", "expires_at": "2027-07-01",
             "admin_full_name": "Malika Karimova", "admin_username": "21m.admin"}
        d.update(kw)
        return d

    def test_create_org_with_first_admin(self):
        """FR-13, FR-14, UC-03."""
        r = self.client_for(self.owner).post("/api/platform/orgs", self.org_payload(), format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["status"], "trial")
        self.assertEqual(r.data["code"], "21M")
        tmp = r.data["admin"]["temp_password"]
        admin = User.objects.get(username="21m.admin")
        self.assertTrue(admin.is_org_admin and admin.must_change_password)
        self.assertTrue(admin.check_password(tmp))
        self.assertNotEqual(admin.password, tmp)  # xeshlangan
        self.assertTrue(AuditLog.objects.filter(action="org.created", platform_visible=True).exists())
        # parol keyin hech qayerda ko'rinmaydi
        detail = self.client_for(self.owner).get(f"/api/platform/orgs/{r.data['id']}").json()
        self.assertNotIn(tmp, str(detail))

    def test_school_only_standard_and_unique_code(self):
        c = self.client_for(self.owner)
        r = c.post("/api/platform/orgs", self.org_payload(plan="basic"), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("Standart", r.data["detail"])
        r = c.post("/api/platform/orgs", self.org_payload(code="TM"), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("band", r.data["detail"])
        r = c.post("/api/platform/orgs", self.org_payload(admin_username="t.lib"), format="json")
        self.assertEqual(r.status_code, 400)

    def test_extend_and_change_plan(self):
        c = self.client_for(self.owner)
        org = self.make_org("Kollej", "KOL", type="college")
        old = org.expires_at
        r = c.post(f"/api/platform/orgs/{org.id}/extend", {"days": 30}, format="json")
        self.assertEqual(r.data["expires_at"], str(old + timedelta(days=30)))
        self.assertEqual(c.post(f"/api/platform/orgs/{org.id}/change-plan", {"plan": "premium"},
                                format="json").status_code, 200)
        self.assertEqual(c.post(f"/api/platform/orgs/{self.org.id}/change-plan", {"plan": "premium"},
                                format="json").status_code, 400)

    def test_superadmin_sees_only_counts(self):
        """NFR-03: super-admin o'quvchi ma'lumotini ko'rmaydi."""
        m = self.member("Maxfiy Ism")
        c = self.client_for(self.owner)
        self.assertEqual(c.get("/api/members").status_code, 403)
        self.assertEqual(c.get(f"/api/members/{m.id}").status_code, 403)
        detail = c.get(f"/api/platform/orgs/{self.org.id}").json()
        self.assertEqual(detail["stats"]["members"], 1)
        self.assertNotIn("Maxfiy", str(detail))
        self.assertNotIn("Maxfiy", str(c.get("/api/platform/log").json()))
        self.assertNotIn("Maxfiy", str(c.get("/api/platform/orgs").json()))

    def test_reset_admin_password(self):
        c = self.client_for(self.owner)
        r = c.post(f"/api/platform/orgs/{self.org.id}/admins/{self.admin.id}/reset-password")
        self.assertEqual(r.status_code, 200)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(r.data["temp_password"]))
        self.assertTrue(self.admin.must_change_password)

    def test_org_admin_cannot_use_platform_api(self):
        self.assertEqual(self.client_for(self.admin).get("/api/platform/orgs").status_code, 403)

    def test_tickets(self):
        """FR-16."""
        a = self.client_for(self.admin)
        r = a.post("/api/tickets", {"subject": "Tarif", "text": "Premiumga o'tmoqchimiz"}, format="json")
        self.assertEqual(r.status_code, 201)
        tid = r.data["id"]
        s = self.client_for(self.owner)
        self.assertEqual(len(s.get("/api/tickets").json()), 1)
        r = s.post(f"/api/tickets/{tid}/reply", {"text": "Bog'lanamiz"}, format="json")
        self.assertEqual(r.data["status"], "answered")
        other = self.make_user("b.admin", self.make_org("Boshqa", "BSH"), admin=True)
        self.assertEqual(self.client_for(other).get(f"/api/tickets/{tid}").status_code, 404)

    def test_plan_limits_and_stats(self):
        c = self.client_for(self.owner)
        plans = c.get("/api/platform/plans").json()
        self.assertEqual([p["plan"] for p in plans], ["basic", "standard", "premium"])
        self.assertEqual(c.patch("/api/platform/plans/basic", {"max_members": 2}, format="json").status_code, 200)
        self.assertEqual(c.get("/api/platform/stats").json()["orgs"], 1)


class StaffTests(Base):
    def test_admin_adds_staff_and_resets_password(self):
        """FR-11."""
        c = self.client_for(self.admin)
        r = c.post("/api/staff", {"username": "yangi.lib", "full_name": "Yangi Xodim", "is_librarian": True},
                   format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertTrue(r.data["temp_password"])
        uid = r.data["id"]
        self.assertNotIn("temp_password", c.get(f"/api/staff/{uid}").json())
        r = c.post(f"/api/staff/{uid}/reset-password")
        self.assertTrue(User.objects.get(pk=uid).check_password(r.data["temp_password"]))
        self.assertEqual(c.patch(f"/api/staff/{self.admin.id}", {"is_active": False}, format="json").status_code, 400)

    def test_librarian_cannot_manage_staff_or_settings(self):
        c = self.client_for(self.lib)
        self.assertEqual(c.get("/api/staff").status_code, 403)
        self.assertEqual(c.get("/api/settings").status_code, 200)
        self.assertEqual(c.patch("/api/settings", {"loan_days": 7}, format="json").status_code, 403)
        a = self.client_for(self.admin)
        self.assertEqual(a.patch("/api/settings", {"loan_days": 7}, format="json").json()["loan_days"], 7)
        self.assertTrue(AuditLog.objects.filter(action="settings.updated").exists())

    def test_both_roles_on_one_account(self):
        both = self.make_user("ikki.rol", self.org, admin=True, lib=True)
        c = self.client_for(both)
        self.assertEqual(c.get("/api/staff").status_code, 200)
        b = self.book()
        m = self.member()
        r = c.post("/api/loans/lend", {"card": m.card_number, "barcode": b.copies.first().barcode}, format="json")
        self.assertEqual(r.status_code, 201)
