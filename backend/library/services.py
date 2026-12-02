"""Kutubxona biznes qoidalari (FR-01 ... FR-10).

View'lar faqat shu funksiyalarni chaqiradi, shuning uchun qoidalar bir joyda
va testlarda to'g'ridan-to'g'ri tekshiriladi.
"""
import requests
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Max
from django.db.models.functions import Cast, Length
from django.db.models import IntegerField
from django.utils import timezone

from audit.services import log
from bot import notify
from config.exceptions import RuleError
from orgs.models import FineType, PlanLimit

from .models import (Book, Copy, CopyStatus, Loan, Member, Penalty, RatingSession, Reservation, ReservationStatus,
                     Review, ReviewStatus, WriteOffRequest, WriteOffStatus, ScannedBook, ScannedBookStatus)


def _today():
    return timezone.localdate()


def clean_code(value):
    return str(value or "").strip()


# ---------- Katalog (FR-01) ----------

def _next_barcodes(org, n):
    """Muassasa kodi + 5 xonali tartib raqami: 21M00001."""
    prefix = org.code
    existing = Copy.objects.filter(org=org, barcode__startswith=prefix).annotate(L=Length("barcode")).filter(
        L=len(prefix) + 5)
    last = 0
    for b in existing.values_list("barcode", flat=True):
        tail = b[len(prefix):]
        if tail.isdigit():
            last = max(last, int(tail))
    return [f"{prefix}{last + i:05d}" for i in range(1, n + 1)]


def check_copy_limit(org, adding):
    lim = PlanLimit.for_plan(org.plan).max_copies
    if lim is None:
        return
    current = Copy.objects.filter(org=org).exclude(status=CopyStatus.WRITTEN_OFF).count()
    if current + adding > lim:
        raise RuleError(f"Tarif limiti: {lim} ta nusxa. Hozir {current} ta. Tarifni oshirish uchun platformaga "
                        f"murojaat qiling", code="plan_limit")


@transaction.atomic
def add_copies(user, book, count=0, barcodes=None):
    barcodes = [clean_code(b) for b in (barcodes or []) if clean_code(b)]
    if not barcodes:
        if not 1 <= count <= 500:
            raise RuleError("Nusxalar soni 1-500")
        barcodes = _next_barcodes(book.org, count)
    if len(set(barcodes)) != len(barcodes):
        raise RuleError("Shtrix-kodlar takrorlanmasin")
    taken = set(Copy.objects.filter(org=book.org, barcode__in=barcodes).values_list("barcode", flat=True))
    if taken:
        raise RuleError(f"Bu shtrix-kodlar band: {', '.join(sorted(taken))}")
    check_copy_limit(book.org, len(barcodes))
    copies = Copy.objects.bulk_create([Copy(org=book.org, book=book, barcode=b) for b in barcodes])
    log(user, "catalog.copies_added", f"«{book.title}»: {len(copies)} ta nusxa qo'shildi", book_id=book.id,
        barcodes=barcodes)
    assign_holds(book)
    return copies


# ---------- O'quvchilar (FR-02) ----------

def next_card_number(org):
    nums = Member.objects.filter(org=org, card_number__regex=r"^[0-9]{1,9}$").annotate(
        n=Cast("card_number", IntegerField())).aggregate(m=Max("n"))["m"]
    return str((nums or 1000) + 1)


def check_member_limit(org):
    lim = PlanLimit.for_plan(org.plan).max_members
    if lim is not None and Member.objects.filter(org=org, is_active=True).count() >= lim:
        raise RuleError(f"Tarif limiti: {lim} ta o'quvchi", code="plan_limit")


@transaction.atomic
def register_member(user, full_name, phone="", group="", card_number=""):
    org = user.org
    check_member_limit(org)
    full_name = full_name.strip()
    if not full_name:
        raise RuleError("Ism familiyani kiriting")
    card = clean_code(card_number) or next_card_number(org)
    if Member.objects.filter(org=org, card_number=card).exists():
        raise RuleError(f"#{card} karta raqami band")
    m = Member(org=org, full_name=full_name, phone=phone.strip(), group=group.strip(), card_number=card)
    m.issue_link_code()
    m.save()
    log(user, "member.created", f"O'quvchi ro'yxatga olindi: karta #{card}", member_id=m.id)
    return m


# ---------- Berish (FR-03, FR-04) ----------

def check_can_borrow(member, settings=None):
    """UC-01 2-qadam: qarz va limitni tekshirish."""
    settings = settings or member.org.get_settings()
    if not member.is_active:
        raise RuleError(f"{member.full_name} faol emas", code="member_inactive")
    open_loans = Loan.objects.filter(member=member, returned_at__isnull=True)
    overdue = open_loans.filter(due_date__lt=_today()).select_related("copy__book").first()
    if overdue:
        raise RuleError(f"{member.full_name} muddati o'tgan kitobni qaytarmagan («{overdue.copy.book.title}»), "
                        f"yangi kitob berib bo'lmaydi", code="overdue")
    n = open_loans.count()
    if n >= settings.max_loans:
        raise RuleError(f"{member.full_name} qo'lida {n} ta kitob bor, limit {settings.max_loans} ta",
                        code="limit")


def find_member(org, card):
    m = Member.objects.filter(org=org, card_number=clean_code(card)).first()
    if not m:
        raise RuleError("Bunday kutubxona kartasi topilmadi", code="card_not_found", status_code=404)
    return m


def find_copy(org, barcode, lock=False):
    qs = Copy.objects.select_related("book")
    if lock:
        qs = qs.select_for_update()
    c = qs.filter(org=org, barcode=clean_code(barcode)).first()
    if not c:
        raise RuleError("Bunday shtrix-kod topilmadi", code="copy_not_found", status_code=404)
    return c


@transaction.atomic
def lend(user, card, barcode):
    org = user.org
    settings = org.get_settings()
    member = find_member(org, card)
    Member.objects.select_for_update().filter(pk=member.pk).first()  # bir vaqtda ikki berishdan himoya
    check_can_borrow(member, settings)
    copy = find_copy(org, barcode, lock=True)
    if copy.status == CopyStatus.LOANED:
        raise RuleError(f"«{copy.book.title}» ({copy.barcode}) allaqachon berilgan", code="copy_loaned")
    if copy.status == CopyStatus.WRITTEN_OFF:
        raise RuleError("Bu nusxa hisobdan chiqarilgan", code="copy_written_off")
    if copy.status == CopyStatus.HELD:
        reservation = Reservation.objects.filter(held_copy=copy, status=ReservationStatus.READY).first()
        if reservation and reservation.member_id != member.pk:
            raise RuleError(f"«{copy.book.title}» nusxasi navbatdagi boshqa o'quvchi uchun band qilingan",
                            code="copy_held")
    loan = Loan(org=org, copy=copy, member=member, due_date=_today() + timedelta(days=settings.loan_days),
                issued_by=user)
    try:
        with transaction.atomic():
            loan.save()
    except IntegrityError:
        raise RuleError("Bu nusxa allaqachon berilgan", code="copy_loaned")
    copy.status = CopyStatus.LOANED
    copy.save(update_fields=["status"])
    # O'quvchining shu kitobga navbati bo'lsa, bajarildi deb belgilaymiz.
    # Agar unga boshqa nusxa ajratilgan bo'lsa, u nusxa navbatdagi odamga o'tadi.
    released = False
    for res in Reservation.objects.filter(member=member, book=copy.book, status__in=Reservation.ACTIVE
                                          ).select_related("held_copy"):
        if res.held_copy_id and res.held_copy_id != copy.pk:
            _release_hold(res)
            released = True
        res.held_copy = None
        res.status = ReservationStatus.FULFILLED
        res.save(update_fields=["status", "held_copy", "updated_at"])
    if released:
        assign_holds(copy.book)
    log(user, "loan.issued", f"«{copy.book.title}» ({copy.barcode}) berildi: karta #{member.card_number}",
        loan_id=loan.id)
    transaction.on_commit(lambda: notify.loan_issued(loan))
    return loan


# ---------- Qaytarish (UC-02) ----------

def make_penalty(loan, settings):
    days = loan.days_overdue()
    if days <= 0 or settings.fine_type == FineType.NONE:
        return None
    points = settings.points_for(days) if settings.fine_type in (FineType.POINTS, FineType.BOTH) else 0
    amount = settings.money_for(days) if settings.fine_type in (FineType.MONEY, FineType.BOTH) else 0
    return Penalty.objects.create(org=loan.org, loan=loan, member=loan.member, days_late=days, points=points,
                                  amount=amount)


@transaction.atomic
def return_copy(user, barcode):
    org = user.org
    copy = find_copy(org, barcode, lock=True)
    loan = Loan.objects.select_related("member").filter(copy=copy, returned_at__isnull=True).first()
    if not loan:
        raise RuleError(f"«{copy.book.title}» ({copy.barcode}) berilmagan", code="not_loaned")
    loan.returned_at = timezone.now()
    loan.returned_by = user
    loan.save(update_fields=["returned_at", "returned_by"])
    penalty = make_penalty(loan, org.get_settings())
    copy.status = CopyStatus.AVAILABLE
    copy.save(update_fields=["status"])
    held = assign_holds(copy.book)
    log(user, "loan.returned", f"«{copy.book.title}» ({copy.barcode}) qaytarildi: karta #{loan.member.card_number}"
        + (f", {penalty.days_late} kun kech" if penalty else ""), loan_id=loan.id)
    rating = None
    if org.feature("reviews") and loan.member.telegram_chat_id and not Review.objects.filter(loan=loan).exists():
        rating = RatingSession.objects.create(loan=loan)
        transaction.on_commit(lambda: notify.ask_rating(rating))
    return {"loan": loan, "penalty": penalty, "next_reservation": held[0] if held else None,
            "rating_requested": rating is not None}


# ---------- Band qilish (FR-06) ----------

def assign_holds(book):
    """Mavjud nusxalarni navbatdagilarga ajratadi va xabar yuboradi."""
    done = []
    settings = book.org.get_settings()
    while True:
        res = Reservation.objects.filter(book=book, status=ReservationStatus.WAITING).select_related(
            "member").order_by("created_at", "id").first()
        if not res:
            break
        copy = Copy.objects.select_for_update().filter(book=book, status=CopyStatus.AVAILABLE).first()
        if not copy:
            break
        copy.status = CopyStatus.HELD
        copy.save(update_fields=["status"])
        res.status = ReservationStatus.READY
        res.held_copy = copy
        res.hold_until = _today() + timedelta(days=settings.hold_days)
        res.save(update_fields=["status", "held_copy", "hold_until", "updated_at"])
        transaction.on_commit(lambda r=res: notify.hold_ready(r))
        done.append(res)
    return done


@transaction.atomic
def reserve(member, book, actor=None):
    if book.org_id != member.org_id:
        raise RuleError("Kitob topilmadi", status_code=404)
    if not member.is_active:
        raise RuleError("O'quvchi faol emas")
    if Reservation.objects.filter(member=member, book=book, status__in=Reservation.ACTIVE).exists():
        raise RuleError("Bu kitob allaqachon band qilingan", code="already_reserved")
    if Loan.objects.filter(member=member, copy__book=book, returned_at__isnull=True).exists():
        raise RuleError("Bu kitob hozir o'quvchining qo'lida", code="already_has")
    if not Copy.objects.filter(book=book).exclude(status=CopyStatus.WRITTEN_OFF).exists():
        raise RuleError("Bu kitobning nusxasi yo'q", code="no_copies")
    limit = member.org.get_settings().max_loans
    if Reservation.objects.filter(member=member, status__in=Reservation.ACTIVE).count() >= limit:
        raise RuleError(f"Bir vaqtda {limit} tadan ko'p band qilib bo'lmaydi", code="reserve_limit")
    r = Reservation.objects.create(org=member.org, book=book, member=member)
    assign_holds(book)
    r.refresh_from_db()
    log(actor, "reservation.created", f"«{book.title}» band qilindi: karta #{member.card_number}", org=member.org,
        reservation_id=r.id)
    return r


def _release_hold(res):
    copy = res.held_copy
    if copy and copy.status == CopyStatus.HELD:
        copy.status = CopyStatus.AVAILABLE
        copy.save(update_fields=["status"])
    res.held_copy = None


@transaction.atomic
def cancel_reservation(res, actor=None):
    if res.status not in Reservation.ACTIVE:
        raise RuleError("Bu band qilish faol emas")
    _release_hold(res)
    res.status = ReservationStatus.CANCELLED
    res.save(update_fields=["status", "held_copy", "updated_at"])
    assign_holds(res.book)
    log(actor, "reservation.cancelled", f"«{res.book.title}» band qilish bekor qilindi", org=res.org)
    return res


@transaction.atomic
def expire_holds(today=None):
    today = today or _today()
    n = 0
    for res in Reservation.objects.filter(status=ReservationStatus.READY, hold_until__lt=today).select_related(
            "book", "held_copy"):
        _release_hold(res)
        res.status = ReservationStatus.EXPIRED
        res.save(update_fields=["status", "held_copy", "updated_at"])
        assign_holds(res.book)
        n += 1
    return n


# ---------- Jarimalar (FR-07) ----------

@transaction.atomic
def record_payment(user, penalty):
    if penalty.amount == 0:
        raise RuleError("Bu jarimada pul summasi yo'q")
    if penalty.paid_at or penalty.forgiven_at:
        raise RuleError("Jarima allaqachon yopilgan")
    penalty.paid_at = timezone.now()
    penalty.paid_recorded_by = user
    penalty.save(update_fields=["paid_at", "paid_recorded_by"])
    log(user, "penalty.paid", f"Jarima to'landi: {penalty.amount} so'm, karta #{penalty.member.card_number}",
        penalty_id=penalty.id)
    return penalty


@transaction.atomic
def forgive(user, penalty, reason=""):
    if penalty.forgiven_at:
        raise RuleError("Jarima allaqachon kechirilgan")
    if penalty.paid_at:
        raise RuleError("To'langan jarimani kechirib bo'lmaydi")
    penalty.forgiven_at = timezone.now()
    penalty.forgiven_by = user
    penalty.forgive_reason = reason[:200]
    penalty.save(update_fields=["forgiven_at", "forgiven_by", "forgive_reason"])
    log(user, "penalty.forgiven", f"Jarima kechirildi: karta #{penalty.member.card_number}", penalty_id=penalty.id,
        reason=reason[:200])
    return penalty


# ---------- Sharhlar (FR-10) ----------

def validate_scores(scores):
    if not isinstance(scores, list) or len(scores) != 5 or not all(isinstance(s, int) and 1 <= s <= 5
                                                                    for s in scores):
        raise RuleError("5 ta mezon bo'yicha 1-5 baho kerak")


def create_review(member, book, scores, text="", loan=None):
    if not member.org.feature("reviews"):
        raise RuleError("Sharhlar bu tarifda yo'q")
    validate_scores(scores)
    if loan is None:
        loan = Loan.objects.filter(member=member, copy__book=book, returned_at__isnull=False, review__isnull=True
                                   ).order_by("-returned_at").first()
        if not loan:
            raise RuleError("Faqat o'qib qaytargan kitobingizni baholay olasiz")
    return Review.objects.create(org=member.org, book=book, member=member, loan=loan, scores=scores,
                                 text=text.strip()[:1000], status=ReviewStatus.PENDING)


def moderate_review(user, review, status):
    if status not in (ReviewStatus.APPROVED, ReviewStatus.HIDDEN):
        raise RuleError("Holat: approved yoki hidden")
    review.status = status
    review.moderated_by = user
    review.save(update_fields=["status", "moderated_by"])
    log(user, "review.moderated", f"Sharh {'ko‘rsatildi' if status == ReviewStatus.APPROVED else 'yashirildi'}: "
        f"«{review.book.title}»", review_id=review.id)
    return review


# ---------- Hisobdan chiqarish ----------

def request_writeoff(user, copy, reason, note=""):
    if copy.status == CopyStatus.WRITTEN_OFF:
        raise RuleError("Nusxa allaqachon hisobdan chiqarilgan")
    if reason not in dict(WriteOffRequest.REASONS):
        raise RuleError("Sababni tanlang")
    if WriteOffRequest.objects.filter(copy=copy, status=WriteOffStatus.PENDING).exists():
        raise RuleError("Bu nusxa uchun so'rov allaqachon yuborilgan")
    w = WriteOffRequest.objects.create(org=copy.org, copy=copy, reason=reason, note=note[:300], requested_by=user)
    log(user, "writeoff.requested", f"Hisobdan chiqarish so'rovi: {copy.barcode} («{copy.book.title}»)",
        writeoff_id=w.id)
    return w


@transaction.atomic
def decide_writeoff(user, w, approve):
    if w.status != WriteOffStatus.PENDING:
        raise RuleError("So'rov allaqachon ko'rib chiqilgan")
    w.status = WriteOffStatus.APPROVED if approve else WriteOffStatus.REJECTED
    w.decided_by = user
    w.decided_at = timezone.now()
    w.save(update_fields=["status", "decided_by", "decided_at"])
    if approve:
        copy = Copy.objects.select_for_update().get(pk=w.copy_id)
        open_loan = Loan.objects.filter(copy=copy, returned_at__isnull=True).first()
        if open_loan:  # yo'qolgan kitob: berish yopiladi, o'quvchi bloklanmaydi
            open_loan.returned_at = timezone.now()
            open_loan.returned_by = user
            open_loan.lost = True
            open_loan.save(update_fields=["returned_at", "returned_by", "lost"])
        for res in Reservation.objects.filter(held_copy=copy, status=ReservationStatus.READY):
            res.held_copy = None
            res.status = ReservationStatus.WAITING
            res.hold_until = None
            res.save(update_fields=["held_copy", "status", "hold_until", "updated_at"])
        copy.status = CopyStatus.WRITTEN_OFF
        copy.save(update_fields=["status"])
        assign_holds(copy.book)
    log(user, "writeoff.decided", f"Hisobdan chiqarish {'tasdiqlandi' if approve else 'rad etildi'}: "
        f"{w.copy.barcode}", writeoff_id=w.id)
    return w


# ---------- Qidiruv (FR-05) ----------

def search_books(org, q="", genre=""):
    from django.db.models import Count, Q

    qs = Book.objects.filter(org=org)
    q = (q or "").strip()
    if q:
        digits = q.replace("-", "").replace(" ", "")
        cond = Q(title__icontains=q) | Q(authors__icontains=q) | Q(genre__icontains=q)
        if digits.isdigit() or (digits[:-1].isdigit() and digits[-1:].upper() == "X"):
            cond |= Q(isbn=digits.upper())
        qs = qs.filter(cond)
    if genre:
        qs = qs.filter(genre__iexact=genre)
    return qs.annotate(
        total=Count("copies", filter=~Q(copies__status=CopyStatus.WRITTEN_OFF), distinct=True),
        available=Count("copies", filter=Q(copies__status=CopyStatus.AVAILABLE), distinct=True),
    )


# ---------- ISBN Scanner Queue (Mobile App → Desktop) ----------

def fetch_isbn_data(isbn):
    """Google Books va Open Library dan ISBN bo'yicha kitob malumotini olish."""
    isbn_clean = isbn.replace("-", "").replace(" ", "")
    
    # 1. Google Books API
    try:
        url = f"https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn_clean}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("totalItems", 0) > 0:
                item = data["items"][0]
                vol = item.get("volumeInfo", {})
                return {
                    "source": "google",
                    "title": vol.get("title", ""),
                    "authors": ", ".join(vol.get("authors", [])),
                    "publisher": vol.get("publisher", ""),
                    "published_date": vol.get("publishedDate", ""),
                    "pages": vol.get("pageCount"),
                    "language": vol.get("language", ""),
                    "description": vol.get("description", ""),
                    "thumbnail": vol.get("imageLinks", {}).get("thumbnail", ""),
                    "categories": ", ".join(vol.get("categories", [])),
                }
    except Exception as e:
        pass  # Fallback to Open Library
    
    # 2. Open Library API
    try:
        url = f"https://openlibrary.org/api/books?bibkeys=ISBN:{isbn_clean}&format=json&jscmd=data"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            key = f"ISBN:{isbn_clean}"
            if key in data:
                book = data[key]
                return {
                    "source": "openlibrary",
                    "title": book.get("title", ""),
                    "authors": ", ".join([a.get("name", "") for a in book.get("authors", [])]),
                    "publisher": ", ".join([p.get("name", "") for p in book.get("publishers", [])]),
                    "published_date": book.get("publish_date", ""),
                    "pages": book.get("number_of_pages"),
                    "language": "",
                    "description": book.get("notes", ""),
                    "thumbnail": book.get("cover", {}).get("medium", ""),
                    "categories": ", ".join([s.get("name", "") for s in book.get("subjects", [])[:3]]),
                }
    except Exception:
        pass
    
    return None


def scan_isbn(user, isbn):
    """Mobil ilovadan ISBN skaner qilish - navbatga qo'shish."""
    isbn_clean = isbn.replace("-", "").replace(" ", "")
    
    # Google Books dan malumot olish
    google_data = fetch_isbn_data(isbn_clean)
    
    # Navbatga qo'shish
    scanned = ScannedBook.objects.create(
        org=user.org,
        scanned_by=user,
        isbn=isbn_clean,
        google_data=google_data,
        status=ScannedBookStatus.PENDING,
    )
    
    log(user, "isbn_scanned", f"ISBN {isbn_clean} skaner qilindi (navbatga qo'shildi)", target=scanned)
    
    return scanned


def get_scan_queue(org, status=None):
    """Desktop uchun skaner qilingan ISBN navbatini ko'rish."""
    qs = ScannedBook.objects.filter(org=org)
    if status:
        qs = qs.filter(status=status)
    return qs.select_related("scanned_by", "processed_by", "created_book").order_by("-created_at")


def process_scan(user, scan_id, book_data, copies_count=1, shelf_code=""):
    """Desktop dan skaner qilingan ISBN ni qayta ishlash va kitob yaratish.
    
    Args:
        user: Kutubxonachi (desktop)
        scan_id: ScannedBook ID
        book_data: dict {title, authors, genre, publisher, year, pages, language, description, cover_url}
        copies_count: Nechta nusxa yaratish
        shelf_code: Javon kodi (barcha nusxalar uchun)
    
    Returns:
        (book, copies): Yaratilgan Book va Copy'lar ro'yxati
    """
    scanned = ScannedBook.objects.select_for_update().get(id=scan_id, org=user.org)
    
    if scanned.status != ScannedBookStatus.PENDING:
        raise RuleError(f"Bu ISBN allaqachon {scanned.get_status_display()}")
    
    # Status o'zgartirish
    scanned.status = ScannedBookStatus.PROCESSING
    scanned.save()
    
    try:
        with transaction.atomic():
            # Kitob yaratish
            book = Book.objects.create(
                org=user.org,
                isbn=scanned.isbn,
                title=book_data.get("title", ""),
                authors=book_data.get("authors", ""),
                genre=book_data.get("genre", ""),
                publisher=book_data.get("publisher", ""),
                year=book_data.get("year"),
                pages=book_data.get("pages"),
                language=book_data.get("language", ""),
                description=book_data.get("description", ""),
                cover_url=book_data.get("cover_url", ""),
            )
            
            # Copy limit tekshirish
            check_copy_limit(user.org, copies_count)
            
            # Nusxalar yaratish
            barcodes = _next_barcodes(user.org, copies_count)
            copies = []
            for barcode in barcodes:
                copy = Copy.objects.create(
                    org=user.org,
                    book=book,
                    barcode=barcode,
                    status=CopyStatus.AVAILABLE,
                )
                copies.append(copy)
            
            # Scan yakunlash
            scanned.status = ScannedBookStatus.COMPLETED
            scanned.processed_by = user
            scanned.processed_at = timezone.now()
            scanned.created_book = book
            scanned.save()
            
            log(user, "scan_processed", f"ISBN {scanned.isbn} qayta ishlandi: {book.title} ({copies_count} nusxa)", target=book)
            
            # Agar bu kitobga rezervatsiya bo'lsa, avtomatik hold qilish
            assign_holds(user.org, book)
            
            return book, copies
    
    except Exception as e:
        # Xato bo'lsa, status qaytarish
        scanned.status = ScannedBookStatus.PENDING
        scanned.save()
        raise


def reject_scan(user, scan_id, reason):
    """Desktop dan skaner qilingan ISBN ni bekor qilish."""
    scanned = ScannedBook.objects.select_for_update().get(id=scan_id, org=user.org)
    
    if scanned.status not in [ScannedBookStatus.PENDING, ScannedBookStatus.PROCESSING]:
        raise RuleError(f"Bu ISBN allaqachon {scanned.get_status_display()}")
    
    scanned.status = ScannedBookStatus.REJECTED
    scanned.processed_by = user
    scanned.processed_at = timezone.now()
    scanned.reject_reason = reason
    scanned.save()
    
    log(user, "scan_rejected", f"ISBN {scanned.isbn} bekor qilindi: {reason}", target=scanned)
    
    return scanned


# ---------- Scanner Session (QR kod orqali mobil va desktop bog'lash) ----------

import secrets
from datetime import timedelta
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


def create_scanner_session(user):
    """Desktop'da QR kod yaratish uchun session ochish."""
    from .models import ScannerSession
    
    session_id = secrets.token_urlsafe(16)
    expires_at = timezone.now() + timedelta(minutes=5)  # 5 daqiqa
    
    session = ScannerSession.objects.create(
        session_id=session_id,
        org=user.org,
        created_by=user,
        expires_at=expires_at,
    )
    
    log(user, "scanner_session_created", f"QR kod session yaratildi: {session_id}")
    
    return session


def scan_to_session(session_id, isbn):
    """Mobil ilovadan session'ga ISBN yuborish (WebSocket orqali desktop'ga)."""
    from .models import ScannerSession
    
    try:
        session = ScannerSession.objects.get(session_id=session_id, is_active=True)
    except ScannerSession.DoesNotExist:
        raise RuleError("Session topilmadi yoki muddati tugagan")
    
    if timezone.now() > session.expires_at:
        session.is_active = False
        session.save()
        raise RuleError("Session muddati tugagan (5 daqiqa)")
    
    # Google Books dan malumot olish
    google_data = fetch_isbn_data(isbn)
    
    # WebSocket orqali desktop'ga yuborish
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'scanner_{session_id}',
        {
            'type': 'isbn_scanned',
            'isbn': isbn,
            'google_data': google_data,
            'timestamp': timezone.now().isoformat(),
        }
    )
    
    # Session'ni yangilash
    session.last_scan_at = timezone.now()
    session.save()
    
    return session
