# Katta demo ma'lumotlar

Hammasi **uydirma**: muassasalar, ismlar, telefonlar, ISBN raqamlar. Kitob nomlari va mualliflar tanish adabiyotdan, lekin nusxalar va raqamlar soxta.

## Qanday yoqiladi

- Render: **Environment** → `SEED_LARGE` = `1` (va `DEMO_PASSWORD` bo'lishi kerak) → **Save Changes**. Ma'lumotlar server ishga tushgach fonda yoziladi (bepul serverda bir necha daqiqa). Takror ishga tushganda mavjud muassasalar qayta yozilmaydi.
- Lokal: `python manage.py seed_large --password "Demo-parol-2026"`
- Tekshirish: `python manage.py check_data --password "Demo-parol-2026"` — qoidalar va har bir muassasada API.

## Hajmi

29 ta muassasa · ~9 100 o'quvchi · ~3 800 kitob nomi · ~25 000 nusxa · ~70 000 berish (oxirgi 1 yil) · ~4 000 hozir qo'lda, shundan ~400 muddati o'tgan · ~9 600 jarima · ~12 600 sharh · ~2 300 band qilish · ~500 hisobdan chiqarish so'rovi · to'lovlar, murojaatlar, jurnal. Baza hajmi ~45 MB.

## Ma'lumotlar qanday mos keladi

Tarix tizim qoidalari bilan simulyatsiya qilingan: o'quvchi qo'lida limitdan ko'p kitob bo'lmaydi; qarzdor hamma kitobini qaytarmaguncha yangisini olmaydi; bitta nusxa bir vaqtda bitta odamda; jarima muassasa sozlamasidagi qoida bilan hisoblangan; yozgi ta'tilda maktablarda berish yo'q; sharh faqat qaytarilgan kitobga; Boshlang'ich tarifda sharh yo'q. `check_data` bularning hammasini tekshiradi.

Turi bo'yicha sozlamalar: maktab va litsey — 14 kun, ball; kollej — 10 kun, ball; OTM — 21 kun, 5 kitob, ball + pul (500 so'm/kun); xususiy maktab — ball + pul (1000 so'm/kun); kutubxona markazi — 21 kun, pul.

Telegram: o'quvchilarning ~55% «bot ulangan» ko'rinadi, lekin ularning chat raqamlari soxta (manfiy), bot ularga xabar yubormaydi. Qolganlarida bir martalik ulash kodi bor — o'z Telegram'ingiz bilan sinash uchun shulardan birini ishlating.

## Loginlar

Parol hammasida bir xil: `DEMO_PASSWORD` qiymati. Super-admin: `demo.owner`.

O'quvchi kartalari har muassasada `1001` dan boshlanadi. Nusxa shtrix-kodlari: muassasa kodi + 5 raqam, masalan `CHL14500012`, `TTIU00428`.

| Muassasa | Turi | Hudud | Tarif | O'quvchi | Admin | Kutubxonachi | Izoh |
|---|---|---|---|---|---|---|---|
| 145-umumta'lim maktabi | Maktab | Toshkent sh., Chilonzor | Standart | ~480 | `chl145.admin` | `chl145.kutubxonachi1`, `chl145.kutubxonachi2`, `chl145.kutubxonachi3` |  |
| 23-umumta'lim maktabi | Maktab | Toshkent sh., Yunusobod | Standart | ~430 | `yun23.admin` | `yun23.kutubxonachi1`, `yun23.kutubxonachi2`, `yun23.kutubxonachi3` |  |
| 12-umumta'lim maktabi | Maktab | Samarqand, Samarqand sh. | Standart | ~360 | `sam12.admin` | `sam12.kutubxonachi1`, `sam12.kutubxonachi2` |  |
| 7-umumta'lim maktabi | Maktab | Buxoro, Kogon | Standart | ~260 | `kog7.admin` | `kog7.kutubxonachi1`, `kog7.kutubxonachi2` |  |
| 31-umumta'lim maktabi | Maktab | Andijon, Asaka | Standart | ~390 | `ask31.admin` | `ask31.kutubxonachi1`, `ask31.kutubxonachi2` |  |
| 5-umumta'lim maktabi | Maktab | Farg‘ona, Marg‘ilon | Standart | ~300 | `mrg5.admin` | `mrg5.kutubxonachi1`, `mrg5.kutubxonachi2` |  |
| 18-umumta'lim maktabi | Maktab | Namangan, Chust | Standart | ~310 | `chs18.admin` | `chs18.kutubxonachi1`, `chs18.kutubxonachi2` | sinov, muddat 20 kunda tugaydi |
| 44-umumta'lim maktabi | Maktab | Qashqadaryo, Shahrisabz | Standart | ~270 | `shs44.admin` | `shs44.kutubxonachi1`, `shs44.kutubxonachi2` | muddat 12 kunda tugaydi |
| 9-umumta'lim maktabi | Maktab | Surxondaryo, Denov | Standart | ~230 | `den9.admin` | `den9.kutubxonachi1`, `den9.kutubxonachi2` |  |
| 27-umumta'lim maktabi | Maktab | Xorazm, Xiva | Standart | ~250 | `xiv27.admin` | `xiv27.kutubxonachi1`, `xiv27.kutubxonachi2` | **to'xtatilgan, kira olmaydi** |
| 3-umumta'lim maktabi | Maktab | Navoiy, Zarafshon | Standart | ~210 | `zar3.admin` | `zar3.kutubxonachi1`, `zar3.kutubxonachi2` |  |
| 15-umumta'lim maktabi | Maktab | Qoraqalpog‘iston, Nukus | Standart | ~330 | `nuk15.admin` | `nuk15.kutubxonachi1`, `nuk15.kutubxonachi2` |  |
| Axborot texnologiyalari akademik litseyi | Litsey | Toshkent sh., Mirzo Ulug‘bek | Standart | ~280 | `ital.admin` | `ital.kutubxonachi1`, `ital.kutubxonachi2` |  |
| Tibbiyot akademik litseyi | Litsey | Samarqand, Samarqand sh. | Standart | ~220 | `stal.admin` | `stal.kutubxonachi1`, `stal.kutubxonachi2` |  |
| Pedagogika akademik litseyi | Litsey | Jizzax, Jizzax sh. | Standart | ~170 | `jpal.admin` | `jpal.kutubxonachi1` |  |
| Iqtisodiyot akademik litseyi | Litsey | Andijon, Andijon sh. | Standart | ~160 | `aial.admin` | `aial.kutubxonachi1` | sinov, muddat 25 kunda tugaydi |
| Chirchiq qurilish texnikumi | Kollej | Toshkent v., Chirchiq | Standart | ~350 | `chqt.admin` | `chqt.kutubxonachi1`, `chqt.kutubxonachi2` |  |
| Farg'ona tibbiyot texnikumi | Kollej | Farg‘ona, Farg‘ona sh. | Standart | ~400 | `ftt.admin` | `ftt.kutubxonachi1`, `ftt.kutubxonachi2`, `ftt.kutubxonachi3` |  |
| Namangan iqtisodiyot va servis texnikumi | Kollej | Namangan, Namangan sh. | Standart | ~300 | `nist.admin` | `nist.kutubxonachi1`, `nist.kutubxonachi2` |  |
| Guliston agrar texnikumi | Kollej | Sirdaryo, Guliston | Boshlang'ich | ~240 | `gat.admin` | `gat.kutubxonachi1`, `gat.kutubxonachi2` |  |
| Toshkent texnika va innovatsiyalar universiteti | OTM | Toshkent sh., Yashnobod | Premium | ~500 | `ttiu.admin` | `ttiu.kutubxonachi1`, `ttiu.kutubxonachi2`, `ttiu.kutubxonachi3` |  |
| Samarqand pedagogika universiteti | OTM | Samarqand, Samarqand sh. | Premium | ~500 | `spu.admin` | `spu.kutubxonachi1`, `spu.kutubxonachi2`, `spu.kutubxonachi3` |  |
| Buxoro muhandislik instituti | OTM | Buxoro, Buxoro sh. | Standart | ~480 | `bmi.admin` | `bmi.kutubxonachi1`, `bmi.kutubxonachi2`, `bmi.kutubxonachi3` |  |
| Andijon tibbiyot universiteti | OTM | Andijon, Andijon sh. | Premium | ~500 | `atu.admin` | `atu.kutubxonachi1`, `atu.kutubxonachi2`, `atu.kutubxonachi3` |  |
| Qarshi iqtisodiyot universiteti | OTM | Qashqadaryo, Qarshi | Standart | ~450 | `qiu.admin` | `qiu.kutubxonachi1`, `qiu.kutubxonachi2`, `qiu.kutubxonachi3` | **obuna muddati o'tgan, kira olmaydi** |
| Navro'z xususiy maktabi | Xususiy maktab | Toshkent v., Zangiota | Boshlang'ich | ~140 | `navroz.admin` | `navroz.kutubxonachi1` |  |
| Zukko xususiy maktabi | Xususiy maktab | Samarqand, Urgut | Boshlang'ich | ~110 | `zukko.admin` | — (admin ikkala rolda) |  |
| Istiqbol xususiy maktabi | Xususiy maktab | Farg‘ona, Qo‘qon | Standart | ~180 | `istq.admin` | `istq.kutubxonachi1` |  |
| Navoiy viloyat axborot-kutubxona markazi | Kutubxona markazi | Navoiy, Navoiy sh. | Standart | ~320 | `nvakm.admin` | `nvakm.kutubxonachi1`, `nvakm.kutubxonachi2` |  |

## Sinab ko'rish uchun

- **Kutubxonachi → Qaytarish → «Muddati o'tganlar»**: qarzdorlar. Ularning kartasini «Berish» ga kiritsangiz, tizim kitob bermaydi.
- **Admin → Hisobotlar**: qarzdorlar, ommabop kitoblar, reyting, oylik grafik (yozda pasayish ko'rinadi), Excel/PDF.
- **Admin → Hisobdan chiqarish**: tasdiq kutayotgan so'rovlar.
- **Kutubxonachi → Sharhlar**: tasdiq kutayotgan sharhlar.
- **Super-admin → Muassasalar**: sinov, to'xtatilgan, muddati tugayotgan va o'tgan muassasalar; **Murojaatlar** va **To'lovlar**.
