import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

from orgs.models import Organization

User = settings.AUTH_USER_MODEL

REVIEW_CRITERIA = ["Qiziqarlilik", "Tushunarlilik", "Foydalilik", "Til va uslub", "Tavsiya"]


class OrgScoped(models.Model):
    """Har bir jadvalda org_id (QARORLAR.md: ko'p muassasa)."""

    org = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="+")

    class Meta:
        abstract = True


class Book(OrgScoped):
    title = models.CharField(max_length=300)
    authors = models.CharField(max_length=300, blank=True)
    isbn = models.CharField(max_length=13, blank=True, db_index=True)
    genre = models.CharField(max_length=80, blank=True)
    publisher = models.CharField(max_length=200, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    pages = models.PositiveIntegerField(null=True, blank=True)
    language = models.CharField(max_length=40, blank=True)
    description = models.TextField(blank=True)
    cover_url = models.URLField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]
        indexes = [models.Index(fields=["org", "title"]), models.Index(fields=["org", "authors"])]

    def __str__(self):
        return self.title


class CopyStatus(models.TextChoices):
    AVAILABLE = "available", "Mavjud"
    LOANED = "loaned", "Berilgan"
    HELD = "held", "Band qilingan (kutmoqda)"
    WRITTEN_OFF = "written_off", "Hisobdan chiqarilgan"


class Copy(OrgScoped):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="copies")
    barcode = models.CharField(max_length=40)
    status = models.CharField(max_length=12, choices=CopyStatus.choices, default=CopyStatus.AVAILABLE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["barcode"]
        constraints = [models.UniqueConstraint(fields=["org", "barcode"], name="uniq_copy_barcode_per_org")]

    def __str__(self):
        return self.barcode


def new_link_code():
    # O'quvchi botga yozadigan bir martalik kod (adashtiriladigan harflarsiz)
    return "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))


class Member(OrgScoped):
    """O'quvchi (yoki boshqa kitobxon). Kutubxona kartasi = card_number."""

    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=32, blank=True)
    group = models.CharField(max_length=60, blank=True, help_text="Sinf yoki guruh")
    card_number = models.CharField(max_length=20)
    is_active = models.BooleanField(default=True)
    telegram_chat_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    link_code = models.CharField(max_length=12, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]
        constraints = [models.UniqueConstraint(fields=["org", "card_number"], name="uniq_card_per_org")]

    def __str__(self):
        return self.full_name

    def short_name(self):
        parts = self.full_name.split()
        return f"{parts[0]} {parts[1][0]}." if len(parts) > 1 else self.full_name

    def issue_link_code(self):
        self.link_code = new_link_code()
        return self.link_code


class Loan(OrgScoped):
    copy = models.ForeignKey(Copy, on_delete=models.PROTECT, related_name="loans")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="loans")
    issued_at = models.DateTimeField(default=timezone.now)
    due_date = models.DateField()
    returned_at = models.DateTimeField(null=True, blank=True)
    lost = models.BooleanField(default=False)
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="+")
    returned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    last_reminder_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-issued_at"]
        indexes = [models.Index(fields=["org", "returned_at", "due_date"])]
        constraints = [
            models.UniqueConstraint(
                fields=["copy"], condition=models.Q(returned_at__isnull=True), name="one_open_loan_per_copy"
            )
        ]

    @property
    def is_open(self):
        return self.returned_at is None

    def days_overdue(self, on=None):
        on = on or timezone.localdate()
        end = timezone.localdate(self.returned_at) if self.returned_at else on
        return max((end - self.due_date).days, 0)


class Penalty(OrgScoped):
    """FR-07: kechikish uchun ball va/yoki pul jarimasi."""

    loan = models.OneToOneField(Loan, on_delete=models.CASCADE, related_name="penalty")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="penalties")
    days_late = models.PositiveIntegerField()
    points = models.PositiveSmallIntegerField(default=0)
    amount = models.PositiveIntegerField(default=0)
    paid_at = models.DateTimeField(null=True, blank=True)
    paid_recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    forgiven_at = models.DateTimeField(null=True, blank=True)
    forgiven_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    forgive_reason = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_open(self):
        return self.forgiven_at is None and (self.amount == 0 or self.paid_at is None)


class ReservationStatus(models.TextChoices):
    WAITING = "waiting", "Navbatda"
    READY = "ready", "Kitob tayyor"
    FULFILLED = "fulfilled", "Berildi"
    CANCELLED = "cancelled", "Bekor qilindi"
    EXPIRED = "expired", "Muddati o'tdi"


class Reservation(OrgScoped):
    """FR-06: band qilish va navbat."""

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reservations")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="reservations")
    status = models.CharField(max_length=10, choices=ReservationStatus.choices, default=ReservationStatus.WAITING)
    held_copy = models.ForeignKey(Copy, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    hold_until = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]

    ACTIVE = (ReservationStatus.WAITING, ReservationStatus.READY)


class ReviewStatus(models.TextChoices):
    PENDING = "pending", "Kutilmoqda"
    APPROVED = "approved", "Ko'rinadi"
    HIDDEN = "hidden", "Yashirilgan"


class Review(OrgScoped):
    """FR-10: 5 mezon bo'yicha 1-5 baho va sharh."""

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reviews")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="reviews")
    loan = models.OneToOneField(Loan, on_delete=models.SET_NULL, null=True, blank=True, related_name="review")
    scores = models.JSONField(help_text="5 ta son, REVIEW_CRITERIA tartibida")
    text = models.TextField(max_length=1000, blank=True)
    status = models.CharField(max_length=10, choices=ReviewStatus.choices, default=ReviewStatus.PENDING)
    moderated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def average(self):
        return round(sum(self.scores) / len(self.scores), 2) if self.scores else 0


class RatingSession(models.Model):
    """Botdagi baholash jarayoni holati (qaytarishdan keyin)."""

    loan = models.OneToOneField(Loan, on_delete=models.CASCADE, related_name="rating_session")
    scores = models.JSONField(default=list)
    awaiting_text = models.BooleanField(default=False)
    done = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class WriteOffStatus(models.TextChoices):
    PENDING = "pending", "Kutilmoqda"
    APPROVED = "approved", "Tasdiqlangan"
    REJECTED = "rejected", "Rad etilgan"


class WriteOffRequest(OrgScoped):
    """Kitobni hisobdan chiqarish: kutubxonachi so'raydi, admin tasdiqlaydi."""

    REASONS = [("lost", "Yo'qolgan"), ("damaged", "Shikastlangan"), ("worn", "Eskirgan"), ("other", "Boshqa")]

    copy = models.ForeignKey(Copy, on_delete=models.CASCADE, related_name="writeoffs")
    reason = models.CharField(max_length=10, choices=REASONS)
    note = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=10, choices=WriteOffStatus.choices, default=WriteOffStatus.PENDING)
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="+")
    decided_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ScannedBookStatus(models.TextChoices):
    """Mobil ilovadan skaner qilingan ISBN holati."""

    PENDING = "pending", "Kutilmoqda"
    PROCESSING = "processing", "Jarayonda"
    COMPLETED = "completed", "Saqlangan"
    REJECTED = "rejected", "Bekor qilingan"


class ScannedBook(OrgScoped):
    """Mobil ilovadan skaner qilingan ISBN navbati (Variant 2)."""

    scanned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="scanned_books")
    isbn = models.CharField(max_length=20)

    # Google Books / Open Library dan avtomatik olingan malumotlar
    google_data = models.JSONField(null=True, blank=True, help_text="API dan kelgan JSON: title, authors, ...")

    # Status
    status = models.CharField(max_length=12, choices=ScannedBookStatus.choices, default=ScannedBookStatus.PENDING)

    # Desktop da kim saqladi
    processed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="processed_scans"
    )
    processed_at = models.DateTimeField(null=True, blank=True)

    # Agar bekor qilingan bo'lsa, sababi
    reject_reason = models.CharField(max_length=300, blank=True)

    # Yaratilgan kitob (agar completed bo'lsa)
    created_book = models.ForeignKey(Book, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["org", "status", "created_at"])]

    def __str__(self):
        return f"ISBN {self.isbn} - {self.get_status_display()}"


class ScannerSession(models.Model):
    """QR kod orqali mobil va desktop bog'lash uchun session."""

    session_id = models.CharField(max_length=32, unique=True, db_index=True)
    org = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="+")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()  # 5 daqiqa
    last_scan_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Session {self.session_id}"
