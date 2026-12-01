# SmartLibrary Mobile App (ISBN Scanner)

Mobil ilovada kutubxonachi ISBN skanerlash uchun kamera ishlatadi.

## Texnologiyalar

- **React Native** (Expo) - Android va iOS uchun native ilova
- **expo-camera** - Kamera va barcode/QR skaner
- **expo-barcode-scanner** - ISBN (EAN-13) ni taniydi

## Setup

```bash
# Node.js va npm o'rnatilgan bo'lishi kerak
npm install -g expo-cli

# Loyihani yaratish
cd /projects/sandbox/SmartLibarary/mobile
npm install

# Ishga tushirish (dev mode)
expo start

# Expo Go ilovasida test qilish:
# 1. Android/iOS da Expo Go o'rnating
# 2. QR kodni skanerlang
```

## API Endpoints

```
POST /api/library/scan-isbn
{
  "isbn": "9785171234567"
}

Response:
{
  "id": 123,
  "isbn": "9785171234567",
  "google_data": {...},
  "status": "pending",
  "created_at": "2026-11-29T12:34:56Z"
}
```

## Login

Kutubxonachi mobil ilovaga kirish uchun:
- **Login:** `chl145.kutubxonachi1`
- **Parol:** desktop dan berilgan parol

Token `AsyncStorage` ga saqlanadi.

## Workflow

1. Kutubxonachi mobil ilovaga kiradi
2. "ISBN Skaner" tugmasini bosadi
3. Kamera ochiladi, kitob ISBN ni skaner qiladi
4. Ilova ISBN ni serverga yuboradi (navbatga qo'shadi)
5. "✅ Yuborildi!" xabari ko'rsatiladi
6. Desktop kompyuterda kutubxonachi navbatni ko'radi va to'ldiradi

## PWA Alternative

Agar native ilova kerak bo'lmasa, mavjud web ilovani PWA ga aylantirish mumkin:
- `manifest.json` yaratish
- Service Worker qo'shish
- Offline support
- "Add to Home Screen" funksiyasi

PWA kamera API dan foydalanadi: `navigator.mediaDevices.getUserMedia()`
