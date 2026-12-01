from django.utils import timezone
from rest_framework import serializers

from .models import (REVIEW_CRITERIA, Book, Copy, Loan, Member, Penalty, Reservation, Review, WriteOffRequest)


def isbn_ok(code):
    if len(code) == 13 and code.isdigit():
        s = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(code[:12]))
        return (10 - s % 10) % 10 == int(code[12])
    if len(code) == 10 and code[:9].isdigit() and (code[9].isdigit() or code[9] == "X"):
        s = sum(int(c) * (10 - i) for i, c in enumerate(code[:9]))
        return (10 if code[9] == "X" else int(code[9])) == (11 - s % 11) % 11
    return False


class BookSerializer(serializers.ModelSerializer):
    total = serializers.IntegerField(read_only=True, default=None)
    available = serializers.IntegerField(read_only=True, default=None)
    rating = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = ["id", "title", "authors", "isbn", "genre", "publisher", "year", "pages", "language",
                  "description", "cover_url", "total", "available", "rating", "created_at"]
        read_only_fields = ["created_at"]

    def validate_isbn(self, v):
        v = (v or "").replace("-", "").replace(" ", "").upper()
        if v and not isbn_ok(v):
            raise serializers.ValidationError("ISBN noto'g'ri (10 yoki 13 xona, tekshiruv raqami mos emas)")
        return v

    def validate_title(self, v):
        if not v.strip():
            raise serializers.ValidationError("Kitob nomini kiriting")
        return v.strip()

    def get_rating(self, b):
        ratings = self.context.get("ratings")
        if ratings is None:
            return None
        return ratings.get(b.id)


class CopySerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    book_title = serializers.CharField(source="book.title", read_only=True)

    class Meta:
        model = Copy
        fields = ["id", "barcode", "status", "status_label", "book", "book_title", "created_at"]


class MemberSerializer(serializers.ModelSerializer):
    open_loans = serializers.IntegerField(read_only=True, default=None)
    telegram_linked = serializers.SerializerMethodField()

    class Meta:
        model = Member
        fields = ["id", "full_name", "phone", "group", "card_number", "is_active", "telegram_linked", "link_code",
                  "open_loans", "created_at"]
        read_only_fields = ["card_number", "link_code", "created_at"]

    def get_telegram_linked(self, m):
        return bool(m.telegram_chat_id)


class LoanSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source="copy.book.title", read_only=True)
    barcode = serializers.CharField(source="copy.barcode", read_only=True)
    member_name = serializers.CharField(source="member.full_name", read_only=True)
    card_number = serializers.CharField(source="member.card_number", read_only=True)
    days_left = serializers.SerializerMethodField()
    issued_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Loan
        fields = ["id", "book_title", "barcode", "member", "member_name", "card_number", "issued_at", "due_date",
                  "returned_at", "lost", "days_left", "issued_by_name"]

    def get_days_left(self, loan):
        if loan.returned_at:
            return None
        return (loan.due_date - timezone.localdate()).days

    def get_issued_by_name(self, loan):
        return str(loan.issued_by) if loan.issued_by else ""


class PenaltySerializer(serializers.ModelSerializer):
    member_name = serializers.CharField(source="member.full_name", read_only=True)
    card_number = serializers.CharField(source="member.card_number", read_only=True)
    book_title = serializers.CharField(source="loan.copy.book.title", read_only=True)
    state = serializers.SerializerMethodField()

    class Meta:
        model = Penalty
        fields = ["id", "member", "member_name", "card_number", "book_title", "days_late", "points", "amount",
                  "paid_at", "forgiven_at", "forgive_reason", "state", "created_at"]

    def get_state(self, p):
        if p.forgiven_at:
            return "forgiven"
        if p.amount and p.paid_at:
            return "paid"
        if p.amount:
            return "unpaid"
        return "points"


class ReservationSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source="book.title", read_only=True)
    member_name = serializers.CharField(source="member.full_name", read_only=True)
    card_number = serializers.CharField(source="member.card_number", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    held_barcode = serializers.CharField(source="held_copy.barcode", read_only=True, default=None)

    class Meta:
        model = Reservation
        fields = ["id", "book", "book_title", "member", "member_name", "card_number", "status", "status_label",
                  "held_barcode", "hold_until", "created_at"]


class ReviewSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source="book.title", read_only=True)
    author = serializers.SerializerMethodField()
    average = serializers.FloatField(read_only=True)
    criteria = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ["id", "book", "book_title", "author", "scores", "criteria", "average", "text", "status",
                  "created_at"]

    def get_author(self, r):
        return r.member.short_name()

    def get_criteria(self, r):
        return REVIEW_CRITERIA


class WriteOffSerializer(serializers.ModelSerializer):
    barcode = serializers.CharField(source="copy.barcode", read_only=True)
    book_title = serializers.CharField(source="copy.book.title", read_only=True)
    reason_label = serializers.CharField(source="get_reason_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    requested_by_name = serializers.SerializerMethodField()
    copy_loaned = serializers.SerializerMethodField()

    class Meta:
        model = WriteOffRequest
        fields = ["id", "barcode", "book_title", "reason", "reason_label", "note", "status", "status_label",
                  "requested_by_name", "copy_loaned", "created_at", "decided_at"]

    def get_requested_by_name(self, w):
        return str(w.requested_by) if w.requested_by else ""

    def get_copy_loaned(self, w):
        return w.copy.status == "loaned"


# ---------- ISBN Scanner Queue Serializer ----------

from .models import ScannedBook


class SimpleUserSerializer(serializers.Serializer):
    """Foydalanuvchi haqida qisqacha malumot."""

    id = serializers.IntegerField()
    username = serializers.CharField()
    full_name = serializers.CharField(source="get_full_name")


class ScannedBookSerializer(serializers.ModelSerializer):
    """Mobil ilovadan skaner qilingan ISBN navbati."""

    scanned_by = SimpleUserSerializer(read_only=True)
    processed_by = SimpleUserSerializer(read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    created_book_id = serializers.IntegerField(source="created_book.id", read_only=True, allow_null=True)

    class Meta:
        model = ScannedBook
        fields = [
            "id",
            "isbn",
            "google_data",
            "status",
            "status_label",
            "scanned_by",
            "processed_by",
            "processed_at",
            "reject_reason",
            "created_book_id",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "status_label",
            "scanned_by",
            "processed_by",
            "processed_at",
            "reject_reason",
            "created_book_id",
            "created_at",
        ]
