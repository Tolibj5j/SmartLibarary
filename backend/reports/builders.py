"""FR-12: hisobotlar. Har bir hisobot (sarlavha, ustunlar, qatorlar) qaytaradi."""
from datetime import date, timedelta

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from library.models import Loan, Member, Penalty

MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr",
          "dekabr"]


def period(params, default_days=90):
    today = timezone.localdate()
    try:
        start = date.fromisoformat(params.get("from")) if params.get("from") else today - timedelta(days=default_days)
        end = date.fromisoformat(params.get("to")) if params.get("to") else today
    except ValueError:
        start, end = today - timedelta(days=default_days), today
    return start, end


def debtors(org, params):
    today = timezone.localdate()
    qs = Loan.objects.filter(org=org, returned_at__isnull=True, due_date__lt=today).select_related(
        "member", "copy__book").order_by("due_date")
    rows = [[l.member.full_name, l.member.card_number, l.member.group, l.member.phone, l.copy.book.title,
             l.copy.barcode, l.due_date.strftime("%d.%m.%Y"), (today - l.due_date).days] for l in qs]
    return {"title": f"Qarzdorlar ({today:%d.%m.%Y})",
            "columns": ["O'quvchi", "Karta", "Sinf/guruh", "Telefon", "Kitob", "Shtrix-kod", "Muddat", "Kechikish (kun)"],
            "rows": rows}


def popular(org, params):
    start, end = period(params)
    from library.ratings import ratings_for

    r = ratings_for(org)
    qs = (Loan.objects.filter(org=org, issued_at__date__gte=start, issued_at__date__lte=end)
          .values("copy__book_id", "copy__book__title", "copy__book__authors")
          .annotate(n=Count("id"), readers=Count("member", distinct=True)).order_by("-n")[:50])
    rows = []
    for i, x in enumerate(qs, 1):
        rt = r.get(x["copy__book_id"])
        rows.append([i, x["copy__book__title"], x["copy__book__authors"], x["n"], x["readers"],
                     f"{rt['avg']:.1f} ({rt['n']})" if rt else "—"])
    return {"title": f"Ommabop kitoblar ({start:%d.%m.%Y} – {end:%d.%m.%Y})",
            "columns": ["#", "Kitob", "Muallif", "Berilgan", "O'quvchilar", "Reyting"], "rows": rows}


def member_rating(org, params):
    start, end = period(params, 365)
    # Har bir son alohida so'rovda: bir nechta JOIN'da Count/Sum ko'payib ketmasligi uchun
    read = dict(Loan.objects.filter(org=org, lost=False, returned_at__date__gte=start, returned_at__date__lte=end)
                .values_list("member").annotate(c=Count("id")))
    late = dict(Penalty.objects.filter(org=org, loan__returned_at__date__gte=start, loan__returned_at__date__lte=end)
                .values_list("member").annotate(c=Count("id")))
    pts = dict(Penalty.objects.filter(org=org, forgiven_at__isnull=True).values_list("member")
               .annotate(s=Sum("points")))
    members = {m.id: m for m in Member.objects.filter(org=org, is_active=True, id__in=list(read))}
    order = sorted(members, key=lambda i: (-read[i], pts.get(i) or 0, members[i].full_name))[:100]
    rows = [[n, members[i].full_name, members[i].group, read[i], max(read[i] - late.get(i, 0), 0), pts.get(i) or 0]
            for n, i in enumerate(order, 1)]
    return {"title": f"O'quvchilar reytingi ({start:%d.%m.%Y} – {end:%d.%m.%Y})",
            "columns": ["#", "O'quvchi", "Sinf/guruh", "O'qilgan kitob", "O'z vaqtida", "Jarima ballari"],
            "rows": rows}


def monthly(org, params):
    today = timezone.localdate()
    first = (today.replace(day=1) - timedelta(days=330)).replace(day=1)
    issued = dict(Loan.objects.filter(org=org, issued_at__date__gte=first).annotate(m=TruncMonth("issued_at"))
                  .values_list("m").annotate(c=Count("id")))
    returned = dict(Loan.objects.filter(org=org, returned_at__date__gte=first).annotate(m=TruncMonth("returned_at"))
                    .values_list("m").annotate(c=Count("id")))
    late = dict(Penalty.objects.filter(org=org, created_at__date__gte=first).annotate(m=TruncMonth("created_at"))
                .values_list("m").annotate(c=Count("id")))
    new = dict(Member.objects.filter(org=org, created_at__date__gte=first).annotate(m=TruncMonth("created_at"))
               .values_list("m").annotate(c=Count("id")))

    def key(d):
        return (d.year, d.month)

    issued, returned, late, new = ({key(k): v for k, v in x.items()} for x in (issued, returned, late, new))
    rows = []
    y, m = first.year, first.month
    for _ in range(12):
        k = (y, m)
        rows.append([f"{MONTHS[m - 1]} {y}", issued.get(k, 0), returned.get(k, 0), late.get(k, 0), new.get(k, 0)])
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return {"title": "Oylik statistika (oxirgi 12 oy)",
            "columns": ["Oy", "Berilgan", "Qaytarilgan", "Kech qaytarilgan", "Yangi o'quvchilar"], "rows": rows}


def penalties(org, params):
    start, end = period(params, 365)
    qs = Penalty.objects.filter(org=org, created_at__date__gte=start, created_at__date__lte=end).select_related(
        "member", "loan__copy__book")
    state = lambda p: ("Kechirilgan" if p.forgiven_at else "To'langan" if p.amount and p.paid_at else  # noqa: E731
                       "To'lanmagan" if p.amount else "Ball")
    rows = [[p.created_at.astimezone(timezone.get_current_timezone()).strftime("%d.%m.%Y"), p.member.full_name,
             p.member.card_number, p.loan.copy.book.title, p.days_late, p.points, p.amount, state(p)] for p in qs]
    return {"title": f"Jarimalar ({start:%d.%m.%Y} – {end:%d.%m.%Y})",
            "columns": ["Sana", "O'quvchi", "Karta", "Kitob", "Kun", "Ball", "Summa (so'm)", "Holat"], "rows": rows}


REPORTS = {
    "debtors": debtors,
    "popular": popular,
    "rating": member_rating,
    "monthly": monthly,
    "penalties": penalties,
}
