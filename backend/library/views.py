import io

import qrcode
import qrcode.image.svg
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from accounts.permissions import IsLibrarian, IsOrgAdmin, IsOrgStaff
from audit.models import AuditLog
from audit.services import log
from config.exceptions import RuleError

from . import services
from .ratings import ratings_for
from .models import (REVIEW_CRITERIA, Book, Copy, CopyStatus, Loan, Member, Penalty, Reservation, Review,
                     ReviewStatus, WriteOffRequest, WriteOffStatus)
from .serializers import (BookSerializer, CopySerializer, LoanSerializer, MemberSerializer, PenaltySerializer,
                          ReservationSerializer, ReviewSerializer, WriteOffSerializer)


def qr_svg(data):
    img = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return HttpResponse(buf.getvalue(), content_type="image/svg+xml")


class RoleMixin:
    """O'qish: barcha xodim; yozish: kutubxonachi. action_perms bilan o'zgartiriladi."""

    read_perm = IsOrgStaff
    write_perm = IsLibrarian
    action_perms = {}

    def get_permissions(self):
        p = self.action_perms.get(self.action)
        if p is None:
            p = self.read_perm if self.action in ("list", "retrieve") else self.write_perm
        return [p()]

    @property
    def org(self):
        return self.request.user.org


class BookViewSet(RoleMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                  mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = BookSerializer

    def get_queryset(self):
        p = self.request.query_params
        return services.search_books(self.org, p.get("q", ""), p.get("genre", "")).order_by("title")

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        if self.action in ("list", "retrieve"):
            ctx["ratings"] = ratings_for(self.org)
        return ctx

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        isbn = s.validated_data.get("isbn")
        if isbn and Book.objects.filter(org=self.org, isbn=isbn).exists():
            raise RuleError("Bu ISBN bilan kitob katalogda bor. Unga nusxa qo'shing", code="isbn_exists")
        try:
            count = int(request.data.get("copies", 1) or 0)
        except (TypeError, ValueError):
            raise RuleError("Nusxalar soni noto'g'ri")
        barcodes = request.data.get("barcodes") or []
        if count or barcodes:
            services.check_copy_limit(self.org, len(barcodes) or count)
        book = s.save(org=self.org)
        log(request.user, "catalog.book_added", f"Kitob qo'shildi: «{book.title}»", book_id=book.id)
        copies = services.add_copies(request.user, book, count=count, barcodes=barcodes) if (count or barcodes) \
            else []
        data = BookSerializer(book).data
        data["copies"] = [c.barcode for c in copies]
        return Response(data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        book = serializer.save()
        log(self.request.user, "catalog.book_updated", f"Kitob tahrirlandi: «{book.title}»", book_id=book.id)

    def retrieve(self, request, *args, **kwargs):
        book = self.get_object()
        data = BookSerializer(book, context=self.get_serializer_context()).data
        data["copies"] = CopySerializer(book.copies.all(), many=True).data
        data["queue"] = Reservation.objects.filter(book=book, status__in=Reservation.ACTIVE).count()
        data["criteria"] = REVIEW_CRITERIA
        return Response(data)

    @action(detail=True, methods=["post"])
    def copies(self, request, pk=None):
        book = self.get_object()
        try:
            count = int(request.data.get("count") or 0)
        except (TypeError, ValueError):
            raise RuleError("Nusxalar soni noto'g'ri")
        copies = services.add_copies(request.user, book, count=count, barcodes=request.data.get("barcodes") or [])
        return Response(CopySerializer(copies, many=True).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def genres(self, request):
        g = Book.objects.filter(org=self.org).exclude(genre="").values_list("genre", flat=True).distinct()
        return Response(sorted(set(g)))

    @action(detail=False, methods=["post"], url_path="import", parser_classes=[MultiPartParser])
    def import_xlsx(self, request):
        """Excel'dan katalog: nomi | muallif | isbn | janr | nashriyot | yili | nusxa."""
        from .importer import import_books

        f = request.FILES.get("file")
        if not f:
            raise RuleError("Excel faylini tanlang")
        result = import_books(request.user, f)
        return Response(result)


class CopyViewSet(RoleMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = CopySerializer

    def get_queryset(self):
        qs = Copy.objects.filter(org=self.org).select_related("book")
        p = self.request.query_params
        if p.get("barcode"):
            qs = qs.filter(barcode=p["barcode"].strip())
        if p.get("book"):
            qs = qs.filter(book_id=p["book"])
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        return qs

    @action(detail=True, methods=["get"])
    def label(self, request, pk=None):
        return qr_svg(self.get_object().barcode)


class MemberViewSet(RoleMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                    mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = MemberSerializer

    def get_queryset(self):
        qs = Member.objects.filter(org=self.org).annotate(
            open_loans=Count("loans", filter=Q(loans__returned_at__isnull=True))).order_by("full_name", "id")
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(card_number=q) | Q(phone__icontains=q) |
                           Q(group__icontains=q))
        return qs

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        m = services.register_member(request.user, d["full_name"], d.get("phone", ""), d.get("group", ""),
                                     request.data.get("card_number", ""))
        return Response(MemberSerializer(m).data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        if serializer.validated_data.get("is_active") and not serializer.instance.is_active:
            services.check_member_limit(self.org)
        m = serializer.save()
        log(self.request.user, "member.updated", f"O'quvchi ma'lumotlari o'zgardi: karta #{m.card_number}",
            member_id=m.id)

    def retrieve(self, request, *args, **kwargs):
        m = self.get_object()
        data = MemberSerializer(m).data
        loans = Loan.objects.filter(member=m).select_related("copy__book", "issued_by")
        data["loans"] = LoanSerializer(loans[:50], many=True).data
        data["penalties"] = PenaltySerializer(m.penalties.select_related("loan__copy__book"), many=True).data
        data["reservations"] = ReservationSerializer(
            m.reservations.filter(status__in=Reservation.ACTIVE).select_related("book", "held_copy"), many=True).data
        data["points"] = m.penalties.filter(forgiven_at__isnull=True).aggregate(s=Sum("points"))["s"] or 0
        try:
            services.check_can_borrow(m)
            data["can_borrow"] = {"ok": True, "message": ""}
        except RuleError as e:
            data["can_borrow"] = {"ok": False, "message": e.message}
        return Response(data)

    @action(detail=True, methods=["post"], url_path="link-code")
    def link_code(self, request, pk=None):
        """FR-09: yangi bir martalik bot kodi."""
        m = self.get_object()
        code = m.issue_link_code()
        m.save(update_fields=["link_code"])
        log(request.user, "member.link_code", f"Bot kodi yangilandi: karta #{m.card_number}", member_id=m.id)
        return Response({"link_code": code, "bot_username": _bot_username()})

    @action(detail=True, methods=["get"])
    def card(self, request, pk=None):
        """FR-02: kutubxona kartasi QR kodi (karta raqami)."""
        return qr_svg(self.get_object().card_number)


def _bot_username():
    from django.conf import settings

    return settings.TELEGRAM_BOT_USERNAME


class LoanViewSet(RoleMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = LoanSerializer

    def get_queryset(self):
        qs = Loan.objects.filter(org=self.org).select_related("copy__book", "member", "issued_by")
        p = self.request.query_params
        today = timezone.localdate()
        if p.get("state") == "open":
            qs = qs.filter(returned_at__isnull=True)
        elif p.get("state") == "overdue":
            qs = qs.filter(returned_at__isnull=True, due_date__lt=today)
        elif p.get("state") == "returned":
            qs = qs.filter(returned_at__isnull=False)
        if p.get("member"):
            qs = qs.filter(member_id=p["member"])
        if p.get("q"):
            q = p["q"].strip()
            qs = qs.filter(Q(member__full_name__icontains=q) | Q(copy__book__title__icontains=q) |
                           Q(copy__barcode=q) | Q(member__card_number=q))
        return qs.order_by("due_date") if p.get("state") in ("open", "overdue") else qs

    @action(detail=False, methods=["get"])
    def check(self, request):
        """UC-01 2-qadam: kartani skanerlagach o'quvchini tekshirish."""
        m = services.find_member(self.org, request.query_params.get("card", ""))
        open_loans = Loan.objects.filter(member=m, returned_at__isnull=True).select_related("copy__book")
        try:
            services.check_can_borrow(m)
            ok, msg = True, ""
        except RuleError as e:
            ok, msg = False, e.message
        return Response({"member": MemberSerializer(m).data, "open_loans": LoanSerializer(open_loans, many=True).data,
                         "can_borrow": ok, "message": msg,
                         "max_loans": self.org.get_settings().max_loans})

    @action(detail=False, methods=["post"])
    def lend(self, request):
        loan = services.lend(request.user, request.data.get("card", ""), request.data.get("barcode", ""))
        data = LoanSerializer(loan).data
        data["message"] = (f"«{loan.copy.book.title}» {loan.member.full_name}ga berildi. "
                           f"Muddat: {loan.due_date:%d.%m.%Y}")
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="return")
    def return_(self, request):
        r = services.return_copy(request.user, request.data.get("barcode", ""))
        loan, p, nxt = r["loan"], r["penalty"], r["next_reservation"]
        msg = f"«{loan.copy.book.title}» qabul qilindi."
        if p:
            parts = []
            if p.points:
                parts.append(f"{p.points} ball")
            if p.amount:
                parts.append(f"{p.amount:,} so'm".replace(",", " "))
            msg += f" {p.days_late} kun kechikkan, jarima: {', '.join(parts)}."
        if nxt:
            msg += (f" Navbatdagi {nxt.member.full_name} uchun band qilindi ({nxt.held_copy.barcode}), "
                    f"Telegram xabari yuborildi." if nxt.member.telegram_chat_id else
                    f" Navbatdagi {nxt.member.full_name} uchun band qilindi, unga o'zingiz xabar bering "
                    f"(bot ulanmagan).")
        if r["rating_requested"]:
            msg += " O'quvchiga botda baholash so'rovi yuborildi."
        return Response({"loan": LoanSerializer(loan).data, "penalty": PenaltySerializer(p).data if p else None,
                         "message": msg})


class PenaltyViewSet(RoleMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = PenaltySerializer
    action_perms = {"pay": IsLibrarian, "forgive": IsOrgAdmin}

    def get_queryset(self):
        qs = Penalty.objects.filter(org=self.org).select_related("member", "loan__copy__book")
        st = self.request.query_params.get("state")
        if st == "open":
            qs = qs.filter(forgiven_at__isnull=True).filter(Q(amount=0) | Q(paid_at__isnull=True))
        elif st == "unpaid":
            qs = qs.filter(forgiven_at__isnull=True, paid_at__isnull=True, amount__gt=0)
        if self.request.query_params.get("member"):
            qs = qs.filter(member_id=self.request.query_params["member"])
        return qs

    @action(detail=True, methods=["post"])
    def pay(self, request, pk=None):
        return Response(PenaltySerializer(services.record_payment(request.user, self.get_object())).data)

    @action(detail=True, methods=["post"])
    def forgive(self, request, pk=None):
        p = services.forgive(request.user, self.get_object(), str(request.data.get("reason", "")))
        return Response(PenaltySerializer(p).data)


class ReservationViewSet(RoleMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ReservationSerializer
    read_perm = IsLibrarian

    def get_queryset(self):
        qs = Reservation.objects.filter(org=self.org).select_related("book", "member", "held_copy")
        if self.request.query_params.get("all") != "1":
            qs = qs.filter(status__in=Reservation.ACTIVE)
        return qs

    def create(self, request):
        m = services.find_member(self.org, request.data.get("card", ""))
        book = Book.objects.filter(org=self.org, pk=request.data.get("book")).first()
        if not book:
            raise RuleError("Kitob topilmadi", status_code=404)
        r = services.reserve(m, book, actor=request.user)
        return Response(ReservationSerializer(r).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        r = services.cancel_reservation(self.get_object(), actor=request.user)
        return Response(ReservationSerializer(r).data)


class ReviewViewSet(RoleMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """Sharhlarga ruxsat berish va yashirish: kutubxonachi (ROLLAR.md)."""

    serializer_class = ReviewSerializer
    read_perm = IsLibrarian

    def get_queryset(self):
        qs = Review.objects.filter(org=self.org).select_related("book", "member")
        st = self.request.query_params.get("status")
        return qs.filter(status=st) if st else qs

    @action(detail=True, methods=["post"])
    def moderate(self, request, pk=None):
        r = services.moderate_review(request.user, self.get_object(), request.data.get("status"))
        return Response(ReviewSerializer(r).data)


class WriteOffViewSet(RoleMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = WriteOffSerializer
    action_perms = {"approve": IsOrgAdmin, "reject": IsOrgAdmin}

    def get_queryset(self):
        qs = WriteOffRequest.objects.filter(org=self.org).select_related("copy__book", "requested_by")
        st = self.request.query_params.get("status")
        return qs.filter(status=st) if st else qs

    def create(self, request):
        copy = services.find_copy(self.org, request.data.get("barcode", ""))
        w = services.request_writeoff(request.user, copy, request.data.get("reason", ""),
                                      str(request.data.get("note", "")))
        return Response(WriteOffSerializer(w).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return Response(WriteOffSerializer(services.decide_writeoff(request.user, self.get_object(), True)).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return Response(WriteOffSerializer(services.decide_writeoff(request.user, self.get_object(), False)).data)


@api_view(["GET"])
@permission_classes([IsOrgStaff])
def dashboard(request):
    """Kundalik ko'rsatkichlar (ROLLAR.md: admin va kutubxonachi uchun sonlar)."""
    org = request.user.org
    today = timezone.localdate()
    loans = Loan.objects.filter(org=org)
    return Response({
        "issued_today": loans.filter(issued_at__date=today).count(),
        "returned_today": loans.filter(returned_at__date=today).count(),
        "open": loans.filter(returned_at__isnull=True).count(),
        "overdue": loans.filter(returned_at__isnull=True, due_date__lt=today).count(),
        "due_today": loans.filter(returned_at__isnull=True, due_date=today).count(),
        "members": Member.objects.filter(org=org, is_active=True).count(),
        "copies": Copy.objects.filter(org=org).exclude(status=CopyStatus.WRITTEN_OFF).count(),
        "reservations": Reservation.objects.filter(org=org, status__in=Reservation.ACTIVE).count(),
        "pending_reviews": Review.objects.filter(org=org, status=ReviewStatus.PENDING).count(),
        "pending_writeoffs": WriteOffRequest.objects.filter(org=org, status=WriteOffStatus.PENDING).count(),
        "unpaid_money": Penalty.objects.filter(org=org, forgiven_at__isnull=True, paid_at__isnull=True)
        .aggregate(s=Sum("amount"))["s"] or 0,
    })


@api_view(["GET"])
@permission_classes([IsOrgAdmin])
def org_audit(request):
    """FR-15: muassasa jurnali (faqat admin)."""
    qs = AuditLog.objects.filter(org=request.user.org)
    p = request.query_params
    if p.get("action"):
        qs = qs.filter(action__startswith=p["action"])
    if p.get("q"):
        qs = qs.filter(Q(summary__icontains=p["q"]) | Q(actor_name__icontains=p["q"]))
    return Response([{"at": e.created_at, "actor": e.actor_name, "action": e.action, "summary": e.summary}
                     for e in qs[:300]])


# ---------- ISBN Scanner Queue API ----------

from .serializers import ScannedBookSerializer


@api_view(["POST"])
@permission_classes([IsOrgStaff])
def scan_isbn_view(request):
    """Mobil ilovadan ISBN skaner qilish (POST /api/library/scan-isbn/)
    
    Request body:
        {
            "isbn": "978-5-17-123456-7"
        }
    
    Response:
        {
            "id": 123,
            "isbn": "9785171234567",
            "google_data": {...},
            "status": "pending",
            "created_at": "2026-11-29T12:34:56Z"
        }
    """
    isbn = request.data.get("isbn", "").strip()
    if not isbn:
        return Response({"error": "ISBN kiritilmagan"}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        scanned = services.scan_isbn(request.user, isbn)
        return Response(ScannedBookSerializer(scanned).data, status=status.HTTP_201_CREATED)
    except RuleError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([IsOrgStaff])
def scan_queue_view(request):
    """Desktop uchun skaner qilingan ISBN navbati (GET /api/library/scan-queue/)
    
    Query params:
        ?status=pending  (opsional: pending, processing, completed, rejected)
    
    Response:
        [
            {
                "id": 123,
                "isbn": "9785171234567",
                "google_data": {...},
                "status": "pending",
                "scanned_by": {"id": 5, "username": "chl145.kutubxonachi1"},
                "created_at": "2026-11-29T12:34:56Z"
            },
            ...
        ]
    """
    status_filter = request.query_params.get("status")
    queue = services.get_scan_queue(request.user.org, status=status_filter)
    return Response(ScannedBookSerializer(queue, many=True).data)


@api_view(["GET"])
@permission_classes([IsOrgStaff])
def scan_detail_view(request, scan_id):
    """Bitta skaner qilingan ISBN haqida malumot (GET /api/library/scan-queue/<id>/)
    
    Response:
        {
            "id": 123,
            "isbn": "9785171234567",
            "google_data": {
                "source": "google",
                "title": "Yevgeniy Onegin",
                "authors": "Pushkin A.S.",
                "publisher": "AST",
                "published_date": "2020",
                "pages": 416,
                "language": "ru",
                "description": "...",
                "thumbnail": "https://...",
                "categories": "Fiction, Poetry"
            },
            "status": "pending",
            "scanned_by": {"id": 5, "username": "chl145.kutubxonachi1", "full_name": "Ali Valiyev"},
            "created_at": "2026-11-29T12:34:56Z"
        }
    """
    from .models import ScannedBook
    
    try:
        scanned = ScannedBook.objects.select_related("scanned_by").get(id=scan_id, org=request.user.org)
        return Response(ScannedBookSerializer(scanned).data)
    except ScannedBook.DoesNotExist:
        return Response({"error": "Topilmadi"}, status=status.HTTP_404_NOT_FOUND)


@api_view(["POST"])
@permission_classes([IsLibrarian])
def process_scan_view(request, scan_id):
    """Desktop dan skaner qilingan ISBN ni qayta ishlash (POST /api/library/scan-queue/<id>/process/)
    
    Request body:
        {
            "title": "Yevgeniy Onegin",
            "authors": "Pushkin A.S.",
            "genre": "Badiiy adabiyot",
            "publisher": "AST",
            "year": 2020,
            "pages": 416,
            "language": "Rus",
            "description": "...",
            "cover_url": "https://...",
            "copies_count": 3,
            "shelf_code": "A-15-3"
        }
    
    Response:
        {
            "book": {...},
            "copies": [{...}, {...}, {...}],
            "scan": {...}
        }
    """
    book_data = {
        "title": request.data.get("title", ""),
        "authors": request.data.get("authors", ""),
        "genre": request.data.get("genre", ""),
        "publisher": request.data.get("publisher", ""),
        "year": request.data.get("year"),
        "pages": request.data.get("pages"),
        "language": request.data.get("language", ""),
        "description": request.data.get("description", ""),
        "cover_url": request.data.get("cover_url", ""),
    }
    
    copies_count = int(request.data.get("copies_count", 1))
    shelf_code = request.data.get("shelf_code", "")
    
    try:
        book, copies = services.process_scan(request.user, scan_id, book_data, copies_count, shelf_code)
        
        from .models import ScannedBook
        scanned = ScannedBook.objects.get(id=scan_id)
        
        return Response(
            {
                "book": BookSerializer(book).data,
                "copies": CopySerializer(copies, many=True).data,
                "scan": ScannedBookSerializer(scanned).data,
            },
            status=status.HTTP_201_CREATED,
        )
    except RuleError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([IsLibrarian])
def reject_scan_view(request, scan_id):
    """Desktop dan skaner qilingan ISBN ni bekor qilish (POST /api/library/scan-queue/<id>/reject/)
    
    Request body:
        {
            "reason": "Noto'g'ri ISBN yoki takroriy kitob"
        }
    
    Response:
        {
            "id": 123,
            "status": "rejected",
            "reject_reason": "Noto'g'ri ISBN yoki takroriy kitob"
        }
    """
    reason = request.data.get("reason", "").strip()
    if not reason:
        return Response({"error": "Sababi kiritilmagan"}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        scanned = services.reject_scan(request.user, scan_id, reason)
        return Response(ScannedBookSerializer(scanned).data)
    except RuleError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ---------- Scanner Session API (QR kod) ----------

@api_view(["POST"])
@permission_classes([IsLibrarian])
def create_scanner_session_view(request):
    """Desktop'da QR kod yaratish (POST /api/library/scanner-session/create/)
    
    Response:
        {
            "session_id": "abc123...",
            "qr_url": "/api/library/scanner-session/abc123.../qr",
            "expires_at": "2026-11-29T13:05:42Z"
        }
    """
    session = services.create_scanner_session(request.user)
    return Response({
        "session_id": session.session_id,
        "qr_url": f"/api/library/scanner-session/{session.session_id}/qr",
        "ws_url": f"ws://{request.get_host()}/ws/scanner/{session.session_id}/",
        "expires_at": session.expires_at.isoformat(),
    }, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def scanner_session_qr_view(request, session_id):
    """QR kod SVG (GET /api/library/scanner-session/<session_id>/qr)"""
    from .models import ScannerSession
    
    try:
        session = ScannerSession.objects.get(session_id=session_id, is_active=True)
    except ScannerSession.DoesNotExist:
        return Response({"error": "Session topilmadi"}, status=status.HTTP_404_NOT_FOUND)
    
    if timezone.now() > session.expires_at:
        return Response({"error": "Session muddati tugagan"}, status=status.HTTP_410_GONE)
    
    # QR kod ichida mobil ilova uchun URL
    mobile_url = f"https://{request.get_host()}/mobile-scanner.html?session={session_id}"
    
    return qr_svg(mobile_url)


@api_view(["POST"])
def scan_to_session_view(request, session_id):
    """Mobil ilovadan ISBN ni session'ga yuborish (POST /api/library/scanner-session/<session_id>/scan)
    
    Request body:
        {
            "isbn": "9785171234567"
        }
    
    Response:
        {
            "success": true,
            "message": "Desktop'ga yuborildi"
        }
    """
    isbn = request.data.get("isbn", "").strip()
    if not isbn:
        return Response({"error": "ISBN kiritilmagan"}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        services.scan_to_session(session_id, isbn)
        return Response({
            "success": True,
            "message": "Desktop'ga yuborildi",
            "isbn": isbn,
        })
    except RuleError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
def mobile_qr_login_view(request, session_id):
    """Mobil ilovadan QR kod orqali login (POST /api/library/scanner-session/<session_id>/mobile-login)
    
    Response:
        {
            "token": "abc123...",
            "user": {...}
        }
    """
    from .models import ScannerSession
    from rest_framework.authtoken.models import Token
    
    try:
        session = ScannerSession.objects.select_related('created_by').get(
            session_id=session_id,
            is_active=True
        )
    except ScannerSession.DoesNotExist:
        return Response({"error": "Session topilmadi"}, status=status.HTTP_404_NOT_FOUND)
    
    if timezone.now() > session.expires_at:
        return Response({"error": "Session muddati tugagan"}, status=status.HTTP_410_GONE)
    
    # Desktop'dagi kutubxonachi token'ini mobil ilovaga berish
    user = session.created_by
    token, _ = Token.objects.get_or_create(user=user)
    
    log(user, "mobile_qr_login", f"Mobil ilovadan QR orqali login: session {session_id}")
    
    from accounts.serializers import UserSerializer
    return Response({
        "token": token.key,
        "user": UserSerializer(user).data,
    })
