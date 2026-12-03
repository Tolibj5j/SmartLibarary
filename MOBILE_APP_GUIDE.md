# 📱 **MOBIL ILOVA - To'liq yo'riqnoma**

## ✅ **Tayyor!**

**React Native mobil ilova** to'liq tayyor va GitHub'ga yuklangan!

---

## 🎯 **Ilova funksiyalari:**

### **1. Login (2 ta yo'l):**

#### **A. QR kod orqali (tavsiya!)** ⭐
- Desktop'da katalog → "Kitob qo'shish" → Burchakdagi QR icon
- Mobil ilovada "📷 QR kod orqali kirish"
- QR ni skaner qilish
- **Avtomatik login!** (parol kerak emas)

#### **B. Login va parol bilan:**
- "📝 Login va parol bilan" bosish
- Username: `chl145.kutubxonachi1`
- Parol: (desktop bilan bir xil)
- "Kirish" bosish

### **2. ISBN Skaner:**
- "📷 ISBN Skaner qilish" bosish
- Kamera ruxsatini berish
- Kitob barkodini ko'rsatish
- **"✅ Yuborildi!"** xabari
- Desktop'da avtomatik ko'rinadi

---

## 🚀 **Qanday ishlatish?**

### **Hozir test qilish uchun (Expo Go):**

**Telefonda:**
1. **Google Play** (Android) yoki **App Store** (iOS) dan **"Expo Go"** ni o'rnating
2. Expo Go ni oching

**Kompyuterda (lokal test):**
```bash
cd /projects/sandbox/SmartLibarary/mobile
npm install
npx expo start
```

**Terminal'da QR kod paydo bo'ladi:**
- **Android:** Expo Go → "Scan QR Code" → Kompyuterdagi QR ni skaner qiling
- **iPhone:** Oddiy kamera → QR ni skaner qiling → "Open in Expo Go"

**Ilova telefonda ochiladi!** ✅

---

### **Production uchun (APK/IPA build):**

```bash
cd /projects/sandbox/SmartLibarary/mobile

# EAS CLI o'rnatish (bir marta)
npm install -g eas-cli

# Expo account
eas login

# Build sozlash
eas build:configure

# Android APK
eas build --platform android --profile preview

# (5-10 daqiqa kutish)
# Link paydo bo'ladi: APK yuklab olish
```

**APK faylni telefonga yuklang va o'rnating!**

---

### **Google Play'ga yuklash:**

```bash
# Production build
eas build --platform android --profile production

# Submit
eas submit --platform android
```

**Review ~3-7 kun.**

---

## 🔧 **Texnik ma'lumotlar:**

### **API URL:**
```javascript
const API_URL = 'https://smartlibrary-aiyt.onrender.com/api';
```

Agar boshqa URL kerak bo'lsa, `mobile/App.js` da o'zgartiring.

### **Backend endpoints:**

**QR Login:**
```
POST /api/library/scanner-session/<session_id>/mobile-login
Response: { token: "abc123...", user: {...} }
```

**ISBN Skaner:**
```
POST /api/library/scan-isbn
Headers: Authorization: Token abc123...
Body: { isbn: "9785171234567" }
Response: { id: 123, status: "pending", ... }
```

### **Qanday ishlaydi:**

```
📱 MOBIL ILOVA                    🌐 SERVER                    💻 DESKTOP
     │                              │                            │
     │ 1. QR Skaner                 │                            │
     │───────────────────────────>  │                            │
     │                              │                            │
     │ 2. POST mobile-login         │                            │
     │   (session_id)               │                            │
     │───────────────────────────>  │                            │
     │                              │                            │
     │ 3. Token olinadi             │                            │
     │<─────────────────────────────│                            │
     │                              │                            │
     │ 4. ISBN Skaner               │                            │
     │───────────────────────────>  │                            │
     │                              │                            │
     │ 5. ScannedBook yaratish      │                            │
     │   (status=pending)           │                            │
     │                              │                            │
     │                              │ 6. Desktop navbatni ko'radi│
     │                              │<────────────────────────────│
     │                              │                            │
     │                              │ 7. Malumotlar to'ldiriladi │
     │                              │    va saqlanadi            │
```

---

## 📊 **Git commits:**

```bash
git log --oneline -5

5ec2345 - feat: Complete mobile app with QR login
f014933 - fix: Add QR scanner patch to app.html
14b235d - fix: Add QR scanner button via patch file
1a4fe23 - feat: Add QR scanner button to catalog + guide
bca37d8 - feat: Add QR code scanner session system
```

✅ **GitHub:** https://github.com/Tolibj5j/SmartLibarary/tree/feat/large-demo-data

---

## 🎥 **Video yo'riqnoma (matn):**

### **Desktop (kutubxonachi):**
1. Browser: https://smartlibrary-aiyt.onrender.com
2. Login: `demo.kutubxonachi` + parol
3. **Katalog** → **"+ Kitob qo'shish"**
4. O'ng yuqori burchakda **QR icon** ko'rinadi (ko'k kvadrat)
5. QR icon'ga bosing → **QR kod** modal ochiladi

### **Mobile (telefon):**
1. **Expo Go** ni oching (yoki o'rnatilgan ilova)
2. Kompyuterdagi QR kodni skaner qiling
3. **Ilova ochiladi**
4. **"📷 QR kod orqali kirish"** bosing
5. Desktop'dagi QR kodni skaner qiling
6. **"✅ Muvaffaqiyatli"** → Avtomatik login!
7. **"📷 ISBN Skaner qilish"** bosing
8. Kamera ruxsatini bering
9. Kitob **ISBN barkodini** ko'rsating
10. **"✅ Yuborildi!"** xabari

### **Desktop (yana):**
1. Brauzerda **"📱 ISBN Navbati"** sahifasiga o'ting
2. Skaner qilingan ISBN **ko'rinadi**!
3. ISBN'ga bosing → Modal oyna
4. Google Books malumotlarini ko'ring
5. Qo'lda: **janr, nusxa, javon**
6. **"✅ Saqlash"** → **Kitob yaratildi!**

---

## ❓ **FAQ:**

### **Q: Expo Go kerakmi?**
**A:** Test uchun ha. Production uchun APK build qiling.

### **Q: APK qanday yaratiladi?**
**A:** `eas build --platform android --profile preview` (yuqoriga qarang)

### **Q: QR kod nima uchun kerak?**
**A:** Parol kiritmasdan tez login qilish uchun. Desktop'dagi token mobil ilovaga beriladi.

### **Q: QR kodsiz login mumkinmi?**
**A:** Ha! "📝 Login va parol bilan" variantini tanlang.

### **Q: Desktop'da QR icon yo'q?**
**A:** 2-5 daqiqa kutib, Render.com deploy bo'lishini kutish. Yoki browser cache'ni tozalang (Ctrl+Shift+R).

### **Q: Mobil ilovada "Session topilmadi" xatosi?**
**A:** QR kod 5 daqiqadan keyin yaroqsiz bo'ladi. Desktop'da yangi QR kod yaratish kerak.

### **Q: Bir nechta kutubxonachi ishlatishi mumkinmi?**
**A:** Ha! Har biri o'z login va paroli bilan mobil ilovaga kiradi.

---

## 🎉 **Xulosa:**

✅ **Mobil ilova tayyor** (React Native + Expo)  
✅ **QR login ishlaydi** (parol kerak emas!)  
✅ **ISBN skaner ishlaydi** (kamera + barcode)  
✅ **Desktop bilan bog'langan** (real-time navbat)  
✅ **GitHub'ga yuklangan** (feat/large-demo-data)  
✅ **API URL sozlangan** (smartlibrary-aiyt.onrender.com)  

**HOZIR TEST QILING!** 📱💻🚀

---

**Muammolar bo'lsa, menga yozing!** 👨‍💻
