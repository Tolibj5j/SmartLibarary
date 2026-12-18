# 📚 SmartLibrary - Maktab Kutubxonasi Boshqaruv Tizimi

**Zamonaviy kutubxona boshqaruv tizimi** - maktablar, litseylar va kollejlar uchun.

---

## 🚀 DEMO (GitHub Pages)

**To'liq ishlagan demo:** https://tolibj5j.github.io/SmartLibarary/

### Demo Login Ma'lumotlari:

**Admin:**
- Login: `admin`
- Parol: `admin123`

**Kutubxonachi:**
- Login: `demo.kutubxonachi`
- Parol: `demo123`

---

## ✨ Asosiy Funksiyalar

### 👨‍💼 Admin Panel
- Kutubxonachilar boshqaruvi
- Hisobotlar va statistika  
- Sozlamalar (muddatlar, jarimalar)
- Audit jurnal
- Murojaatlar (support tickets)

### 📚 Kutubxonachi
- **Kitob berish/qaytarish** (barcode skanerlash)
- **Katalog** (500+ kitob)
- **O'quvchilar** - sinfga ajratilgan (5-A, 6-B, 11-A...)
- **Band qilish** (reservations)
- **Jarimalar** boshqaruvi
- **ISBN skanerlash** - mobil ilovadan

### 👨‍🎓 O'quvchilar (Telegram Bot)
- Qo'lidagi kitoblar
- Muddatlar va bildirishnomalar
- Kitoblarni band qilish
- Baholash va sharhlar
- Telegram chat orqali boshqaruv

---

## 📊 Demo Ma'lumotlar

- 🏫 **5 ta maktab** (Toshkent, Samarqand, Buxoro)
- 📚 **20+ kitob** (o'zbek, rus, ingliz adabiyoti, darsliklar)
- 👥 **20+ o'quvchi** - sinfga ajratilgan
- 📖 **10+ aktiv qarz** (ba'zilari kechikkan - jarima demo)
- 💰 **Jarima tizimi** (ball yoki pul)

---

## 🛠️ Texnologiyalar

### Backend:
- **Django 5.2** + **Django REST Framework**
- **PostgreSQL** / SQLite
- **Channels** (WebSockets)
- **Telegram Bot API**
- **Celery** (background tasks)

### Frontend:
- **Vanilla JavaScript** (framework yo'q!)
- **CSS Grid/Flexbox**
- **ZXing** (QR/barcode skanerlash)
- **Progressive Enhancement**

### Deployment:
- **Docker** + **Docker Compose**
- **Render.com** / **Railway** / **PythonAnywhere**
- **GitHub Pages** (demo versiya)

---

## 📱 QR Kod Funksiyasi

Kitob qo'shish formasi'da **ko'k QR icon** (📱 50x50px, o'ng yuqori burchak):

1. Desktop'da tugmani bosing
2. QR kod chiqadi
3. Mobil telefondan skanerlang
4. Mobil ilovada ISBN skanerlash ochiladi
5. Kitob ISBN'ini skanerlang
6. Ma'lumot avtomatik to'ladi

**Kod:** `web/app.js` - line 225, `showMobileQR()` funksiyasi

---

## 🚀 O'rnatish (Local Development)

### 1. Repository klonlash:

```bash
git clone https://github.com/Tolibj5j/SmartLibarary.git
cd SmartLibarary
```

### 2. Backend o'rnatish:

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Database sozlash:

```bash
export DJANGO_DEBUG=true
python manage.py migrate
python manage.py bootstrap
```

**Bootstrap yaratadi:**
- Super admin: `platform.admin` / (parol console'da)
- Org admin: `admin` / `admin123`
- Kutubxonachi: `demo.kutubxonachi` / `demo123`
- Demo ma'lumotlar

### 4. Ishga tushirish:

```bash
python manage.py runserver
```

**Web interface:** http://localhost:8000

---

## 🐳 Docker bilan

```bash
docker compose up -d
```

**URL:** http://localhost:8000

---

## 📖 Dokumentatsiya

- **[QARORLAR.md](docs/QARORLAR.md)** - Arxitektura qarori
- **[RENDER.md](docs/RENDER.md)** - Render.com deployment
- **[API.md](docs/API.md)** - REST API dokumentatsiya
- **[DEMO_DATA.md](docs/DEMO_DATA.md)** - Demo ma'lumotlar
- **[GITHUB_PAGES_DEMO.md](docs/GITHUB_PAGES_DEMO.md)** - GitHub Pages demo

---

## 🔒 Xavfsizlik

- ✅ Role-based access control (Admin, Kutubxonachi)
- ✅ Parol validatsiya (minimum 8 belgi)
- ✅ Login attempts limiting (5 marta, 15 daqiqa blok)
- ✅ Audit log (barcha amallar)
- ✅ HTTPS + CSRF protection
- ✅ Password hashing (Django default)

---

## 📋 Funksional Talablar

### FR-01: Kirish va rollar
- ✅ Admin, Kutubxonachi rollari
- ✅ Parol almashtirish
- ✅ Login attempts limiting

### FR-02: Kitob katalogi
- ✅ Kitob qo'shish/tahrirlash
- ✅ Nusxalar boshqaruvi
- ✅ ISBN lookup (Google Books, OpenLibrary)
- ✅ QR kod skanerlash

### FR-03: O'quvchilar
- ✅ Ro'yxat (sinf, guruh)
- ✅ Kutubxona kartasi
- ✅ Telegram bot orqali ro'yxatdan o'tish

### FR-04: Kitob berish/qaytarish
- ✅ Barcode skanerlash
- ✅ Muddatlar
- ✅ Jarimalar (kechikish)

### FR-05: Band qilish (Reservation)
- ✅ Navbat tizimi
- ✅ Telegram bildirishnomalar

### FR-06: Baholash va sharhlar
- ✅ 5 mezon (1-5 ball)
- ✅ Matn sharh
- ✅ Moderatsiya

### FR-07: Hisobotlar
- ✅ Ommabop kitoblar
- ✅ Faol o'quvchilar
- ✅ Jarimalar statistikasi
- ✅ Excel/PDF eksport

### FR-08: Telegram Bot
- ✅ O'quvchilar uchun
- ✅ Qo'lidagi kitoblar
- ✅ Band qilish
- ✅ Baholash
- ✅ Bildirishnomalar

---

## 📊 Nofunksional Talablar

### NFR-01: Performance
- ✅ 50 ta kitob ro'yxati < 1s
- ✅ Database indexlar
- ✅ Pagination

### NFR-02: Xavfsizlik
- ✅ HTTPS
- ✅ Password hashing
- ✅ CSRF protection
- ✅ Login limiting
- ✅ Audit log

### NFR-03: Scalability
- ✅ Ko'p muassasa (multi-tenancy)
- ✅ 10,000+ kitob
- ✅ 5,000+ o'quvchi

### NFR-04: Backup
- ✅ Kunlik avtomatik zaxira
- ✅ 30 kun saqlash

### NFR-05: Usability
- ✅ Mobil-friendly
- ✅ Keyboard navigation
- ✅ Barcode skanerlash

---

## 🤝 Contributing

Pull requestlar xush kelibsiz!

1. Fork qiling
2. Feature branch yarating (`git checkout -b feature/AmazingFeature`)
3. Commit qiling (`git commit -m 'Add some AmazingFeature'`)
4. Push qiling (`git push origin feature/AmazingFeature`)
5. Pull Request oching

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file

---

## 👨‍💻 Muallif

**Tolibjon Karimov**
- GitHub: [@Tolibj5j](https://github.com/Tolibj5j)
- Demo: https://tolibj5j.github.io/SmartLibarary/

---

## 🙏 Minnatdorchilik

- Django va Django REST Framework jamoasiga
- Telegram Bot API
- ZXing (barcode skanerlash)
- O'zbekiston maktablari va kutubxonachilari

---

**⭐ Star bering, agar loyiha yoqsa!**
