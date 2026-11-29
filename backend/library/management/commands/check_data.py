"""Ma'lumotlar yaxlitligi va har bir muassasa uchun API tekshiruvi.

1. Qoidalar: nusxa holati berishlar bilan mos, limit va qarzdorlik qoidasi,
   jarima summasi sozlamaga mos, band qilishlar to'g'ri, muassasalar aralashmagan.
2. Har bir muassasa: admin va kutubxonachi bilan barcha asosiy endpointlar,
   bitta kitob berib-qaytarish (tekshiruvdan keyin bekor qilinadi).

Ishlatish: python manage.py check_data [--password ...] [--only CODE]
"""
import time
from collections import Counter

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Count, F, Q
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from library.models import Copy, CopyStatus, Loan, Member, Penalty, Reservation, ReservationStatus, Review
from orgs.models import Organization


def Client():
    # manage.py ichidan: ALLOWED_HOSTS'dagi host va HTTPS (prod'dagi SSL redirect uchun)
    return APIClient(SERVER_NAME="localhost", HTTP_X_FORWARDED_PROTO="https")


class Rollback(Exception):
    pass


class Command(BaseCommand):
    help = "Demo ma'lumotlar qoidalarga mosligini va har bir muassasada API ishlashini tekshiradi"

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Xodimlar paroli: login ham tekshiriladi")
        parser.add_argument("--only")

    def handle(self, *args, password=None, only=None, **opts):
        self.errors = []
        today = timezone.localdate()
        orgs = Organization.objects.order_by("id")
        if only:
            orgs = orgs.filter(code__in=[c.strip().upper() for c in only.split(",")])
        t0 = time.time()
        for org in orgs:
            n_before = len(self.errors)
            self.check_integrity(org, today)
            self.check_api(org, password)
            st = "OK" if len(self.errors) == n_before else f"{len(self.errors) - n_before} ta xato"
            self.stdout.write(f"  {org.code:7} {org.name[:45]:45} {st}")
        self.check_isolation()
        self.stdout.write(f"Tekshirildi: {orgs.count()} muassasa, {time.time() - t0:.0f}s")
        if self.errors:
            for e in self.errors[:60]:
                self.stderr.write("  XATO: " + e)
            raise CommandError(f"{len(self.errors)} ta xato topildi")
        self.stdout.write(self.style.SUCCESS("Hammasi to'g'ri"))

    def err(self, org, msg):
        self.errors.append(f"{org.code}: {msg}")

    # ---------- 1. Qoidalar ----------
    def check_integrity(self, org, today):
        s = org.get_settings()
        open_loans = Loan.objects.filter(org=org, returned_at__isnull=True)
        open_copy_ids = set(open_loans.values_list("copy_id", flat=True))
        if open_loans.count() != len(open_copy_ids):
            self.err(org, "bitta nusxa bir vaqtda ikki o'quvchida")
        for cid, st in Copy.objects.filter(org=org).values_list("id", "status"):
            if (cid in open_copy_ids) != (st == CopyStatus.LOANED):
                self.err(org, f"nusxa {cid}: holat {st}, ochiq berish {'bor' if cid in open_copy_ids else 'yoq'}")
                break
        per_member = Counter(open_loans.values_list("member_id", flat=True))
        if per_member and max(per_member.values()) > s.max_loans:
            self.err(org, f"limitdan ko'p kitob: {max(per_member.values())} > {s.max_loans}")
        # Qarzdorlik qoidasi: muddati o'tgan kitob qo'lda turganda keyin yangi kitob berilmagan
        overdue_first = {}
        for mid, due in open_loans.filter(due_date__lt=today).values_list("member_id", "due_date"):
            overdue_first[mid] = min(due, overdue_first.get(mid, due))
        for mid, due in overdue_first.items():
            if Loan.objects.filter(member_id=mid, issued_at__date__gt=due).exists():
                self.err(org, f"qarzdor o'quvchiga (id {mid}) muddat o'tgach kitob berilgan")
                break
        # Bitta nusxaning berishlari vaqt bo'yicha ustma-ust tushmasin
        last = {}
        for cid, a, b in Loan.objects.filter(org=org).order_by("copy_id", "issued_at").values_list(
                "copy_id", "issued_at", "returned_at"):
            prev = last.get(cid)
            if prev is not None and (prev is True or a < prev):
                self.err(org, f"nusxa {cid} berishlari ustma-ust")
                break
            last[cid] = b if b else True
            if b and b < a:
                self.err(org, "qaytarish sanasi berishdan oldin")
                break
        # Loanlar o'quvchi ro'yxatdan o'tishidan keyin
        if Loan.objects.filter(org=org, issued_at__lt=F("member__created_at")).exists():
            self.err(org, "o'quvchi ro'yxatdan o'tmasdan kitob olgan")
        # Jarimalar sozlamaga mos
        for p in Penalty.objects.filter(org=org).select_related("loan"):
            days = (timezone.localdate(p.loan.returned_at) - p.loan.due_date).days
            exp_pts = s.points_for(days) if s.fine_type in ("points", "both") else 0
            exp_amt = s.money_for(days) if s.fine_type in ("money", "both") else 0
            if (p.days_late, p.points, p.amount) != (days, exp_pts, exp_amt):
                self.err(org, f"jarima {p.id}: {p.days_late}/{p.points}/{p.amount}, kutilgan {days}/{exp_pts}/{exp_amt}")
                break
            if p.paid_at and p.forgiven_at:
                self.err(org, "jarima ham to'langan, ham kechirilgan")
                break
        late_no_pen = Loan.objects.filter(org=org, returned_at__isnull=False, lost=False, penalty__isnull=True)
        if s.fine_type != "none":
            for lo in late_no_pen.iterator():
                if timezone.localdate(lo.returned_at) > lo.due_date:
                    self.err(org, f"kech qaytgan berish {lo.id} uchun jarima yo'q")
                    break
        # Band qilish
        ready = Reservation.objects.filter(org=org, status=ReservationStatus.READY)
        held = set(Copy.objects.filter(org=org, status=CopyStatus.HELD).values_list("id", flat=True))
        if set(ready.values_list("held_copy_id", flat=True)) != held:
            self.err(org, "ajratilgan nusxalar va tayyor band qilishlar mos emas")
        if ready.filter(hold_until__lt=today).exists():
            self.err(org, "muddati o'tgan tayyor band qilish bor")
        for r in Reservation.objects.filter(org=org, status=ReservationStatus.WAITING).select_related("book"):
            if Copy.objects.filter(book=r.book, status=CopyStatus.AVAILABLE).exists():
                self.err(org, f"«{r.book.title}» bo'sh nusxasi bor, lekin navbat kutmoqda")
                break
        dup = Reservation.objects.filter(org=org, status__in=Reservation.ACTIVE).values("member", "book").annotate(
            n=Count("id")).filter(n__gt=1)
        if dup.exists():
            self.err(org, "bitta o'quvchi bitta kitobni ikki marta band qilgan")
        # Sharhlar: faqat qaytarilgan kitobga, tarif ruxsat bersa
        if Review.objects.filter(org=org).exists() and not org.feature("reviews"):
            self.err(org, "tarifda sharh yo'q, lekin sharhlar bor")
        if Review.objects.filter(org=org).filter(Q(loan__returned_at__isnull=True) | Q(loan__isnull=True)).exists():
            self.err(org, "qaytarilmagan kitobga sharh")
        n = Member.objects.filter(org=org).count()
        if not (100 <= n <= 500) and org.code != "DEMO":
            self.err(org, f"o'quvchilar soni {n} (100-500 bo'lishi kerak)")

    # ---------- 2. API ----------
    def check_api(self, org, password):
        admin = User.objects.filter(org=org, is_org_admin=True, is_active=True).first()
        lib = User.objects.filter(org=org, is_librarian=True, is_active=True).first()
        if not admin or not lib:
            self.err(org, "admin yoki kutubxonachi yo'q")
            return
        works = org.can_work
        if password:
            r = Client().post("/api/auth/login", {"username": lib.username, "password": password}, format="json")
            want = 200 if works else 403
            if r.status_code != want:
                self.err(org, f"login {lib.username}: {r.status_code}, kutilgan {want}")
        if not works:
            return  # to'xtatilgan / muddati o'tgan muassasa: kirish rad etilishi tekshirildi
        try:
            with transaction.atomic():
                self.api_flow(org, admin, lib)
                raise Rollback
        except Rollback:
            pass

    def api_flow(self, org, admin, lib):
        a, k = Client(), Client()
        a.force_authenticate(admin)
        k.force_authenticate(lib)

        def get(c, url, code=200, t=None):
            st = time.time()
            r = c.get(url)
            if r.status_code != code:
                self.err(org, f"GET {url}: {r.status_code} {str(getattr(r, 'data', ''))[:120]}")
            if t and time.time() - st > t:
                self.err(org, f"GET {url} sekin: {time.time() - st:.1f}s")
            return r

        for url in ("/api/dashboard", "/api/staff", "/api/settings", "/api/audit", "/api/penalties?state=open",
                    "/api/writeoffs?status=pending", "/api/tickets", "/api/reports/data-export"):
            get(a, url)
        for rep in ("debtors", "popular", "rating", "monthly", "penalties"):
            r = get(a, f"/api/reports/{rep}")
            if rep == "debtors" and r.status_code == 200:
                debt = Loan.objects.filter(org=org, returned_at__isnull=True,
                                           due_date__lt=timezone.localdate()).count()
                if len(r.json()["rows"]) != debt:
                    self.err(org, "qarzdorlar hisoboti soni mos emas")
            get(a, f"/api/reports/{rep}?format=xlsx", 200 if org.feature("export") else 403)
        get(a, "/api/reports/popular?format=pdf", 200 if org.feature("export") else 403)
        get(k, "/api/reports/debtors", 403 if not lib.is_org_admin else 200)
        books = get(k, "/api/books?q=a", t=2).json()["results"]  # NFR-01: qidiruv 2 soniyadan tez
        get(k, "/api/books?q=" + "kun", t=2)
        get(k, f"/api/books/{books[0]['id']}")
        mem = get(k, "/api/members?q=a").json()["results"]
        get(k, f"/api/members/{mem[0]['id']}")
        get(k, f"/api/members/{mem[0]['id']}/card")
        for url in ("/api/loans?state=open", "/api/loans?state=overdue", "/api/reservations", "/api/reviews",
                    "/api/penalties?state=unpaid"):
            get(k, url, 200 if url != "/api/reviews" or org.feature("reviews") else 200)
        # Qarzdor o'quvchiga berilmasligi
        od = Loan.objects.filter(org=org, returned_at__isnull=True, due_date__lt=timezone.localdate(),
                                 member__is_active=True).select_related("member").first()
        free = Copy.objects.filter(org=org, status=CopyStatus.AVAILABLE).first()
        if od and free:
            r = k.post("/api/loans/lend", {"card": od.member.card_number, "barcode": free.barcode}, format="json")
            if r.status_code != 400 or r.data.get("code") != "overdue":
                self.err(org, f"qarzdorga kitob berildi: {r.status_code}")
        # Oddiy o'quvchiga berib, qaytarib olish
        busy = set(Loan.objects.filter(org=org, returned_at__isnull=True).values_list("member_id", flat=True))
        m = Member.objects.filter(org=org, is_active=True).exclude(id__in=busy).first()
        if m and free:
            r = k.post("/api/loans/lend", {"card": m.card_number, "barcode": free.barcode}, format="json")
            if r.status_code != 201:
                self.err(org, f"berish ishlamadi: {r.status_code} {r.data}")
            r = k.post("/api/loans/return", {"barcode": free.barcode}, format="json")
            if r.status_code != 200:
                self.err(org, f"qaytarish ishlamadi: {r.status_code}")
        # Boshqa muassasa ma'lumoti ko'rinmasligi
        other = Member.objects.exclude(org=org).first()
        if other and k.get(f"/api/members/{other.id}").status_code != 404:
            self.err(org, "boshqa muassasa o'quvchisi ko'rindi")

    def check_isolation(self):
        sa = User.objects.filter(is_platform_admin=True, is_active=True).first()
        if not sa:
            return
        c = Client()
        c.force_authenticate(sa)
        if c.get("/api/members").status_code != 403:
            self.errors.append("PLATFORMA: super-admin o'quvchilar ro'yxatini ko'rdi")
        for url in ("/api/platform/orgs", "/api/platform/stats", "/api/platform/log", "/api/platform/payments",
                    "/api/platform/plans", "/api/tickets"):
            r = c.get(url)
            if r.status_code != 200:
                self.errors.append(f"PLATFORMA: GET {url} {r.status_code}")
        names = set(Member.objects.values_list("full_name", flat=True)[:2000]) - set(
            User.objects.values_list("full_name", flat=True))  # xodim ismlari super-adminga ko'rinadi
        body = c.get("/api/platform/log").content.decode() + c.get("/api/platform/orgs").content.decode()
        leaked = [n for n in list(names)[:300] if n in body]
        if leaked:
            self.errors.append(f"PLATFORMA: super-admin javobida o'quvchi ismi: {leaked[0]}")
        org = Organization.objects.first()
        if org and c.get(f"/api/platform/orgs/{org.id}").status_code != 200:
            self.errors.append("PLATFORMA: muassasa kartasi ochilmadi")

