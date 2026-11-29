# Render.com'ga joylash (bepul)

Natija: `https://smartlibrary-XXXX.onrender.com` ko'rinishidagi doimiy havola, haqiqiy server va PostgreSQL baza.

## Bepul tarif cheklovlari (Render, 2026)

- 15 daqiqa hech kim kirmasa, server «uxlaydi». Keyingi ochilishda taxminan 1 daqiqa kutiladi.
- Bepul PostgreSQL **30 kundan keyin o'chadi** (yana 14 kun ichida pullik tarifga o'tkazsa bo'ladi). Bepul bazaning zaxirasi yo'q. Ko'rsatish va sinash uchun yetarli, haqiqiy kutubxona uchun pullik tarif kerak.
- Bepul tarifda fon jarayoni yo'q. Shuning uchun bot «webhook» rejimida veb-server ichida ishlaydi, kunlik eslatmalarni esa tashqi cron chaqiradi (6-qadam).

## 1. Render akkaunti

1. https://dashboard.render.com/register ga kiring.
2. **GitHub** tugmasi bilan ro'yxatdan o'ting. Shunda Render repozitoriyni ko'ra oladi.

## 2. Blueprint'ni ishga tushirish

Repozitoriyda `render.yaml` bor, u nima yaratilishini Render'ga aytadi.

1. Ushbu havolani oching: https://render.com/deploy?repo=https://github.com/Tolibj5j/SmartLibarary
   (yoki Dashboard → **New** → **Blueprint** → `Tolibj5j/SmartLibarary` repozitoriyini tanlang, branch: `main`).
2. **Blueprint Name**: `smartlibrary`.
3. Render quyidagi qiymatlarni so'raydi:

| Maydon | Nima yozish kerak |
|---|---|
| `INITIAL_ADMIN_USERNAME` | Super-admin logini, masalan `owner` |
| `INITIAL_ADMIN_PASSWORD` | Vaqtinchalik parol (kamida 8 belgi). Birinchi kirishda almashtirishni so'raydi |
| `DEMO_PASSWORD` | Demo ma'lumot kerak bo'lsa, demo loginlar paroli. Kerak bo'lmasa bo'sh qoldiring |
| `TELEGRAM_BOT_TOKEN` | Hozircha bo'sh qoldirsa bo'ladi (5-qadam) |
| `TELEGRAM_BOT_USERNAME` | Bot nomi `@` siz, hozircha bo'sh qoldirsa bo'ladi |

4. **Apply** (yoki **Deploy Blueprint**) ni bosing.

Render bazani yaratadi, Docker image'ni yig'adi va ishga tushiradi. Birinchi marta 5–10 daqiqa oladi. Jarayonni **smartlibrary** xizmatining **Logs** yorlig'ida ko'rasiz. Oxirida `Super-admin yaratildi` va `Listening at: http://0.0.0.0:10000` yozuvlari chiqadi.

## 3. Saytni ochish

1. Dashboard → **smartlibrary** xizmati → yuqoridagi havola (`https://smartlibrary-....onrender.com`).
2. `INITIAL_ADMIN_USERNAME` va `INITIAL_ADMIN_PASSWORD` bilan kiring, yangi parol o'rnating.
3. Demo yoqilgan bo'lsa: `demo.kutubxonachi`, `demo.admin`, `demo.owner` loginlari va `DEMO_PASSWORD`.

Diqqat: `demo.owner` ham super-admin. Demo parolni faqat ishonchli odamlarga bering.

## 4. Birinchi muassasa

Super-admin sifatida: **Muassasalar** → **Yangi muassasa** → birinchi admin ma'lumotlarini kiriting. Chiqqan vaqtinchalik parolni adminga bering. Admin kirib xodimlarni (kutubxonachilarni) qo'shadi.

## 5. Telegram bot (ixtiyoriy)

1. Telegram'da @BotFather → `/newbot` → nom bering → **token** oling.
2. Render → **smartlibrary** → **Environment** → `TELEGRAM_BOT_TOKEN` ga tokenni, `TELEGRAM_BOT_USERNAME` ga bot nomini yozing → **Save Changes**.
3. Render xizmatni qayta ishga tushiradi va botni saytga o'zi ulaydi. Logda `Telegram webhook ulandi` chiqishi kerak.
4. Tekshirish: kutubxonachi o'quvchini ro'yxatga oladi → chiqqan kodni botga yuboring → «Bot kartangizga ulandi».

Mini App botning menyu tugmasida («Katalog») ochiladi. U Standart va Premium tariflarda ishlaydi.

## 6. Kunlik eslatmalar (ixtiyoriy)

Bepul tarifda server uxlab qolgani uchun eslatmalarni tashqi xizmat chaqiradi:

1. Render → **smartlibrary** → **Environment** → `CRON_SECRET` qiymatini nusxalang.
2. https://cron-job.org da bepul ro'yxatdan o'ting → **Create cronjob**.
3. URL: `https://SIZNING-MANZIL.onrender.com/api/cron/daily?key=CRON_SECRET_QIYMATI`
4. Jadval: har kuni soat 09:00 (Asia/Tashkent). Saqlang.

Bir kunda bir necha marta chaqirilsa ham, o'quvchiga bir kunda bitta eslatma boradi.

## 7. Katta demo ma'lumotlar (ixtiyoriy)

29 ta muassasa (maktab, litsey, kollej, OTM, xususiy maktab, kutubxona markazi), har birida 100–500 o'quvchi va 1 yillik tarix:

1. **Environment** → **Add Environment Variable** → `SEED_LARGE` = `1`. `DEMO_PASSWORD` ham to'ldirilgan bo'lishi kerak.
2. **Save Changes**. Xizmat qayta ishga tushadi, ma'lumotlar fonda yoziladi (logda `Katta demo ma'lumotlar yaratilmoqda…` va har muassasa uchun qator chiqadi, oxirida `Tayyor`).
3. Loginlar ro'yxati: `docs/DEMO_DATA.md`.

## 8. Yangilanishlar

`main` branchiga yangi kod qo'shilsa, Render uni o'zi qayta yig'ib joylaydi.

## Muammo bo'lsa

- **Sahifa uzoq ochilyapti**: server uxlagan, 1 daqiqa kuting.
- **Logda `DJANGO_SECRET_KEY`** xatosi: Environment'da bu qiymat borligini tekshiring (Blueprint o'zi yaratadi).
- **Kirib bo'lmayapti**: 5 marta noto'g'ri parol kiritilsa, akkaunt 15 daqiqaga bloklanadi.
- **30 kun o'tgach baza o'chdi**: Render → baza → **Upgrade** (pullik), yoki yangi bepul baza yarating (ma'lumot yo'qoladi). Oldindan admin «Hisobotlar» → «Excel'ga yuklash» orqali ma'lumotni saqlab olsin.
