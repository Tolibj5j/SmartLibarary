from datetime import timedelta

from django.utils import timezone

from library import services
from library.models import Copy, CopyStatus, Loan, Penalty, Reservation, ReservationStatus
from orgs.models import FineType, Plan, PlanLimit

from .base import Base


class LendingTests(Base):
    def setUp(self):
        super().setUp()
        self.c = self.client_for(self.lib)
        self.b = self.book(copies=3)
        self.m = self.member()

    def lend(self, card, barcode):
        return self.c.post("/api/loans/lend", {"card": card, "barcode": barcode}, format="json")

    def barcodes(self, book=None):
        return list((book or self.b).copies.values_list("barcode", flat=True))

    def test_lend_sets_due_date_from_settings(self):
        """FR-03."""
        r = self.lend(self.m.card_number, self.barcodes()[0])
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["due_date"], str(timezone.localdate() + timedelta(days=14)))
        self.assertEqual(Copy.objects.get(barcode=self.barcodes()[0]).status, CopyStatus.LOANED)

    def test_errors(self):
        self.assertEqual(self.lend("9999", self.barcodes()[0]).status_code, 404)
        self.assertEqual(self.lend(self.m.card_number, "NOPE").status_code, 404)
        self.lend(self.m.card_number, self.barcodes()[0])
        m2 = self.member("Bobur T")
        r = self.lend(m2.card_number, self.barcodes()[0])
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["code"], "copy_loaned")

    def test_limit_three_books(self):
        """FR-04: limit 3 kitob."""
        b2 = self.book("Alpomish", copies=1)
        for bc in self.barcodes():
            self.assertEqual(self.lend(self.m.card_number, bc).status_code, 201)
        r = self.lend(self.m.card_number, self.barcodes(b2)[0])
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["code"], "limit")

    def test_overdue_blocks_new_loan(self):
        """FR-04: muddati o'tgan kitobi bor o'quvchiga berilmaydi."""
        r = self.lend(self.m.card_number, self.barcodes()[0])
        self.backdate(Loan.objects.get(pk=r.data["id"]), 1)
        r = self.lend(self.m.card_number, self.barcodes()[1])
        self.assertEqual(r.data["code"], "overdue")
        chk = self.c.get(f"/api/loans/check?card={self.m.card_number}").json()
        self.assertFalse(chk["can_borrow"])

    def test_return_on_time_no_penalty(self):
        self.lend(self.m.card_number, self.barcodes()[0])
        r = self.c.post("/api/loans/return", {"barcode": self.barcodes()[0]}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.data["penalty"])
        self.assertEqual(Copy.objects.get(barcode=self.barcodes()[0]).status, CopyStatus.AVAILABLE)
        r = self.c.post("/api/loans/return", {"barcode": self.barcodes()[0]}, format="json")
        self.assertEqual(r.data["code"], "not_loaned")

    def test_points_rule(self):
        """FR-07: 1-3 kun -> 1, 4-7 -> 2, 8+ -> 3 ball (standart)."""
        for days, pts in [(1, 1), (3, 1), (4, 2), (7, 2), (8, 3), (30, 3)]:
            loan = services.lend(self.lib, self.m.card_number, self.barcodes()[0])
            self.backdate(loan, days)
            res = services.return_copy(self.lib, self.barcodes()[0])
            self.assertEqual((res["penalty"].days_late, res["penalty"].points, res["penalty"].amount),
                             (days, pts, 0))

    def test_money_and_none_modes(self):
        s = self.org.get_settings()
        s.fine_type = FineType.BOTH
        s.fine_per_day = 500
        s.save()
        loan = services.lend(self.lib, self.m.card_number, self.barcodes()[0])
        self.backdate(loan, 4)
        p = services.return_copy(self.lib, self.barcodes()[0])["penalty"]
        self.assertEqual((p.points, p.amount), (2, 2000))
        s.fine_type = FineType.NONE
        s.save()
        loan = services.lend(self.lib, self.m.card_number, self.barcodes()[0])
        self.backdate(loan, 4)
        self.assertIsNone(services.return_copy(self.lib, self.barcodes()[0])["penalty"])

    def test_pay_and_forgive_permissions(self):
        s = self.org.get_settings()
        s.fine_type = FineType.MONEY
        s.save()
        for bc in self.barcodes()[:2]:
            loan = services.lend(self.lib, self.m.card_number, bc)
            self.backdate(loan, 2)
            services.return_copy(self.lib, bc)
        p1, p2 = Penalty.objects.order_by("id")
        self.assertEqual(self.c.post(f"/api/penalties/{p1.id}/pay").status_code, 200)
        self.assertEqual(self.c.post(f"/api/penalties/{p2.id}/forgive").status_code, 403)
        a = self.client_for(self.admin)
        self.assertEqual(a.post(f"/api/penalties/{p2.id}/forgive", {"reason": "Kasal edi"},
                                format="json").status_code, 200)
        self.assertEqual(a.post(f"/api/penalties/{p1.id}/forgive").status_code, 400)  # to'langan

    def test_admin_cannot_lend(self):
        r = self.client_for(self.admin).post("/api/loans/lend", {"card": self.m.card_number,
                                                                 "barcode": self.barcodes()[0]}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_tenant_isolation(self):
        other_org = self.make_org("Boshqa", "BSH")
        other_lib = self.make_user("b.lib", other_org, lib=True)
        ob = self.book("Maxfiy kitob", org=other_org, user=other_lib)
        self.member("Begona 1", user=other_lib)
        om = self.member("Begona", user=other_lib)  # karta #1002 faqat boshqa muassasada bor
        self.assertEqual(self.c.get(f"/api/books/{ob.id}").status_code, 404)
        self.assertEqual(self.c.get(f"/api/members/{om.id}").status_code, 404)
        titles = [b["title"] for b in self.c.get("/api/books").json()["results"]]
        self.assertNotIn("Maxfiy kitob", titles)
        self.assertEqual(self.lend(om.card_number, self.barcodes()[0]).status_code, 404)
        self.assertEqual(self.lend(self.m.card_number, ob.copies.first().barcode).status_code, 404)


class CatalogTests(Base):
    def test_create_book_with_copies_and_search(self):
        """FR-01, FR-05."""
        c = self.client_for(self.lib)
        r = c.post("/api/books", {"title": "Ikki eshik orasi", "authors": "O'tkir Hoshimov",
                                  "isbn": "978-9943-01-234-5", "genre": "Roman", "copies": 2}, format="json")
        # tekshiruv raqami noto'g'ri ISBN rad etiladi
        self.assertEqual(r.status_code, 400)
        r = c.post("/api/books", {"title": "Ikki eshik orasi", "authors": "O'tkir Hoshimov",
                                  "isbn": "9780306406157", "genre": "Roman", "copies": 2}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["copies"], ["TM00001", "TM00002"])
        for q in ("eshik", "hoshimov", "9780306406157", "roman"):
            res = c.get(f"/api/books?q={q}").json()["results"]
            self.assertEqual(len(res), 1, q)
            self.assertEqual(res[0]["available"], 2)
        r = c.post("/api/books", {"title": "Dublikat", "isbn": "9780306406157"}, format="json")
        self.assertEqual(r.data["code"], "isbn_exists")
        bid = res[0]["id"]
        r = c.post(f"/api/books/{bid}/copies", {"barcodes": ["INV-1", "INV-2"]}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(c.get(f"/api/copies/{r.data[0]['id']}/label").status_code, 200)

    def test_plan_copy_and_member_limits(self):
        self.org.plan = Plan.BASIC
        self.org.save()
        PlanLimit.objects.update_or_create(plan=Plan.BASIC, defaults={"max_copies": 2, "max_members": 1})
        c = self.client_for(self.lib)
        r = c.post("/api/books", {"title": "Katta", "copies": 3}, format="json")
        self.assertEqual(r.data["code"], "plan_limit")
        from library.models import Book

        self.assertFalse(Book.objects.filter(title="Katta").exists())  # tranzaksiya bekor qilindi
        self.member()
        r = c.post("/api/members", {"full_name": "Ikkinchi"}, format="json")
        self.assertEqual(r.data["code"], "plan_limit")

    def test_member_card_and_link_code(self):
        """FR-02, FR-09."""
        c = self.client_for(self.lib)
        r = c.post("/api/members", {"full_name": "Aziza Rahimova", "group": "10-A"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["card_number"], "1001")
        self.assertEqual(len(r.data["link_code"]), 8)
        card = c.get(f"/api/members/{r.data['id']}/card")
        self.assertEqual(card["Content-Type"], "image/svg+xml")
        new = c.post(f"/api/members/{r.data['id']}/link-code").json()["link_code"]
        self.assertNotEqual(new, r.data["link_code"])
        self.assertEqual(c.post("/api/members", {"full_name": "B"}, format="json").data["card_number"], "1002")

    def test_excel_import(self):
        import io

        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(["Nomi", "Muallif", "ISBN", "Janr", "Nusxa"])
        ws.append(["Alpomish", "Xalq", "", "Doston", 2])
        ws.append(["Fizika 9", "Darslik", "9780306406157", "Darslik", 3])
        ws.append(["", "", "", "", ""])
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        buf.name = "k.xlsx"
        r = self.client_for(self.lib).post("/api/books/import", {"file": buf}, format="multipart")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data["books_created"], r.data["copies_added"]), (2, 5))


class ReservationTests(Base):
    def setUp(self):
        super().setUp()
        self.b = self.book(copies=1)
        self.bc = self.b.copies.first().barcode
        self.m1 = self.member("Birinchi")
        self.m2 = self.member("Ikkinchi")
        self.m2.telegram_chat_id = 222
        self.m2.save()

    def test_queue_hold_and_notification(self):
        """FR-06: qaytarilganda navbatdagiga band qilinadi va xabar boradi."""
        services.lend(self.lib, self.m1.card_number, self.bc)
        r = services.reserve(self.m2, self.b)
        self.assertEqual(r.status, ReservationStatus.WAITING)
        with self.captureOnCommitCallbacks(execute=True):
            res = services.return_copy(self.lib, self.bc)
        self.assertEqual(res["next_reservation"].member, self.m2)
        self.assertEqual(Copy.objects.get(barcode=self.bc).status, CopyStatus.HELD)
        self.assertTrue(any("tayyor" in t for t in self.messages(222)))
        m3 = self.member("Uchinchi")
        with self.assertRaisesMessage(Exception, "boshqa o'quvchi uchun band"):
            services.lend(self.lib, m3.card_number, self.bc)
        loan = services.lend(self.lib, self.m2.card_number, self.bc)
        self.assertEqual(loan.member, self.m2)
        r.refresh_from_db()
        self.assertEqual(r.status, ReservationStatus.FULFILLED)

    def test_duplicate_and_expire(self):
        r = services.reserve(self.m1, self.b)
        self.assertEqual(r.status, ReservationStatus.READY)  # nusxa bo'sh edi
        with self.assertRaisesMessage(Exception, "allaqachon band"):
            services.reserve(self.m1, self.b)
        services.reserve(self.m2, self.b)
        later = timezone.localdate() + timedelta(days=10)
        self.assertEqual(services.expire_holds(later), 1)
        r.refresh_from_db()
        self.assertEqual(r.status, ReservationStatus.EXPIRED)
        self.assertEqual(Reservation.objects.get(member=self.m2).status, ReservationStatus.READY)

    def test_cancel_releases_copy(self):
        c = self.client_for(self.lib)
        r = c.post("/api/reservations", {"card": self.m1.card_number, "book": self.b.id}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(c.post(f"/api/reservations/{r.data['id']}/cancel").status_code, 200)
        self.assertEqual(Copy.objects.get(barcode=self.bc).status, CopyStatus.AVAILABLE)


class WriteOffTests(Base):
    def test_request_and_admin_approval(self):
        b = self.book(copies=2)
        bc1, bc2 = b.copies.values_list("barcode", flat=True)
        m = self.member()
        services.lend(self.lib, m.card_number, bc2)
        lc = self.client_for(self.lib)
        r1 = lc.post("/api/writeoffs", {"barcode": bc1, "reason": "damaged"}, format="json")
        r2 = lc.post("/api/writeoffs", {"barcode": bc2, "reason": "lost", "note": "O'quvchi yo'qotdi"}, format="json")
        self.assertEqual((r1.status_code, r2.status_code), (201, 201))
        self.assertEqual(lc.post(f"/api/writeoffs/{r1.data['id']}/approve").status_code, 403)
        a = self.client_for(self.admin)
        self.assertEqual(a.post(f"/api/writeoffs/{r1.data['id']}/approve").data["status"], "approved")
        self.assertEqual(a.post(f"/api/writeoffs/{r2.data['id']}/approve").data["status"], "approved")
        self.assertEqual(Copy.objects.filter(status=CopyStatus.WRITTEN_OFF).count(), 2)
        loan = Loan.objects.get(copy__barcode=bc2)
        self.assertTrue(loan.lost and loan.returned_at)
        self.assertEqual(a.post(f"/api/writeoffs/{r1.data['id']}/reject").status_code, 400)


class ReviewModerationTests(Base):
    def test_moderation(self):
        """FR-10: sharh kutubxonachi ruxsatidan keyin ko'rinadi."""
        b = self.book()
        m = self.member()
        loan = services.lend(self.lib, m.card_number, b.copies.first().barcode)
        services.return_copy(self.lib, loan.copy.barcode)
        rv = services.create_review(m, b, [5, 4, 5, 4, 5], "Zo'r")
        c = self.client_for(self.lib)
        self.assertIsNone(c.get(f"/api/books/{b.id}").json()["rating"])
        self.assertEqual(c.post(f"/api/reviews/{rv.id}/moderate", {"status": "approved"},
                                format="json").status_code, 200)
        self.assertEqual(c.get(f"/api/books/{b.id}").json()["rating"]["avg"], 4.6)
        self.assertEqual(self.client_for(self.admin).get("/api/reviews").status_code, 403)

    def test_basic_plan_has_no_reviews(self):
        self.org.plan = Plan.BASIC
        self.org.type = "private_school"
        self.org.save()
        b = self.book()
        m = self.member()
        with self.assertRaisesMessage(Exception, "tarifda"):
            services.create_review(m, b, [5, 5, 5, 5, 5])
