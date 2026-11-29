# Qabul qilingan qarorlar va ochiq savollar

## Qabul qilingan
- Platforma: veb-sayt (xodimlar) + Telegram bot va Mini App (o'quvchilar). Mobil ilova keyinroq.
- Texnologiya: Django 5.2 + Django REST Framework, PostgreSQL 16, Docker Compose, Caddy (HTTPS).
- Ko'p muassasa: har bir jadvalda `org_id`, muassasalar ma'lumoti ajratilgan.
- Muassasa maydonlari: nomi, qisqa kod, turi, viloyat, tuman, telefon, tarif, amal qilish muddati, holat (sinov / faol / to'xtatilgan).
- Parollar: vaqtinchalik parol bir marta ko'rsatiladi, birinchi kirishda almashtiriladi.
- Muhim amallar tasdiqlash oynasi bilan; muassasani to'xtatish ikki bosqichli (katakcha bilan).
- Tariflar: Boshlang'ich (limitli), Standart (davlat maktablari, limitsiz), Premium (OTM, filiallar). Kutubxonachilar soni cheklanmagan. Davlat maktabi uchun tarif faqat Standart.
- Sharhlar kutubxonachi ruxsatidan keyin ko'rinadi. Baholash: 5 mezon, 1-5 yulduz.
- Telegram botga bog'lash: karta kodi (bir martalik) bilan.
- Skanerlash: telefon kamerasi (veb) va USB skaner (ixtiyoriy).

## Standart qiymatlar (2026-11, ochiq savollar bo'yicha)
- Jarima turi muassasa sozlamasida (yo'q / ball / pul / ikkalasi), standart «ball». Ball qoidasi: 1–3 kun → 1, 4–7 kun → 2, 8+ kun → 3. Chegaralar va ball sozlamada o'zgaradi. Pul: 500 so'm/kun (sozlamada).
- Berish muddati 14 kun, bir o'quvchiga limit 3 kitob.
- Kitobni hisobdan chiqarish: kutubxonachi so'rov yuboradi, admin tasdiqlaydi. O'quvchida turgan nusxa tasdiqlansa, berish «yo'qolgan» deb yopiladi va o'quvchi bloklanmaydi.
- Zaxira nusxa: butun baza har kuni (`pg_dump`), oxirgi 30 kun saqlanadi. Boshlang'ich tarifdagi muassasa ham o'z ma'lumotini Excel'ga yuklay oladi.
- Til: o'zbekcha (lotin).
- Band qilingan kitob 3 kun kutadi, keyin navbat keyingisiga o'tadi.
- Obuna muddati tugagan yoki to'xtatilgan muassasa xodimlari tizimga kira olmaydi, bot ham ishlamaydi; ma'lumot o'chmaydi.
- Tarif imkoniyatlari: Boshlang'ichda sharh/Mini App va hisobotni PDF/Excel'ga yuklash yo'q; limitlar 500 o'quvchi va 5000 nusxa (super-admin o'zgartiradi).
- Bitta Telegram akkaunt bitta o'quvchi kartasiga ulanadi.

## Ochiq savollar
- Jarima ballari eskiradimi (masalan, o'quv yili oxirida)? Hozir eskirmaydi, admin kechira oladi.
- Davlat maktablarida pul jarimasi qonuniymi — tasdiqlanmagan, shuning uchun standart «ball».
- Maktab kutubxonalarida mavjud davlat tizimi (raqamli kutubxona) nima qilishi, berish-qaytarishni qamrab oladimi.
- Narxlar belgilanmagan (tarif narxi maydoni ixtiyoriy, namunaviy).
- Shaxsiy ma'lumotlar (o'quvchilar voyaga yetmagan): saqlash joyi (server O'zbekistonda bo'lishi kerakmi) va qonuniy talablar yurist bilan tekshirilishi kerak.
- Kamera skanerining haqiqiy kitoblarda aniqligi sinalmagan.
- Muddatni uzaytirish (renew), ko'p filial va oflayn rejim hali yo'q.
