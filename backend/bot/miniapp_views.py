"""Telegram Mini App API (o'quvchi). Har so'rovda X-Telegram-Init-Data sarlavhasi tekshiriladi."""
from django.db.models import Sum
from django.utils import timezone
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from config.exceptions import RuleError
from library import services
from library.models import REVIEW_CRITERIA, Book, Loan, Member, Reservation, Review, ReviewStatus
from library.ratings import ratings_for
from library.serializers import ReservationSerializer

from .webapp import verify_init_data


def current_member(request):
    user = verify_init_data(request.headers.get("X-Telegram-Init-Data", ""))
    if not user:
        raise RuleError("Telegram ma'lumotlari tasdiqlanmadi. Mini App'ni bot ichidan oching", status_code=401)
    m = Member.objects.select_related("org").filter(telegram_chat_id=user["id"], is_active=True).first()
    if not m:
        raise RuleError("Bot kartaga ulanmagan. Avval botga karta kodini yuboring", code="not_linked",
                        status_code=403)
    if not m.org.can_work or not m.org.feature("miniapp"):
        raise RuleError("Mini App bu kutubxonada yoqilmagan", status_code=403)
    return m


def miniapp_view(methods):
    def deco(fn):
        return api_view(methods)(authentication_classes([])(permission_classes([AllowAny])(fn)))
    return deco


def book_brief(b, r):
    rt = r.get(b.id)
    return {"id": b.id, "title": b.title, "authors": b.authors, "genre": b.genre, "cover_url": b.cover_url,
            "available": b.available, "total": b.total, "rating": rt}


@miniapp_view(["GET"])
def me(request):
    m = current_member(request)
    today = timezone.localdate()
    loans = Loan.objects.filter(member=m, returned_at__isnull=True).select_related("copy__book")
    unpaid = m.penalties.filter(forgiven_at__isnull=True, paid_at__isnull=True).aggregate(s=Sum("amount"))["s"] or 0
    points = m.penalties.filter(forgiven_at__isnull=True).aggregate(s=Sum("points"))["s"] or 0
    return Response({
        "full_name": m.full_name, "card_number": m.card_number, "org": m.org.name,
        "loans": [{"title": l.copy.book.title, "due_date": l.due_date, "days_left": (l.due_date - today).days}
                  for l in loans],
        "reservations": ReservationSerializer(m.reservations.filter(status__in=Reservation.ACTIVE)
                                              .select_related("book", "held_copy", "member"), many=True).data,
        "points": points, "unpaid": unpaid,
    })


@miniapp_view(["GET"])
def books(request):
    m = current_member(request)
    qs = services.search_books(m.org, request.query_params.get("q", "")).order_by("title")[:50]
    r = ratings_for(m.org)
    return Response([book_brief(b, r) for b in qs])


@miniapp_view(["GET"])
def book_detail(request, pk):
    m = current_member(request)
    b = services.search_books(m.org).filter(pk=pk).first()
    if not b:
        raise RuleError("Kitob topilmadi", status_code=404)
    data = book_brief(b, ratings_for(m.org, [b.id]))
    data.update({"description": b.description, "publisher": b.publisher, "year": b.year, "criteria": REVIEW_CRITERIA,
                 "reviews": [{"author": rv.member.short_name(), "average": rv.average, "text": rv.text,
                              "created_at": rv.created_at}
                             for rv in Review.objects.filter(book=b, status=ReviewStatus.APPROVED)
                             .select_related("member")[:30]],
                 "reserved": Reservation.objects.filter(book=b, member=m, status__in=Reservation.ACTIVE).exists()})
    return Response(data)


@miniapp_view(["POST"])
def reserve(request, pk):
    m = current_member(request)
    b = Book.objects.filter(org=m.org, pk=pk).first()
    if not b:
        raise RuleError("Kitob topilmadi", status_code=404)
    r = services.reserve(m, b)
    return Response(ReservationSerializer(r).data, status=201)


@miniapp_view(["POST"])
def cancel_reservation(request, pk):
    m = current_member(request)
    r = Reservation.objects.filter(member=m, pk=pk).select_related("book").first()
    if not r:
        raise RuleError("Topilmadi", status_code=404)
    return Response(ReservationSerializer(services.cancel_reservation(r)).data)
