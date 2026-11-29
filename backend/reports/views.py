from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from accounts.permissions import IsOrgAdmin
from audit.services import log
from config.exceptions import RuleError
from library.models import Copy, Loan, Member

from .builders import REPORTS
from .export import pdf_response, xlsx_response


@api_view(["GET"])
@permission_classes([IsOrgAdmin])
def report(request, name):
    """FR-12. ?format=json|xlsx|pdf. Excel/PDF faqat Standart va Premium tariflarda."""
    builder = REPORTS.get(name)
    if not builder:
        raise RuleError("Bunday hisobot yo'q", status_code=404)
    org = request.user.org
    data = builder(org, request.query_params)
    fmt = request.query_params.get("format", "json")
    if fmt == "json":
        return Response(data)
    if not org.feature("export"):
        raise RuleError("PDF va Excel'ga yuklash Standart va Premium tariflarda bor", code="plan_feature",
                        status_code=403)
    filename = f"{name}-{timezone.localdate():%Y%m%d}"
    log(request.user, "report.export", f"Hisobot yuklandi: {data['title']} ({fmt})")
    if fmt == "xlsx":
        return xlsx_response([(data["title"][:31], data["columns"], data["rows"])], filename)
    if fmt == "pdf":
        return pdf_response(data, org.name, filename)
    raise RuleError("format: json, xlsx yoki pdf")


@api_view(["GET"])
@permission_classes([IsOrgAdmin])
def data_export(request):
    """Muassasa ma'lumotlarini Excel'ga yuklash (barcha tariflarda, Boshlang'ich uchun zaxira o'rnida)."""
    org = request.user.org
    copies = Copy.objects.filter(org=org).select_related("book").order_by("book__title", "barcode")
    members = Member.objects.filter(org=org)
    loans = Loan.objects.filter(org=org, returned_at__isnull=True).select_related("member", "copy__book")
    sheets = [
        ("Katalog", ["Shtrix-kod", "Nomi", "Muallif", "ISBN", "Janr", "Nashriyot", "Yili", "Holat"],
         [[c.barcode, c.book.title, c.book.authors, c.book.isbn, c.book.genre, c.book.publisher, c.book.year or "",
           c.get_status_display()] for c in copies]),
        ("O'quvchilar", ["Karta", "Ism familiya", "Sinf/guruh", "Telefon", "Faol", "Bot ulangan"],
         [[m.card_number, m.full_name, m.group, m.phone, "ha" if m.is_active else "yo'q",
           "ha" if m.telegram_chat_id else "yo'q"] for m in members]),
        ("Qo'ldagi kitoblar", ["Karta", "O'quvchi", "Kitob", "Shtrix-kod", "Berilgan", "Muddat"],
         [[l.member.card_number, l.member.full_name, l.copy.book.title, l.copy.barcode,
           timezone.localtime(l.issued_at).strftime("%d.%m.%Y"), l.due_date.strftime("%d.%m.%Y")] for l in loans]),
    ]
    log(request.user, "data.export", "Muassasa ma'lumotlari Excel'ga yuklandi")
    return xlsx_response(sheets, f"smartlibrary-{org.code}-{timezone.localdate():%Y%m%d}")
