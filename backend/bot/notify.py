"""O'quvchiga yuboriladigan xabarlar (FR-08 va boshqalar)."""
from html import escape

from . import telegram

CRITERIA = ["Qiziqarlilik", "Tushunarlilik", "Foydalilik", "Til va uslub", "Tavsiya"]


def fmt_date(d):
    return d.strftime("%d.%m.%Y")


def loan_issued(loan):
    m = loan.member
    telegram.send_message(
        m.telegram_chat_id,
        f"📗 «{escape(loan.copy.book.title)}» kitobi sizga berildi.\nQaytarish muddati: <b>{fmt_date(loan.due_date)}</b>",
    )


def hold_ready(res):
    telegram.send_message(
        res.member.telegram_chat_id,
        f"🔔 Siz band qilgan «{escape(res.book.title)}» kitobi tayyor.\n"
        f"<b>{fmt_date(res.hold_until)}</b> gacha kutubxonadan olib keting, keyin navbat keyingi o'quvchiga o'tadi.",
    )


def reminder(loan, days_left):
    t = escape(loan.copy.book.title)
    if days_left > 0:
        text = f"⏰ «{t}» kitobini qaytarishga {days_left} kun qoldi (muddat: {fmt_date(loan.due_date)})."
    elif days_left == 0:
        text = f"⏰ Bugun «{t}» kitobini qaytarish kuni."
    else:
        text = (f"⚠️ «{t}» kitobining qaytarish muddati {-days_left} kun oldin tugagan. "
                f"Iltimos, tezroq qaytaring. Qarzingiz bor paytda yangi kitob berilmaydi.")
    return telegram.send_message(loan.member.telegram_chat_id, text)


def rating_keyboard(session_id):
    return telegram.inline([
        [(f"{n} ★", f"rate:{session_id}:{n}") for n in range(1, 6)],
        [("O'tkazib yuborish", f"rate:{session_id}:skip")],
    ])


def rating_question(session):
    i = len(session.scores)
    return f"<b>{i + 1}/5 · {CRITERIA[i]}</b>\nKitobni shu mezon bo'yicha baholang:"


def ask_rating(session):
    loan = session.loan
    telegram.send_message(
        loan.member.telegram_chat_id,
        f"Rahmat! «{escape(loan.copy.book.title)}» kitobini qaytardingiz. Uni baholaysizmi?\n\n"
        + rating_question(session),
        reply_markup=rating_keyboard(session.id),
    )
