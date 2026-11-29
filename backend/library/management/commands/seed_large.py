"""Katta, bir-biriga mos sinov ma'lumotlari (hammasi uydirma).

29 ta muassasa, har birida 100-500 o'quvchi, katalog, 1 yillik berish-qaytarish
tarixi, jarima, band qilish, sharh, hisobdan chiqarish, jurnal, to'lov va murojaatlar.

Tarix tizim qoidalariga mos simulyatsiya qilinadi:
- o'quvchi qo'lidagi kitoblar hech qachon limitdan oshmaydi;
- qarzdor o'quvchi hamma kitobini qaytarmaguncha yangisini olmaydi;
- bitta nusxa bir vaqtda faqat bitta o'quvchida bo'ladi;
- jarima muassasa sozlamasidagi qoida bilan hisoblanadi.

Takror ishga tushirilsa, mavjud muassasalar o'tkazib yuboriladi. Har bir muassasa
bitta tranzaksiyada yoziladi (yarim yozilib qolmaydi).
"""
import heapq
import random
import time
from contextlib import contextmanager
from datetime import datetime, timedelta

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from audit.models import AuditLog
from library import demo_data as D
from library.models import (Book, Copy, CopyStatus, Loan, Member, Penalty, Reservation, ReservationStatus, Review,
                            ReviewStatus, WriteOffRequest, WriteOffStatus)
from orgs.models import (Organization, OrgSettings, PlanLimit, PlatformPayment, Ticket, TicketMessage,
                         TicketStatus)

SEED_MODELS = [Organization, Member, Book, Copy, Penalty, Review, Reservation, WriteOffRequest, AuditLog, Ticket,
               TicketMessage, PlatformPayment]
DEMO_CHAT_BASE = -10 ** 12  # manfiy chat_id: bot ularga xabar yubormaydi (telegram.send_message)


@contextmanager
def manual_timestamps():
    """auto_now/auto_now_add'ni vaqtincha o'chiradi: tarixiy sanalarni o'zimiz qo'yamiz."""
    saved = []
    for m in SEED_MODELS:
        for f in m._meta.fields:
            if getattr(f, "auto_now", False) or getattr(f, "auto_now_add", False):
                saved.append((f, f.auto_now, f.auto_now_add))
                f.auto_now = f.auto_now_add = False
    try:
        yield
    finally:
        for f, a, b in saved:
            f.auto_now, f.auto_now_add = a, b


def isbn13(rng):
    body = "9789943" + "".join(str(rng.randint(0, 9)) for _ in range(5))
    s = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(body))
    return body + str((10 - s % 10) % 10)


def work_time(rng, d):
    """Kutubxona ish vaqti: dushanba-shanba, 08:30-17:00."""
    d = timezone.localtime(d)
    if d.weekday() == 6:
        d += timedelta(days=1)
    return d.replace(hour=rng.randint(8, 16), minute=rng.randint(0, 59), second=rng.randint(0, 59), microsecond=0)


class Gen:
    def __init__(self, spec, idx, pwd_hash, now, stdout):
        (self.code, self.name, self.type, self.region, self.district, self.plan, self.status, self.exp_days,
         self.n_members, self.profile) = spec
        self.idx = idx
        self.rng = random.Random(f"smartlibrary-{self.code}")
        self.pwd_hash = pwd_hash
        self.now = now
        self.today = timezone.localdate(now)
        self.out = stdout
        self.audit = []

    # ---------- yordamchilar ----------
    def person(self, female=None):
        r = self.rng
        female = r.random() < 0.5 if female is None else female
        first = r.choice(D.FEMALE if female else D.MALE)
        sur = r.choice(D.SURNAMES)
        return f"{first} {sur + 'a' if female else sur}"

    def phone(self):
        r = self.rng
        return f"+998 {r.choice(D.PHONE_CODES)} {r.randint(100, 999)} {r.randint(10, 99)} {r.randint(10, 99)}"

    def group(self):
        r = self.rng
        if self.type in ("school", "private_school"):
            return f"{r.randint(5, 11)}-{r.choice('ABVGD')}"
        if self.type == "lyceum":
            return f"{r.randint(1, 2)}{r.randint(0, 1)}{r.randint(1, 6)}-guruh"
        if self.type in ("college", "university"):
            pref = {"tech": "AT", "pedagogy": "PD", "medical": "TB", "economics": "IQ", "construction": "QR",
                    "agrar": "AG"}[self.profile]
            return f"{pref}-{r.randint(21, 25)}-{r.randint(1, 12):02d}"
        return r.choice(["Talaba", "Pensioner", "O'qituvchi", "Xizmatchi", "Maktab o'quvchisi"])

    def log(self, at, actor, action, summary, platform=False):
        self.audit.append(AuditLog(org=self.org, actor=actor, actor_name=str(actor) if actor else "Tizim",
                                   action=action, summary=summary[:300], platform_visible=platform, created_at=at))

    # ---------- bosqichlar ----------
    def create_org(self):
        r = self.rng
        created = self.now - timedelta(days=r.randint(400, 760))
        self.org = Organization.objects.create(
            code=self.code, name=self.name, type=self.type, region=self.region, district=self.district,
            phone=self.phone(), plan=self.plan, status=self.status,
            expires_at=self.today + timedelta(days=self.exp_days), created_at=created,
            last_activity_at=None if self.status == "suspended" else self.now - timedelta(hours=r.randint(1, 60)))
        s = dict(D.SETTINGS[self.type])
        self.settings = OrgSettings.objects.create(org=self.org, **s)
        self.start = self.now - timedelta(days=365)
        owner = User.objects.filter(is_platform_admin=True).order_by("id").first()
        self.log(created, owner, "org.created", f"Muassasa qo'shildi (sinov): {self.name}", True)
        if self.status != "trial":
            self.log(created + timedelta(days=14), owner, "org.status", "Faollashtirildi", True)
        if self.status == "suspended":
            self.log(self.now - timedelta(days=20), owner, "org.status", "To'xtatildi", True)
        self.owner = owner

    def create_staff(self):
        r = self.rng
        c = self.code.lower()
        n_lib = 1 if self.n_members < 200 else 2 if self.n_members < 400 else 3
        if self.code == "ZUKKO":  # kichik maktab: bitta odam ikkala rolda
            specs = [(f"{c}.admin", True, True)]
        else:
            specs = [(f"{c}.admin", True, False)] + [(f"{c}.kutubxonachi{i}", False, True) for i in range(1, n_lib + 1)]
        self.staff = []
        for login, adm, lib in specs:
            u = User(username=login, full_name=self.person(female=r.random() < 0.75), phone=self.phone(),
                     org=self.org, is_org_admin=adm, is_librarian=lib, must_change_password=False,
                     password=self.pwd_hash,
                     last_login=None if self.status == "suspended" else self.now - timedelta(hours=r.randint(1, 72)))
            self.staff.append(u)
        User.objects.bulk_create(self.staff)
        self.admin = self.staff[0]
        self.libs = [u for u in self.staff if u.is_librarian]
        self.log(self.org.created_at + timedelta(minutes=5), self.owner, "org.admin_created",
                 f"Admin qo'shildi: {self.admin.username}", True)
        for u in self.staff[1:]:
            self.log(self.org.created_at + timedelta(days=r.randint(1, 20)), self.admin, "staff.created",
                     f"Xodim qo'shildi: {u.full_name} ({u.username})")
        self.log(self.org.created_at + timedelta(days=2), self.admin, "settings.updated", "Sozlamalar o'zgartirildi")

    def title_pool(self):
        """(nomi, muallif, janr, ommaboplik, nusxa soni)"""
        r = self.rng
        pool = []
        lit_share = {"school": 0.9, "private_school": 0.8, "lyceum": 0.6, "college": 0.4, "university": 0.55,
                     "other": 1.0}[self.type]
        for t in D.LITERATURE + D.REFERENCE:
            if r.random() < lit_share:
                pool.append((*t, None))
        if self.type in ("school", "private_school", "other"):
            pool += [(*t, None) for t in D.CHILDREN]
        if self.type in ("school", "private_school"):
            for grade, subs in D.SCHOOL_SUBJECTS.items():
                for s in subs:
                    pool.append((f"{s} {grade}-sinf", "Mualliflar jamoasi", "Darslik", 3,
                                 r.randint(8, 18) if self.type == "school" else r.randint(4, 8)))
        if self.profile:
            subs = D.PROFILES[self.profile] + (D.PROFILES["economics"][:5] if self.profile != "economics" else [])
            subs += D.GENERAL_HIGHER
            editions = {"university": 3, "college": 2, "lyceum": 2}.get(self.type, 1)
            for s in subs:
                for e in range(editions):
                    title = s if e == 0 else f"{s} ({e + 1}-nashr)"
                    pool.append((title, f"{r.choice(D.TEXTBOOK_AUTHORS)}, {r.choice(D.TEXTBOOK_AUTHORS)}",
                                 "O'quv qo'llanma", max(1, r.randint(3, 8) - e * 2), None))
            if self.type == "university":  # OTM'da bir fanning bir nechta nashri
                for s in r.sample(subs, min(10, len(subs))):
                    pool.append((f"{s}. Masalalar to'plami", r.choice(D.TEXTBOOK_AUTHORS), "O'quv qo'llanma",
                                 r.randint(2, 6), None))
        return pool

    def create_catalog(self):
        r = self.rng
        books, copies_spec = [], []
        mult = {"university": 1.6, "other": 1.2, "college": 1.2}.get(self.type, 1.0)
        for title, author, genre, pop, n in self.title_pool():
            if n is None:
                n = max(1, int((1 + pop // 2 + r.randint(0, 2)) * mult))
            books.append(Book(org=self.org, title=title, authors=author, genre=genre, isbn=isbn13(r),
                              publisher=r.choice(D.PUBLISHERS), year=r.randint(2008, 2025),
                              pages=r.randint(80, 640), language="O'zbek",
                              created_at=self.org.created_at + timedelta(days=r.randint(1, 60))))
            copies_spec.append((pop, n))
        Book.objects.bulk_create(books)
        copies, seq = [], 0
        self.book_copies = {}
        self.book_weight = {}
        self.book_quality = {}
        for b, (pop, n) in zip(books, copies_spec):
            lst = []
            for _ in range(n):
                seq += 1
                c = Copy(org=self.org, book=b, barcode=f"{self.code}{seq:05d}", created_at=b.created_at)
                copies.append(c)
                lst.append(c)
            self.book_copies[b.id] = lst
            self.book_weight[b.id] = pop ** 1.6
            self.book_quality[b.id] = min(4.9, 2.9 + pop * 0.2 + r.uniform(-0.4, 0.4))
        lim = PlanLimit.for_plan(self.plan).max_copies
        if lim and len(copies) > lim:
            raise CommandError(f"{self.code}: nusxalar tarif limitidan ko'p")
        Copy.objects.bulk_create(copies, batch_size=2000)
        self.books = books
        self.copies = copies
        self.free_at = {c.id: self.org.created_at for c in copies}
        self.dead = set()  # hisobdan chiqarilgan nusxalar

    def create_members(self):
        r = self.rng
        members = []
        for i in range(self.n_members):
            created = self.org.created_at + timedelta(days=r.randint(3, 700))
            if created > self.now - timedelta(days=1):
                created = self.now - timedelta(days=r.randint(1, 90))
            linked = r.random() < 0.55 and self.status != "suspended"
            members.append(Member(
                org=self.org, full_name=self.person(), phone=self.phone() if r.random() < 0.85 else "",
                group=self.group(), card_number=str(1001 + i), is_active=r.random() > 0.03,
                telegram_chat_id=DEMO_CHAT_BASE - self.idx * 10 ** 6 - i if linked else None,
                link_code="" if linked else "".join(r.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8)),
                created_at=created))
        Member.objects.bulk_create(members, batch_size=1000)
        self.members = members
        for m in members:
            if m.created_at > self.now - timedelta(days=30):
                self.log(m.created_at, r.choice(self.libs), "member.created",
                         f"O'quvchi ro'yxatga olindi: karta #{m.card_number}")

    def simulate_loans(self):
        r = self.rng
        s = self.settings
        school = self.type in ("school", "private_school", "lyceum", "college")
        cw, acc = [], 0
        ids = [b.id for b in self.books]
        for bid in ids:
            acc += self.book_weight[bid]
            cw.append(acc)
        heap = []
        for m in self.members:
            if r.random() < 0.12:  # hech kitob olmaganlar
                continue
            m._activity = r.choice([0.5, 1, 1, 1.5, 2.5])
            t = max(self.start, m.created_at) + timedelta(days=r.randint(0, 40))
            heapq.heappush(heap, (t, m.card_number, m))
        loans = []
        late_p = {"school": 0.13, "private_school": 0.08, "lyceum": 0.11, "college": 0.18, "university": 0.2,
                  "other": 0.15}[self.type]
        while heap:
            t, _, m = heapq.heappop(heap)
            if t >= self.now:
                continue
            if school and t.month in (7, 8):  # yozgi ta'til
                t = t.replace(month=9, day=r.randint(2, 12))
                if t < self.now:
                    heapq.heappush(heap, (t, m.card_number, m))
                continue
            if not m.is_active and t > self.now - timedelta(days=60):
                continue
            t = work_time(r, t)
            n = min(s.max_loans, 1 + (r.random() < 0.35) + (r.random() < 0.12) + (r.random() < 0.05))
            chosen = set()
            batch_end = t
            for _ in range(n * 3):
                if len(chosen) >= n:
                    break
                bid = r.choices(ids, cum_weights=cw, k=1)[0]
                if bid in chosen:
                    continue
                copy = next((c for c in self.book_copies[bid] if c.id not in self.dead and self.free_at[c.id] <= t),
                            None)
                if not copy:
                    continue
                chosen.add(bid)
                due = timezone.localdate(t) + timedelta(days=s.loan_days)
                lost = r.random() < 0.003
                if r.random() < late_p:
                    late = int(r.choice([1, 1, 2, 2, 3, 3, 4, 5, 6, 8, 10, 14, 21, 30]))
                    back = work_time(r, datetime.combine(due + timedelta(days=late), datetime.min.time(),
                                                         tzinfo=t.tzinfo))
                else:
                    back = work_time(r, t + timedelta(days=r.randint(2, s.loan_days)))
                    if timezone.localdate(back) > due:
                        back = work_time(r, datetime.combine(due, datetime.min.time(), tzinfo=t.tzinfo))
                if back <= t:
                    back = t + timedelta(hours=2)
                loan = Loan(org=self.org, copy=copy, member=m, issued_at=t, due_date=due,
                            issued_by=r.choice(self.libs))
                if lost:
                    back = t + timedelta(days=s.loan_days + 30)
                if back < self.now:
                    loan.returned_at = back
                    loan.returned_by = r.choice(self.libs)
                    loan.lost = lost
                    self.free_at[copy.id] = back
                    if lost:
                        self.dead.add(copy.id)
                        self.lost_copies.append((copy, back, loan))
                else:
                    self.free_at[copy.id] = self.now + timedelta(days=9999)
                loans.append(loan)
                batch_end = max(batch_end, back)
            gap = timedelta(days=int(r.randint(3, 45) / m._activity) + 1)
            nxt = batch_end + gap
            if nxt < self.now:
                heapq.heappush(heap, (nxt, m.card_number, m))
        Loan.objects.bulk_create(loans, batch_size=2000)
        self.loans = loans
        loaned = [lo.copy_id for lo in loans if lo.returned_at is None]
        Copy.objects.filter(id__in=loaned).update(status=CopyStatus.LOANED)
        loaned = set(loaned)
        for c in self.copies:
            if c.id in loaned:
                c.status = CopyStatus.LOANED
        recent = self.now - timedelta(days=14)
        for lo in loans:
            if lo.issued_at > recent:
                self.log(lo.issued_at, lo.issued_by, "loan.issued",
                         f"«{lo.copy.book.title}» ({lo.copy.barcode}) berildi: karta #{lo.member.card_number}")
            if lo.returned_at and lo.returned_at > recent:
                self.log(lo.returned_at, lo.returned_by, "loan.returned",
                         f"«{lo.copy.book.title}» ({lo.copy.barcode}) qaytarildi: karta #{lo.member.card_number}")

    def create_penalties(self):
        r = self.rng
        s = self.settings
        pens = []
        for lo in self.loans:
            if not lo.returned_at or lo.lost:
                continue
            days = (timezone.localdate(lo.returned_at) - lo.due_date).days
            if days <= 0 or s.fine_type == "none":
                continue
            pts = s.points_for(days) if s.fine_type in ("points", "both") else 0
            amt = s.money_for(days) if s.fine_type in ("money", "both") else 0
            p = Penalty(org=self.org, loan=lo, member=lo.member, days_late=days, points=pts, amount=amt,
                        created_at=lo.returned_at)
            roll = r.random()
            if roll < 0.06:
                p.forgiven_at = min(self.now, lo.returned_at + timedelta(days=r.randint(0, 5)))
                p.forgiven_by = self.admin
                p.forgive_reason = r.choice(["Kasal bo'lgan", "Olimpiadaga ketgan edi", "Oilaviy sabab",
                                             "Kutubxona yopiq bo'lgan kunlar"])
                self.log(p.forgiven_at, self.admin, "penalty.forgiven",
                         f"Jarima kechirildi: karta #{lo.member.card_number}")
            elif amt and roll < 0.8 and lo.returned_at < self.now - timedelta(days=3):
                p.paid_at = min(self.now, lo.returned_at + timedelta(days=r.randint(0, 10), hours=r.randint(0, 6)))
                p.paid_recorded_by = r.choice(self.libs)
            pens.append(p)
        Penalty.objects.bulk_create(pens, batch_size=2000)
        self.n_pen = len(pens)

    def create_reviews(self):
        if not self.org.feature("reviews"):
            self.n_rev = 0
            return
        r = self.rng
        revs = []
        for lo in self.loans:
            if not lo.returned_at or lo.lost or r.random() > 0.2:
                continue
            q = self.book_quality[lo.copy.book_id]
            scores = [max(1, min(5, round(q + r.uniform(-1.1, 0.9)))) for _ in range(5)]
            avg = sum(scores) / 5
            key = 5 if avg >= 4.5 else 4 if avg >= 3.6 else 3 if avg >= 2.8 else 2
            at = lo.returned_at + timedelta(hours=r.randint(1, 40))
            if at > self.now:
                at = self.now - timedelta(minutes=r.randint(1, 50))
            st = ReviewStatus.APPROVED
            if at > self.now - timedelta(days=10) and r.random() < 0.6:
                st = ReviewStatus.PENDING
            elif key <= 2 and r.random() < 0.3:
                st = ReviewStatus.HIDDEN
            revs.append(Review(org=self.org, book=lo.copy.book, member=lo.member, loan=lo, scores=scores,
                               text=r.choice(D.REVIEW_TEXTS[key]) if r.random() < 0.65 else "", status=st,
                               moderated_by=None if st == ReviewStatus.PENDING else r.choice(self.libs),
                               created_at=at))
        Review.objects.bulk_create(revs, batch_size=2000)
        self.n_rev = len(revs)

    def create_writeoffs(self):
        r = self.rng
        ws = []
        for copy, at, loan in self.lost_copies:
            ws.append(WriteOffRequest(org=self.org, copy=copy, reason="lost",
                                      note=f"O'quvchi yo'qotdi (karta #{loan.member.card_number})",
                                      status=WriteOffStatus.APPROVED, requested_by=r.choice(self.libs),
                                      decided_by=self.admin, decided_at=at, created_at=at - timedelta(days=1)))
        avail = [c for c in self.copies if c.status == CopyStatus.AVAILABLE and c.id not in self.dead]
        r.shuffle(avail)
        n = max(3, len(avail) // 120)
        for i, c in enumerate(avail[:n + 6]):
            reason = r.choice(["damaged", "damaged", "worn", "worn", "other"])
            created = max(self.free_at[c.id], self.now - timedelta(days=r.randint(1, 150)))
            if created >= self.now:
                created = self.now - timedelta(hours=1)
            if i < n:
                st, dec = WriteOffStatus.APPROVED, created + timedelta(hours=r.randint(2, 48))
                dec = min(dec, self.now)
                self.dead.add(c.id)
            elif i < n + 4:
                st, dec = WriteOffStatus.PENDING, None
            else:
                st, dec = WriteOffStatus.REJECTED, min(self.now, created + timedelta(days=1))
            ws.append(WriteOffRequest(org=self.org, copy=c, reason=reason,
                                      note=r.choice(["Muqovasi yirtilgan", "Sahifalari tushib qolgan",
                                                     "Suvdan zararlangan", "Juda eskirgan", ""]),
                                      status=st, requested_by=r.choice(self.libs),
                                      decided_by=self.admin if dec else None, decided_at=dec, created_at=created))
            if dec:
                self.log(dec, self.admin, "writeoff.decided",
                         f"Hisobdan chiqarish {'tasdiqlandi' if st == 'approved' else 'rad etildi'}: {c.barcode}")
        WriteOffRequest.objects.bulk_create(ws)
        Copy.objects.filter(id__in=self.dead).update(status=CopyStatus.WRITTEN_OFF)
        for c in self.copies:
            if c.id in self.dead:
                c.status = CopyStatus.WRITTEN_OFF

    def create_reservations(self):
        r = self.rng
        s = self.settings
        open_by_member = {}
        for lo in self.loans:
            if lo.returned_at is None:
                open_by_member.setdefault(lo.member_id, set()).add(lo.copy.book_id)
        active = [m for m in self.members if m.is_active]
        per_member = {}
        res = []

        def ok(m, bid):
            return bid not in open_by_member.get(m.id, set()) and per_member.get(m.id, 0) < s.max_loans and \
                (m.id, bid) not in taken

        taken = set()
        # Barcha nusxalari band ommabop kitoblarga navbat
        busy = [b for b in self.books if self.book_weight[b.id] > 20 and all(
            c.status != CopyStatus.AVAILABLE for c in self.book_copies[b.id]) and any(
            c.status == CopyStatus.LOANED for c in self.book_copies[b.id])]
        for b in busy:
            for _ in range(r.randint(1, 3)):
                m = r.choice(active)
                if not ok(m, b.id):
                    continue
                taken.add((m.id, b.id))
                per_member[m.id] = per_member.get(m.id, 0) + 1
                res.append(Reservation(org=self.org, book=b, member=m, status=ReservationStatus.WAITING,
                                       created_at=self.now - timedelta(days=r.randint(0, 12), hours=r.randint(0, 8))))
        # Tayyor turgan (ajratilgan) nusxalar
        avail = [c for c in self.copies if c.status == CopyStatus.AVAILABLE and self.book_weight[c.book_id] > 10]
        held = []
        for c in r.sample(avail, min(len(avail), max(2, self.n_members // 60))):
            m = r.choice(active)
            if not ok(m, c.book_id):
                continue
            taken.add((m.id, c.book_id))
            per_member[m.id] = per_member.get(m.id, 0) + 1
            created = self.now - timedelta(days=r.randint(0, s.hold_days - 1), hours=r.randint(1, 8))
            res.append(Reservation(org=self.org, book=c.book, member=m, status=ReservationStatus.READY,
                                   held_copy=c, hold_until=timezone.localdate(created) + timedelta(days=s.hold_days),
                                   created_at=created))
            held.append(c.id)
        # Tarix: bajarilgan, bekor qilingan, muddati o'tgan
        for lo in r.sample(self.loans, min(len(self.loans), len(self.loans) // 40)):
            at = lo.issued_at - timedelta(days=r.randint(1, 10))
            res.append(Reservation(org=self.org, book=lo.copy.book, member=lo.member,
                                   status=ReservationStatus.FULFILLED, created_at=at))
        for _ in range(self.n_members // 25):
            b = r.choice(self.books)
            res.append(Reservation(org=self.org, book=b, member=r.choice(self.members),
                                   status=r.choice([ReservationStatus.CANCELLED, ReservationStatus.EXPIRED]),
                                   created_at=self.now - timedelta(days=r.randint(15, 300))))
        for x in res:
            x.updated_at = x.created_at
        Reservation.objects.bulk_create(res, batch_size=2000)
        Copy.objects.filter(id__in=held).update(status=CopyStatus.HELD)
        self.n_res = len(res)

    def platform_extras(self):
        r = self.rng
        if self.status != "trial":
            for k in range(r.randint(1, 2)):
                PlatformPayment.objects.create(
                    org=self.org, amount=D.PRICES[self.plan], period_note=f"{2025 + k}-{2026 + k} o'quv yili",
                    paid_at=timezone.localdate(self.org.created_at) + timedelta(days=20 + 365 * k),
                    recorded_by=self.owner, created_at=self.org.created_at + timedelta(days=20 + 365 * k))
                self.log(self.org.created_at + timedelta(days=20 + 365 * k), self.owner, "payment",
                         f"To'lov qayd etildi: {D.PRICES[self.plan]} so'm", True)
            self.log(self.now - timedelta(days=r.randint(20, 200)), self.owner, "org.extended",
                     f"Muddat uzaytirildi: {self.org.expires_at} gacha", True)
        if self.idx % 5 == 0:
            subj, q, a = D.TICKETS[(self.idx // 5) % len(D.TICKETS)]
            at = self.now - timedelta(days=r.randint(1, 40))
            t = Ticket.objects.create(org=self.org, subject=subj, created_by=self.admin, created_at=at,
                                      updated_at=at + timedelta(hours=5),
                                      status=TicketStatus.ANSWERED if a else TicketStatus.OPEN)
            TicketMessage.objects.create(ticket=t, author=self.admin, text=q, created_at=at)
            if a:
                TicketMessage.objects.create(ticket=t, author=self.owner, text=a, from_platform=True,
                                             created_at=at + timedelta(hours=5))
            self.log(at, self.admin, "ticket.created", f"Murojaat: {subj}", True)

    def run(self):
        t0 = time.time()
        self.lost_copies = []
        with transaction.atomic(), manual_timestamps():
            self.create_org()
            self.create_staff()
            self.create_catalog()
            self.create_members()
            self.simulate_loans()
            self.create_penalties()
            self.create_reviews()
            self.create_writeoffs()
            self.create_reservations()
            self.platform_extras()
            AuditLog.objects.bulk_create(self.audit, batch_size=2000)
        self.out.write(f"  {self.code:7} {self.name[:40]:40} o'quvchi {len(self.members):3}, kitob {len(self.books):3}, "
                       f"nusxa {len(self.copies):4}, berish {len(self.loans):5}, jarima {self.n_pen:4}, "
                       f"sharh {self.n_rev:4}, band {self.n_res:3} ({time.time() - t0:.0f}s)")


class Command(BaseCommand):
    help = "Katta sinov ma'lumotlari: 29 muassasa, har birida 100-500 o'quvchi (uydirma)"

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Barcha demo xodimlar paroli (bo'lmasa DEMO_PASSWORD)")
        parser.add_argument("--only", help="Faqat shu kodlar, vergul bilan (masalan SAM12,TTIU)")

    def handle(self, *args, password=None, only=None, **opts):
        import os

        password = password or os.environ.get("DEMO_PASSWORD", "")
        if len(password) < 8:
            raise CommandError("Parol kerak: --password yoki DEMO_PASSWORD (kamida 8 belgi)")
        if not User.objects.filter(is_platform_admin=True).exists():
            u = User(username="demo.owner", full_name="Demo super-admin", is_platform_admin=True,
                     must_change_password=False)
            u.set_password(password)
            u.save()
        for p, price in D.PRICES.items():
            pl = PlanLimit.for_plan(p)
            if pl.price is None:
                pl.price = price
                pl.save(update_fields=["price"])
        pwd_hash = make_password(password)  # bir marta xeshlanadi: hammasi uchun bir xil parol
        now = timezone.now()
        codes = {c.strip().upper() for c in only.split(",")} if only else None
        self.stdout.write("Katta demo ma'lumotlar yaratilmoqda…")
        t0 = time.time()
        for idx, spec in enumerate(D.ORGS):
            if codes and spec[0] not in codes:
                continue
            if Organization.objects.filter(code=spec[0]).exists():
                self.stdout.write(f"  {spec[0]:7} bor, o'tkazib yuborildi")
                continue
            Gen(spec, idx, pwd_hash, now, self.stdout).run()
        self.stdout.write(f"Tayyor ({time.time() - t0:.0f}s). Loginlar: docs/DEMO_DATA.md")
