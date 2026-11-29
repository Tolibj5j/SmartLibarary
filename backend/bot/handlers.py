"""Telegram bot: o'quvchi tomoni (FR-06, FR-08, FR-09, FR-10).

handle_update() Telegram'dan kelgan bitta update'ni qayta ishlaydi. U run_bot
(long polling) va testlar tomonidan chaqiriladi.
"""
import logging
import re
from html import escape

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from config.exceptions import RuleError
from library import services
from library.models import Book, Loan, Member, RatingSession, Reservation, ReservationStatus

from . import notify, telegram

logger = logging.getLogger("smartlibrary.bot")

BTN_LOANS = "📚 Qarzlarim"
BTN_RES = "📌 Bandlarim"
BTN_HELP = "❓ Yordam"
CODE_RE = re.compile(r"^[A-Z0-9]{6,12}$")

HELP = (
    "Men SmartLibrary botiman.\n\n"
    "• Kitob qidirish uchun nomi yoki muallifini yozing.\n"
    f"• {BTN_LOANS}: qo'lingizdagi kitoblar, muddat va jarimalar.\n"
    f"• {BTN_RES}: band qilgan kitoblaringiz.\n"
    "• /chiqish: botni kartadan uzish."
)


def main_keyboard(member):
    rows = [[{"text": BTN_LOANS}, {"text": BTN_RES}], [{"text": BTN_HELP}]]
    base = settings.PUBLIC_BASE_URL
    if member and member.org.feature("miniapp") and base.startswith("https://"):
        rows.insert(0, [{"text": "📖 Katalog (Mini App)", "web_app": {"url": f"{base}/miniapp/"}}])
    return {"keyboard": rows, "resize_keyboard": True}


def member_for_chat(chat_id):
    return Member.objects.select_related("org").filter(telegram_chat_id=chat_id, is_active=True).first()


def org_ok(member):
    return member and member.org.can_work


@transaction.atomic
def link(chat_id, code):
    """FR-09: bir martalik karta kodi bilan bog'lash."""
    m = Member.objects.select_for_update().select_related("org").filter(link_code=code, is_active=True).first()
    if not m or not m.org.can_work:
        return None
    Member.objects.filter(telegram_chat_id=chat_id).exclude(pk=m.pk).update(telegram_chat_id=None)
    m.telegram_chat_id = chat_id
    m.link_code = ""  # kod bir martalik
    m.save(update_fields=["telegram_chat_id", "link_code"])
    return m


def loans_text(member):
    today = timezone.localdate()
    lines = []
    for loan in Loan.objects.filter(member=member, returned_at__isnull=True).select_related("copy__book"):
        d = (loan.due_date - today).days
        state = f"{d} kun qoldi" if d >= 0 else f"⚠️ {-d} kun kechikkan"
        lines.append(f"• «{escape(loan.copy.book.title)}» — {notify.fmt_date(loan.due_date)} ({state})")
    if not lines:
        lines.append("Qo'lingizda kitob yo'q.")
    points = 0
    money = 0
    for p in member.penalties.filter(forgiven_at__isnull=True):
        points += p.points
        if not p.paid_at:
            money += p.amount
    if points:
        lines.append(f"\nJarima ballari: <b>{points}</b>")
    if money:
        lines.append(f"To'lanmagan jarima: <b>{money:,} so'm</b>".replace(",", " "))
    return f"<b>{escape(member.full_name)}</b> · karta #{member.card_number}\n\n" + "\n".join(lines)


def send_reservations(chat_id, member):
    rs = Reservation.objects.filter(member=member, status__in=Reservation.ACTIVE).select_related("book")
    if not rs:
        return telegram.send_message(chat_id, "Band qilingan kitob yo'q.")
    for r in rs:
        if r.status == ReservationStatus.READY:
            st = f"✅ tayyor, {notify.fmt_date(r.hold_until)} gacha olib keting"
        else:
            pos = Reservation.objects.filter(book=r.book, status=ReservationStatus.WAITING,
                                             created_at__lte=r.created_at).count()
            st = f"navbatda: {pos}-o'rin"
        telegram.send_message(chat_id, f"📌 «{escape(r.book.title)}» — {st}",
                              reply_markup=telegram.inline([[("Bekor qilish", f"unres:{r.id}")]]))


def search(chat_id, member, q):
    books = list(services.search_books(member.org, q)[:10])
    if not books:
        return telegram.send_message(chat_id, f"«{escape(q)}» bo'yicha kitob topilmadi.")
    for b in books:
        avail = f"{b.available} ta mavjud" if b.available else "hozir band"
        telegram.send_message(
            chat_id,
            f"<b>{escape(b.title)}</b>\n{escape(b.authors or '—')}" + (f" · {escape(b.genre)}" if b.genre else "")
            + f"\n{avail} (jami {b.total})",
            reply_markup=telegram.inline([[("Band qilish", f"res:{b.id}")]]) if b.total else None,
        )


def finish_rating(session, text=""):
    loan = session.loan
    try:
        services.create_review(loan.member, loan.copy.book, session.scores, text, loan=loan)
        msg = "Rahmat! Sharhingiz kutubxonachi tasdiqlagandan keyin ko'rinadi."
    except RuleError as e:
        msg = e.message
    session.done = True
    session.awaiting_text = False
    session.save(update_fields=["done", "awaiting_text"])
    telegram.send_message(loan.member.telegram_chat_id, msg)


def on_message(msg):
    chat = msg.get("chat", {})
    if chat.get("type") != "private":
        return
    chat_id = chat["id"]
    text = (msg.get("text") or "").strip()
    if not text:
        return
    member = member_for_chat(chat_id)

    if text.startswith("/start"):
        code = text[6:].strip().upper()
        if code:
            m = link(chat_id, code)
            if m:
                return telegram.send_message(
                    chat_id, f"Salom, {escape(m.full_name.split()[0])}! Bot «{escape(m.org.name)}» kutubxonasi "
                    f"kartangizga ulandi (#{m.card_number}).\n\n{HELP}", reply_markup=main_keyboard(m))
            return telegram.send_message(chat_id, "Kod noto'g'ri yoki allaqachon ishlatilgan. Kutubxonachidan yangi "
                                         "kod so'rang.")
        if member:
            return telegram.send_message(chat_id, HELP, reply_markup=main_keyboard(member))
        return telegram.send_message(chat_id, "Salom! Botni ulash uchun kutubxonachi bergan karta kodini yuboring "
                                     "(masalan: AB12CD34).")

    if not member:
        code = text.upper().replace(" ", "")
        if CODE_RE.match(code):
            m = link(chat_id, code)
            if m:
                return telegram.send_message(chat_id, f"Bot kartangizga ulandi (#{m.card_number}).\n\n{HELP}",
                                             reply_markup=main_keyboard(m))
        return telegram.send_message(chat_id, "Avval botni ulang: kutubxonachi bergan karta kodini yuboring.")

    if not org_ok(member):
        return telegram.send_message(chat_id, "Kutubxona tizimi hozircha ishlamayapti.")

    # Baholashdan keyingi izoh
    pending = RatingSession.objects.filter(loan__member=member, awaiting_text=True, done=False).select_related(
        "loan__copy__book", "loan__member__org").first()
    if pending and not text.startswith("/") and text not in (BTN_LOANS, BTN_RES, BTN_HELP):
        return finish_rating(pending, text)

    if text in ("/qarzlarim", BTN_LOANS):
        return telegram.send_message(chat_id, loans_text(member), reply_markup=main_keyboard(member))
    if text in ("/bandlarim", BTN_RES):
        return send_reservations(chat_id, member)
    if text in ("/yordam", "/help", BTN_HELP):
        return telegram.send_message(chat_id, HELP, reply_markup=main_keyboard(member))
    if text == "/chiqish":
        member.telegram_chat_id = None
        member.save(update_fields=["telegram_chat_id"])
        return telegram.send_message(chat_id, "Bot kartadan uzildi. Qayta ulash uchun kutubxonachidan yangi kod "
                                     "oling.", reply_markup={"remove_keyboard": True})
    q = text[6:].strip() if text.startswith("/qidir") else text
    if text.startswith("/") and not text.startswith("/qidir"):
        return telegram.send_message(chat_id, HELP)
    if len(q) < 2:
        return telegram.send_message(chat_id, "Qidirish uchun kamida 2 ta harf yozing.")
    return search(chat_id, member, q[:100])


def on_callback(cb):
    cb_id = cb["id"]
    chat_id = cb.get("message", {}).get("chat", {}).get("id") or cb.get("from", {}).get("id")
    data = cb.get("data", "")
    member = member_for_chat(chat_id)
    if not member or not org_ok(member):
        return telegram.answer_callback(cb_id, "Bot kartaga ulanmagan")

    if data.startswith("rate:"):
        _, sid, val = (data.split(":") + ["", ""])[:3]
        s = RatingSession.objects.select_related("loan__member__org", "loan__copy__book").filter(
            pk=sid, loan__member=member, done=False).first()
        if not s:
            return telegram.answer_callback(cb_id, "Bu baholash yakunlangan")
        if val == "skip":
            s.done = True
            s.save(update_fields=["done"])
            telegram.answer_callback(cb_id)
            return telegram.send_message(chat_id, "Mayli, keyingi safar.")
        if s.awaiting_text or not val.isdigit() or not 1 <= int(val) <= 5:
            return telegram.answer_callback(cb_id)
        s.scores = s.scores + [int(val)]
        if len(s.scores) < 5:
            s.save(update_fields=["scores"])
            telegram.answer_callback(cb_id, f"{val} ★")
            return telegram.send_message(chat_id, notify.rating_question(s),
                                         reply_markup=notify.rating_keyboard(s.id))
        s.awaiting_text = True
        s.save(update_fields=["scores", "awaiting_text"])
        telegram.answer_callback(cb_id, f"{val} ★")
        avg = sum(s.scores) / 5
        return telegram.send_message(
            chat_id, f"O'rtacha bahoyingiz: <b>{avg:.1f} ★</b>\nEndi qisqacha sharh yozing (ixtiyoriy):",
            reply_markup=telegram.inline([[("Izohsiz yuborish", f"notext:{s.id}")]]))

    if data.startswith("notext:"):
        s = RatingSession.objects.select_related("loan__member__org", "loan__copy__book").filter(
            pk=data[7:], loan__member=member, awaiting_text=True, done=False).first()
        telegram.answer_callback(cb_id)
        if s:
            finish_rating(s)
        return None

    if data.startswith("res:"):
        book = Book.objects.filter(pk=data[4:], org=member.org).first() if data[4:].isdigit() else None
        if not book:
            return telegram.answer_callback(cb_id, "Kitob topilmadi")
        try:
            r = services.reserve(member, book)
        except RuleError as e:
            return telegram.answer_callback(cb_id, e.message)
        telegram.answer_callback(cb_id, "Band qilindi")
        if r.status == ReservationStatus.READY:
            return None  # hold_ready xabari alohida yuboriladi
        return telegram.send_message(chat_id, f"📌 «{escape(book.title)}» band qilindi. Kitob qaytarilganda xabar "
                                     f"beraman.")

    if data.startswith("unres:"):
        r = Reservation.objects.filter(pk=data[6:], member=member).select_related("book").first() \
            if data[6:].isdigit() else None
        if not r:
            return telegram.answer_callback(cb_id, "Topilmadi")
        try:
            services.cancel_reservation(r)
        except RuleError as e:
            return telegram.answer_callback(cb_id, e.message)
        telegram.answer_callback(cb_id, "Bekor qilindi")
        return telegram.send_message(chat_id, f"«{escape(r.book.title)}» band qilish bekor qilindi.")

    return telegram.answer_callback(cb_id)


def handle_update(update):
    try:
        if "message" in update:
            on_message(update["message"])
        elif "callback_query" in update:
            on_callback(update["callback_query"])
    except Exception:  # bitta xato butun botni to'xtatmasin
        logger.exception("Update qayta ishlanmadi: %s", update.get("update_id"))
