"""Excel'dan katalogni import qilish.

Birinchi qator sarlavha. Ustunlar (nomi bo'yicha aniqlanadi, tartib ixtiyoriy):
nomi, muallif, isbn, janr, nashriyot, yili, nusxa.
"""
from django.db import transaction
from openpyxl import load_workbook

from audit.services import log
from config.exceptions import RuleError

from . import services
from .models import Book
from .serializers import isbn_ok

HEADERS = {
    "title": ("nomi", "kitob nomi", "nom", "title"),
    "authors": ("muallif", "mualliflar", "author", "authors"),
    "isbn": ("isbn",),
    "genre": ("janr", "genre"),
    "publisher": ("nashriyot", "publisher"),
    "year": ("yili", "yil", "year"),
    "copies": ("nusxa", "nusxalar", "soni", "copies"),
}
MAX_ROWS = 5000


def _norm(v):
    return str(v).strip() if v is not None else ""


@transaction.atomic
def import_books(user, fileobj):
    try:
        wb = load_workbook(fileobj, read_only=True, data_only=True)
    except Exception:
        raise RuleError("Faylni o'qib bo'lmadi. .xlsx formatidagi Excel fayl yuklang")
    ws = wb.active
    rows = ws.iter_rows(values_only=True)
    header = [(_norm(h)).lower() for h in next(rows, [])]
    col = {}
    for key, names in HEADERS.items():
        for i, h in enumerate(header):
            if h in names:
                col[key] = i
                break
    if "title" not in col:
        raise RuleError("Sarlavhada «nomi» ustuni topilmadi")
    org = user.org
    created, copies_added, errors = 0, 0, []
    total_copies = 0
    parsed = []
    for n, row in enumerate(rows, start=2):
        if n > MAX_ROWS + 1:
            errors.append(f"{MAX_ROWS} qatordan ko'pi o'qilmadi")
            break
        get = lambda k: _norm(row[col[k]]) if k in col and col[k] < len(row) else ""  # noqa: E731
        title = get("title")
        if not title:
            continue
        isbn = get("isbn").replace("-", "").replace(" ", "").upper()
        if isbn.endswith(".0"):
            isbn = isbn[:-2]
        if isbn and not isbn_ok(isbn):
            errors.append(f"{n}-qator: ISBN noto'g'ri ({isbn}), ISBN'siz qo'shildi")
            isbn = ""
        year = get("year")
        year = int(float(year)) if year.replace(".", "", 1).isdigit() else None
        try:
            cnt = int(float(get("copies") or 1))
        except ValueError:
            cnt = 1
        cnt = max(0, min(cnt, 500))
        total_copies += cnt
        parsed.append((title, get("authors"), isbn, get("genre"), get("publisher"), year, cnt))
    services.check_copy_limit(org, total_copies)
    for title, authors, isbn, genre, publisher, year, cnt in parsed:
        book = Book.objects.filter(org=org, isbn=isbn).first() if isbn else None
        if not book:
            book = Book.objects.create(org=org, title=title[:300], authors=authors[:300], isbn=isbn,
                                       genre=genre[:80], publisher=publisher[:200],
                                       year=year if year and 0 < year < 3000 else None)
            created += 1
        if cnt:
            services.add_copies(user, book, count=cnt)
            copies_added += cnt
    log(user, "catalog.import", f"Excel import: {created} ta kitob, {copies_added} ta nusxa")
    return {"books_created": created, "copies_added": copies_added, "errors": errors[:50]}
