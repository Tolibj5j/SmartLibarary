# SmartLibrary

Maktab, litsey, kollej va OTM kutubxonalari uchun kitob hisobi, berish-qaytarish, qidiruv, sharh va hisobotlarni avtomatlashtiradigan tizim. Veb-sayt (xodimlar uchun) va Telegram bot / Mini App (o'quvchilar uchun).

## Holat

Ishlaydigan tizim: Django REST API + PostgreSQL, xodimlar veb-ilovasi, Telegram bot va Mini App, hisobotlar (Excel/PDF), kunlik eslatma va zaxira nusxa, Docker. SRS'dagi FR-01…FR-16 talablari bajarilgan, qaysi talab qayerda ekanligi `docs/API.md` da.

## Papkalar

| Papka | Nima bor |
|---|---|
| `backend/` | Django loyihasi: `accounts` (xodimlar, kirish), `orgs` (muassasa, tarif, sozlama, murojaat), `library` (katalog, o'quvchi, berish, jarima, band qilish, sharh, hisobdan chiqarish, **ISBN skaner navbati**), `reports`, `bot` (Telegram bot va Mini App API), `audit` (jurnal), `tests/`. |
| `web/` | Xodimlar veb-ilovasi (`app.html`, `app.js`) va Telegram Mini App (`miniapp.html`). Prototip dizayni asosida, ma'lumotlar API'dan. |
| `mobile/` | **React Native mobil ilova** (Expo): ISBN barcode skaner, navbatga yuborish. Batafsil: `MOBILE_SCANNER.md` |
| `prototype/` | Dastlabki bosiladigan prototip (ma'lumotlar uydirma, API'ga ulanmagan). |
| `demo/` | Telefon kamerasi bilan shtrix-kod skaneri demosi. |
| `docs/` | Rollar, qarorlar, API, UML va amaliy ishlar. |
| `deploy/` | Caddy (HTTPS) sozlamasi. |

## Docker bilan ishga tushirish

```bash
cp .env.example .env          # DOMAIN, DJANGO_SECRET_KEY, POSTGRES_PASSWORD, TELEGRAM_BOT_TOKEN ni to'ldiring
docker compose up -d --build
docker compose exec web python manage.py create_superadmin --username owner
# chiqqan vaqtinchalik parol bilan https://DOMAIN ga kiring va parolni almashtiring
docker compose --profile bot up -d   # Telegram bot (token kiritilgan bo'lsa)
```

Xizmatlar: `db` (PostgreSQL 16), `web` (gunicorn), `scheduler` (har kuni eslatmalar va zaxira), `bot` (Telegram long polling), `caddy` (80/443, Let's Encrypt sertifikati avtomatik).

Zaxira nusxalar `backups` volume'ida (`/backups/smartlibrary-YYYYMMDD.dump`), oxirgi 30 kuni saqlanadi. Tiklash:

```bash
docker compose exec -T db pg_restore -U smartlib -d smartlib --clean < smartlibrary-20261129.dump
```

## Render.com'ga bepul joylash

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Tolibj5j/SmartLibarary)

Qadamma-qadam: `docs/RENDER.md`. Bepul tarifda baza 30 kunda o'chadi, shuning uchun bu sinash va ko'rsatish uchun.

## Lokal ishlab chiqish

```bash
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1                         # DATABASE_URL berilmasa SQLite ishlatiladi
python manage.py migrate
python manage.py seed_demo --password "Demo-parol-2026"   # uydirma demo ma'lumotlar
python manage.py runserver                    # http://localhost:8000
python manage.py test tests                   # testlar
```

Demo loginlar: `demo.owner` (super-admin), `demo.admin`, `demo.kutubxonachi`, parol `--password` da berilgani.

Boshqa buyruqlar: `run_bot`, `run_scheduler`, `send_reminders` (bir marta), `backup_db`.

## Telegram bot

1. @BotFather'da bot yarating, tokenni `TELEGRAM_BOT_TOKEN` ga, nomini `TELEGRAM_BOT_USERNAME` ga yozing.
2. Mini App uchun `PUBLIC_BASE_URL` HTTPS bo'lishi kerak; botning menyu tugmasi `https://DOMAIN/miniapp/` ga ochiladi.
3. Kutubxonachi o'quvchini ro'yxatga olganda bir martalik kod chiqadi. O'quvchi botga `/start KOD` yoki shunchaki kodni yuboradi.

Bot: kitob qidirish va band qilish, «Qarzlarim», «Bandlarim», berilganda xabar, muddat eslatmasi (muddatdan 2 kun oldin, muddat kuni, 1 kun o'tganda, keyin har 7 kunda), band kitob tayyor bo'lganda xabar, qaytarilgach 5 mezon bo'yicha baholash.

## 📱 Mobil ISBN Scanner (Yangi!)

Kutubxonachi mobil ilovada ISBN skanerlaydi, desktop kompyuterda boshqa kutubxonachi navbatdan ko'rib kitob malumotlarini to'ldiradi va saqlaydi.

**Workflow:**
1. Mobil ilovada login (masalan: `chl145.kutubxonachi1`)
2. ISBN ni kamera orqali skaner qilish (barcode)
3. Server Google Books / Open Library dan avtomatik malumot oladi
4. Desktop web ilovasida navbat paydo bo'ladi
5. Desktop kutubxonachi: janr, nusxa soni, javon kodi ni qo'lda to'ldiradi
6. Saqlash → Book + Copy'lar yaratiladi

Batafsil: **[MOBILE_SCANNER.md](MOBILE_SCANNER.md)**

```bash
# Mobil ilovani ishga tushirish
cd mobile
npm install
npx expo start
# QR kodni Expo Go ilovasida skaner qiling
```

## Standart qoidalar

Muassasa admini «Sozlamalar» bo'limida o'zgartiradi: berish muddati 14 kun, limit 3 kitob, jarima turi «ball» (1–3 kun → 1, 4–7 → 2, 8+ → 3 ball), band kitob 3 kun kutadi. Batafsil: `docs/QARORLAR.md`.

## Eslatma

Prototip va demo ma'lumotlari (muassasalar, ismlar, telefonlar, narxlar) **uydirma**. Haqiqiy shaxsiy ma'lumotni bu repozitoriyga qo'shmang.
