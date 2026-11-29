# API va talablar xaritasi

Barcha so'rovlar `/api/` ostida, JSON. Kirish: `POST /api/auth/login` → `token`; keyingi so'rovlarda `Authorization: Token <token>`. Token 12 soatda eskiradi. Xatolar: `{"detail": "...", "code": "..."}`.

## Rollar

| Rol | Endpointlar |
|---|---|
| Super-admin | `platform/*`, `tickets` (javob) |
| Admin | `staff`, `settings` (yozish), `reports/*`, `audit`, `penalties/{id}/forgive`, `writeoffs/{id}/approve|reject`, `tickets` |
| Kutubxonachi | `loans/lend|return`, `books` (yozish), `members` (yozish), `reservations`, `reviews`, `penalties/{id}/pay`, `writeoffs` (so'rov) |
| Har ikkala xodim | o'qish: `books`, `members`, `loans`, `penalties`, `writeoffs`, `settings`, `dashboard` |

Bitta akkauntga admin va kutubxonachi rollari birga berilishi mumkin. Super-admin muassasa ichidagi endpointlarga kira olmaydi (NFR-03).

## Talablar

| Talab | Qayerda |
|---|---|
| FR-01 Katalog, nusxa, ISBN | `POST books` (`copies` yoki `barcodes`), `POST books/{id}/copies`, `POST books/import` (Excel). ISBN tekshiruv raqami tekshiriladi; veb-ilova ISBN bo'yicha Google Books / Open Library'dan to'ldiradi. Nusxa yorlig'i QR: `GET copies/{id}/label` |
| FR-02 O'quvchi va karta | `POST members` (karta raqami avtomatik 1001, 1002…), karta QR: `GET members/{id}/card` |
| FR-03 Berish/qaytarish | `POST loans/lend {card, barcode}`, `POST loans/return {barcode}`; muddat sozlamadan |
| FR-04 Qarzdorga bermaslik | `library/services.py: check_can_borrow` — muddati o'tgan kitob yoki limit; `GET loans/check?card=` |
| FR-05 Qidiruv | `GET books?q=` — nom, muallif, janr, ISBN; `genre=` filtri |
| FR-06 Band qilish, navbat | `reservations`; qaytarilgan nusxa navbatdagiga ajratiladi (3 kun), muddati o'tsa keyingisiga o'tadi |
| FR-07 Jarima/ball | qaytarishda `Penalty`; tur: yo'q / ball / pul / ikkalasi |
| FR-08 Eslatma | `run_scheduler` → `library/jobs.py: send_reminders` |
| FR-09 Botga ulash | `members/{id}/link-code`; botda `/start KOD`, kod bir martalik |
| FR-10 Sharh | botda baholash → `Review(pending)`; `reviews/{id}/moderate`; Mini App faqat tasdiqlanganini ko'rsatadi |
| FR-11 Xodimlar, sozlama | `staff`, `staff/{id}/reset-password`, `settings` |
| FR-12 Hisobotlar | `reports/{debtors|popular|rating|monthly|penalties}?format=json|xlsx|pdf`, `reports/data-export` |
| FR-13 Muassasa | `platform/orgs`, `.../set-status|extend|change-plan` |
| FR-14 Birinchi admin | `POST platform/orgs` (`admin_full_name`, `admin_username`) → vaqtinchalik parol javobda bir marta |
| FR-15 Jurnal | `audit/services.py: log`; `GET audit`, `GET platform/log` |
| FR-16 Murojaat | `tickets`, `tickets/{id}/reply|close` |
| NFR-02 | parol xeshlanadi (Django PBKDF2), 5 xato → 15 daqiqa blok, HTTPS (Caddy) |
| NFR-03 | har jadvalda `org_id`, barcha so'rovlar `request.user.org` bo'yicha filtrlanadi |
| NFR-04 | `run_scheduler` → `pg_dump` har kuni, 30 kun |

## Mini App

`/miniapp/` sahifasi `X-Telegram-Init-Data` sarlavhasini yuboradi, server uni bot tokeni bilan HMAC orqali tekshiradi: `miniapp/me`, `miniapp/books`, `miniapp/books/{id}`, `miniapp/books/{id}/reserve`, `miniapp/reservations/{id}/cancel`.
