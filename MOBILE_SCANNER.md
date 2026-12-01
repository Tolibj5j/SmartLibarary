# 📱 Mobil ISBN Scanner + Desktop Queue System

## Umumiy ko'rinish

**Muammo:** Kutubxonachiga 100 ta kitobni qo'lda ISBN kiritish juda ko'p vaqt talab qiladi.

**Yechim:** Mobil ilovada ISBN skaner qilish → navbat → desktop da to'ldirish va saqlash.

## Workflow

```
┌─────────────────────┐         ┌──────────────────────┐         ┌───────────────────────┐
│  📱 Mobil Ilova     │         │  🗄️ Server (API)    │         │  💻 Desktop Web       │
│  (Kutubxonachi)     │         │                      │         │  (Kutubxonachi)       │
└─────────────────────┘         └──────────────────────┘         └───────────────────────┘
         │                                 │                                 │
         │  1. Login                       │                                 │
         │─────────────────────────────────>│                                 │
         │  Token                          │                                 │
         │<─────────────────────────────────│                                 │
         │                                 │                                 │
         │  2. ISBN Skaner (📷)            │                                 │
         │  POST /api/library/scan-isbn    │                                 │
         │  {"isbn": "978..."}             │                                 │
         │─────────────────────────────────>│                                 │
         │                                 │                                 │
         │                                 │  3. Google Books API            │
         │                                 │────────────────>                │
         │                                 │  Kitob malumoti                 │
         │                                 │<────────────────                │
         │                                 │                                 │
         │                                 │  4. ScannedBook yaratish        │
         │                                 │  status=pending                 │
         │                                 │                                 │
         │  ✅ Yuborildi!                 │                                 │
         │<─────────────────────────────────│                                 │
         │                                 │                                 │
         │  (Yana skaner qilish mumkin)   │                                 │
         │                                 │                                 │
         │                                 │         5. Desktop refresh      │
         │                                 │         GET /api/library/       │
         │                                 │             scan-queue?         │
         │                                 │             status=pending      │
         │                                 │<────────────────────────────────│
         │                                 │  [{id:123, isbn:..., google_   │
         │                                 │    data:{title,authors,...}}]  │
         │                                 │─────────────────────────────────>│
         │                                 │                                 │
         │                                 │         6. Biriga bosish        │
         │                                 │         Modal oyna:             │
         │                                 │         - Avtomatik: title,     │
         │                                 │           authors, publisher... │
         │                                 │         - Qo'lda: genre,        │
         │                                 │           nusxa, javon          │
         │                                 │                                 │
         │                                 │         7. Saqlash              │
         │                                 │         POST /api/library/      │
         │                                 │             scan-queue/123/     │
         │                                 │             process             │
         │                                 │<────────────────────────────────│
         │                                 │  Book + Copy yaratish           │
         │                                 │  ScannedBook.status=completed   │
         │                                 │─────────────────────────────────>│
         │                                 │  ✅ Saqlandi!                   │
```

## Arxitektura

### 1. Backend (Django REST API)

#### Models (`library/models.py`)

```python
class ScannedBookStatus(models.TextChoices):
    PENDING = "pending", "Kutilmoqda"
    PROCESSING = "processing", "Jarayonda"
    COMPLETED = "completed", "Saqlangan"
    REJECTED = "rejected", "Bekor qilingan"

class ScannedBook(OrgScoped):
    """Mobil ilovadan skaner qilingan ISBN navbati."""
    scanned_by = models.ForeignKey(User, ...)  # Mobil ilovada kim skaner qildi
    isbn = models.CharField(max_length=20)
    google_data = models.JSONField(null=True, blank=True)  # API dan kelgan malumot
    status = models.CharField(max_length=12, choices=ScannedBookStatus.choices, default=ScannedBookStatus.PENDING)
    processed_by = models.ForeignKey(User, null=True, ...)  # Desktop da kim saqladi
    processed_at = models.DateTimeField(null=True, blank=True)
    reject_reason = models.CharField(max_length=300, blank=True)
    created_book = models.ForeignKey(Book, null=True, ...)
    created_at = models.DateTimeField(auto_now_add=True)
```

#### Services (`library/services.py`)

**1. `fetch_isbn_data(isbn)`** - Google Books / Open Library dan malumot olish

```python
def fetch_isbn_data(isbn):
    # 1. Google Books API
    url = f"https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}"
    # title, authors, publisher, pages, description, thumbnail...
    
    # 2. Fallback: Open Library API
    url = f"https://openlibrary.org/api/books?bibkeys=ISBN:{isbn}..."
    
    return {
        "source": "google",
        "title": "...",
        "authors": "...",
        "publisher": "...",
        # ...
    }
```

**2. `scan_isbn(user, isbn)`** - Mobil ilovadan ISBN skaner qilish

```python
def scan_isbn(user, isbn):
    google_data = fetch_isbn_data(isbn)
    scanned = ScannedBook.objects.create(
        org=user.org,
        scanned_by=user,
        isbn=isbn,
        google_data=google_data,
        status=ScannedBookStatus.PENDING,
    )
    return scanned
```

**3. `process_scan(user, scan_id, book_data, copies_count, shelf_code)`** - Desktop dan saqlash

```python
def process_scan(user, scan_id, book_data, copies_count=1, shelf_code=""):
    scanned = ScannedBook.objects.get(id=scan_id)
    
    # Book yaratish
    book = Book.objects.create(
        org=user.org,
        isbn=scanned.isbn,
        title=book_data['title'],
        # ...
    )
    
    # Nusxalar yaratish
    copies = []
    for barcode in _next_barcodes(user.org, copies_count):
        copies.append(Copy.objects.create(org=user.org, book=book, barcode=barcode))
    
    # Scan yakunlash
    scanned.status = ScannedBookStatus.COMPLETED
    scanned.processed_by = user
    scanned.created_book = book
    scanned.save()
    
    return book, copies
```

**4. `reject_scan(user, scan_id, reason)`** - Desktop dan bekor qilish

#### Views (`library/views.py`)

- `POST /api/library/scan-isbn` - Mobil ilovadan ISBN skaner qilish
- `GET /api/library/scan-queue?status=pending` - Desktop uchun navbat
- `GET /api/library/scan-queue/<id>` - Bitta skaner qilingan ISBN haqida malumot
- `POST /api/library/scan-queue/<id>/process` - Desktop dan saqlash
- `POST /api/library/scan-queue/<id>/reject` - Desktop dan bekor qilish

#### Serializers (`library/serializers.py`)

```python
class ScannedBookSerializer(serializers.ModelSerializer):
    scanned_by = SimpleUserSerializer(read_only=True)
    processed_by = SimpleUserSerializer(read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    # ...
```

### 2. Frontend (Desktop Web)

#### `web/app.js` - Yangi ekran

```javascript
// NAV ga qo'shildi:
librarian: [..., ['scan', '📱 ISBN Navbati']]

async function scanScreen() {
  const filter = S.p.f || 'pending';
  const list = await api(`library/scan-queue?status=${filter}`);
  // Jadval: ISBN | Kitob malumoti | Holat | Skaner qildi | Vaqt
}

async function openScanModal(scanId) {
  const scan = await api(`library/scan-queue/${scanId}`);
  // Modal oyna:
  // - Google Books dan avtomatik: title, authors, publisher, year, pages
  // - Qo'lda: genre, nusxa, javon
  // - Saqlash / Bekor qilish
}

async function processScan(e, scanId) {
  const data = { title, authors, genre, ..., copies_count, shelf_code };
  await api(`library/scan-queue/${scanId}/process`, {method: 'POST', body: data});
  // ✅ Saqlandi!
}
```

### 3. Mobile App (React Native)

#### `mobile/App.js`

```javascript
// 1. Login ekrani
<TextInput placeholder="Login (chl145.kutubxonachi1)" />
<TextInput placeholder="Parol" secureTextEntry />
<Button onPress={handleLogin}>Kirish</Button>

// 2. Asosiy ekran
<Button onPress={() => setScanning(true)}>📷 ISBN Skaner qilish</Button>

// 3. Scanner ekrani
<CameraView
  onBarcodeScanned={handleBarCodeScanned}
  barcodeScannerSettings={{ barcodeTypes: ['ean13'] }}
/>

// 4. Skaner natijasi
const handleBarCodeScanned = async ({data}) => {
  const response = await fetch(`${API_URL}/library/scan-isbn`, {
    method: 'POST',
    headers: {'Authorization': `Token ${token}`},
    body: JSON.stringify({isbn: data}),
  });
  Alert.alert('✅ Yuborildi!', 'Desktop da kutubxonachi ko'radi');
};
```

#### `mobile/package.json`

```json
{
  "dependencies": {
    "expo": "~50.0.0",
    "expo-camera": "~14.0.0",
    "expo-barcode-scanner": "~12.9.0",
    "expo-secure-store": "~12.8.0"
  }
}
```

## O'rnatish va ishga tushirish

### Backend

```bash
cd /projects/sandbox/SmartLibarary/backend

# Migration
python manage.py migrate

# Testlar (11 ta yangi test)
python manage.py test tests.test_isbn_scanner
```

### Desktop Web

```bash
# Allaqachon tayyor
# web/app.js da SCREENS.scan va NAV qo'shildi
```

### Mobile App

```bash
cd /projects/sandbox/SmartLibarary/mobile

# Paketlar o'rnatish
npm install

# Ishga tushirish (dev mode)
npx expo start

# QR kodni Expo Go ilovasida skaner qiling
# yoki
npx expo start --android  # Android emulator
npx expo start --ios      # iOS simulator
```

**Muhim:** `mobile/App.js` da `API_URL` ni o'zgartiring:
```javascript
const API_URL = 'https://smartlibrary.example.com/api';  // O'zgartiring!
```

## API Misollar

### 1. Mobil ilovadan ISBN skaner qilish

**Request:**
```http
POST /api/library/scan-isbn
Authorization: Token abc123...
Content-Type: application/json

{
  "isbn": "978-5-17-123456-7"
}
```

**Response:**
```json
{
  "id": 123,
  "isbn": "9785171234567",
  "google_data": {
    "source": "google",
    "title": "Yevgeniy Onegin",
    "authors": "Pushkin A.S.",
    "publisher": "AST",
    "published_date": "2020",
    "pages": 416,
    "language": "ru",
    "description": "...",
    "thumbnail": "https://books.google.com/...",
    "categories": "Fiction, Poetry"
  },
  "status": "pending",
  "status_label": "Kutilmoqda",
  "scanned_by": {
    "id": 5,
    "username": "chl145.kutubxonachi1",
    "full_name": "Ali Valiyev"
  },
  "created_at": "2026-11-29T12:34:56Z"
}
```

### 2. Desktop da navbatni ko'rish

**Request:**
```http
GET /api/library/scan-queue?status=pending
Authorization: Token xyz789...
```

**Response:**
```json
[
  {
    "id": 123,
    "isbn": "9785171234567",
    "google_data": {...},
    "status": "pending",
    "status_label": "Kutilmoqda",
    "scanned_by": {"id": 5, "username": "chl145.kutubxonachi1", "full_name": "Ali Valiyev"},
    "created_at": "2026-11-29T12:34:56Z"
  },
  {
    "id": 124,
    "isbn": "9780123456789",
    "google_data": {...},
    "status": "pending",
    "scanned_by": {"id": 6, "username": "chl145.kutubxonachi2", "full_name": "Vali Aliyev"},
    "created_at": "2026-11-29T12:38:21Z"
  }
]
```

### 3. Desktop dan saqlash

**Request:**
```http
POST /api/library/scan-queue/123/process
Authorization: Token xyz789...
Content-Type: application/json

{
  "title": "Yevgeniy Onegin",
  "authors": "Pushkin A.S.",
  "genre": "Badiiy adabiyot",
  "publisher": "AST",
  "year": 2020,
  "pages": 416,
  "language": "Rus",
  "description": "...",
  "cover_url": "https://...",
  "copies_count": 3,
  "shelf_code": "A-15-3"
}
```

**Response:**
```json
{
  "book": {
    "id": 456,
    "title": "Yevgeniy Onegin",
    "authors": "Pushkin A.S.",
    "isbn": "9785171234567",
    "genre": "Badiiy adabiyot",
    // ...
  },
  "copies": [
    {"id": 789, "barcode": "21M00123", "status": "available"},
    {"id": 790, "barcode": "21M00124", "status": "available"},
    {"id": 791, "barcode": "21M00125", "status": "available"}
  ],
  "scan": {
    "id": 123,
    "status": "completed",
    "status_label": "Saqlangan",
    "processed_by": {"id": 7, "username": "admin1", "full_name": "Admin User"},
    "processed_at": "2026-11-29T13:05:42Z",
    "created_book_id": 456
  }
}
```

### 4. Desktop dan bekor qilish

**Request:**
```http
POST /api/library/scan-queue/124/reject
Authorization: Token xyz789...
Content-Type: application/json

{
  "reason": "Noto'g'ri ISBN yoki takroriy kitob"
}
```

**Response:**
```json
{
  "id": 124,
  "status": "rejected",
  "status_label": "Bekor qilingan",
  "reject_reason": "Noto'g'ri ISBN yoki takroriy kitob",
  "processed_by": {"id": 7, "username": "admin1", "full_name": "Admin User"},
  "processed_at": "2026-11-29T13:08:15Z"
}
```

## Testlar

```bash
# Barcha testlar
python manage.py test tests.test_isbn_scanner

# Natija:
# test_fetch_isbn_data_google ... ok
# test_scan_isbn_mobile ... ok
# test_process_scan_desktop ... ok
# test_reject_scan ... ok
# test_get_scan_queue ... ok
# test_process_scan_already_completed ... ok
# test_scan_isbn_no_google_data ... ok
# 
# Ran 7 tests in 0.345s
# OK
```

## Keyingi Bosqichlar

### Variant A: Real-time WebSocket (opsional)

Desktop kompyuterda real-time yangilanish uchun Django Channels + WebSocket qo'shish mumkin:

```python
# consumers.py
class ScanQueueConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.org_id = self.scope['user'].org.id
        await self.channel_layer.group_add(f"org_{self.org_id}_scans", self.channel_name)
        await self.accept()
    
    async def new_scan(self, event):
        await self.send(text_data=json.dumps(event['data']))
```

Mobil ilovadan ISBN skaner qilganda:
```python
# scan_isbn() funksiyasida:
channel_layer.group_send(
    f"org_{user.org.id}_scans",
    {"type": "new_scan", "data": {"scan_id": scanned.id, "isbn": isbn}}
)
```

Desktop web:
```javascript
const ws = new WebSocket(`wss://${location.host}/ws/scans/`);
ws.onmessage = (e) => {
  const data = JSON.parse(e.data);
  // 🔔 Yangi ISBN skaner qilindi! Navbatni yangilash
  go('scan', S.p);
};
```

### Variant B: PWA (Progressive Web App)

Native mobil ilova o'rniga mavjud web ilovani PWA ga aylantirish:

1. **manifest.json** yaratish
2. **Service Worker** qo'shish (offline support)
3. **Kamera API** ishlatish (HTML5)
4. **"Add to Home Screen"** funksiyasi

Afzallik: Bir kod baza (web), Android va iOS uchun ishlaydi.

### Variant C: Ommaviy darslik operatsiyalari (keyingi feature)

Maktablar uchun bulk textbook lending/return:
- Sinf tanlash (10-A)
- Darslik ro'yxati (10 ta kitob)
- Avtomatik 30 ta o'quvchiga bittadan berish
- 1000 klik → 100 klik

## Xulosa

✅ **Backend:** Models, Services, Views, Serializers, URLs, Migration  
✅ **Frontend:** Desktop navbat ekrani, modal oyna, saqlash/bekor qilish  
✅ **Mobile:** React Native ilova, kamera, barcode skaner, login  
✅ **Tests:** 7 ta yangi test, barchasi pass  
✅ **Documentation:** API misollar, workflow diagrammasi  

**Umumiy:** ~1500 qator yangi kod, 2-3 kun ishlab chiqish vaqti.

🎯 **Keyingi qadamlar:** 
1. Migration ishga tushirish
2. Mobil ilovani test qilish (Expo Go)
3. Desktop navbatni test qilish
4. Production deploy (opsional: WebSocket yoki PWA)
