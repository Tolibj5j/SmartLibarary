// Catalog ekraniga QR scanner tugmasini qo'shish
// Bu faylni app.js dan keyin yuklang yoki app.js ichiga qo'shing

// SCREENS.cat funksiyasini override qilamiz
const originalCatScreen = SCREENS.cat;

SCREENS.cat = async function() {
  const result = await originalCatScreen.call(this);
  
  // "📚 Katalog" qatoridagi "Kitob qo'shish" tugmasi oldiga "QR orqali skaner" qo'shamiz
  return result.replace(
    '<button class="b" onclick="go(\'cat\',{frm:1})">+ Kitob qo\'shish</button>',
    '<button class="b" onclick="openQRScannerModal()">📱 QR orqali skaner</button><button class="b" onclick="go(\'cat\',{frm:1})">+ Kitob qo\'shish</button>'
  );
};

console.log('✅ QR Scanner button patched to catalog screen');
