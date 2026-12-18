/* SmartLibrary DEMO - Mock Backend (GitHub Pages uchun) 
 * Backend'siz ishlaydi - barcha ma'lumotlar JavaScript'da
 */

// ============ MOCK DATA ============

const MOCK_DATA = {
  // Maktablar
  orgs: [
    {id: 1, name: "147-maktab", code: "147", type: "school", region: "Toshkent", district: "Yunusobod", plan: "standard", status: "active", expires_at: "2026-12-31"},
    {id: 2, name: "15-son ixtisoslashtirilgan maktab", code: "015", type: "school", region: "Toshkent", district: "Mirobod", plan: "premium", status: "active", expires_at: "2026-12-31"},
    {id: 3, name: "Prezident maktabi", code: "PM01", type: "lyceum", region: "Toshkent", district: "Chilonzor", plan: "premium", status: "active", expires_at: "2026-12-31"},
    {id: 4, name: "Samarqand 42-maktab", code: "SAM42", type: "school", region: "Samarqand", district: "Markaz", plan: "standard", status: "active", expires_at: "2026-12-31"},
    {id: 5, name: "Buxoro 18-maktab", code: "BUX18", type: "school", region: "Buxoro", district: "Markaz", plan: "standard", status: "active", expires_at: "2026-12-31"},
  ],

  // Userlar (admin, kutubxonachilar)
  users: [
    {id: 1, username: "admin", password: "admin123", full_name: "Rahmatov Aziz", org_id: 1, is_org_admin: true, is_librarian: false, roles: ["admin"], must_change_password: false, failed_logins: 0, locked_until: null},
    {id: 2, username: "demo.kutubxonachi", password: "demo123", full_name: "Karimova Madina", org_id: 1, is_org_admin: false, is_librarian: true, roles: ["librarian"], must_change_password: false, failed_logins: 0, locked_until: null},
    {id: 3, username: "librarian2", password: "demo123", full_name: "Toshmatov Sardor", org_id: 1, is_org_admin: false, is_librarian: true, roles: ["librarian"], must_change_password: false, failed_logins: 0, locked_until: null},
  ],

  // O'quvchilar (sinfga ajratilgan)
  members: [
    // 5-A sinf
    {id: 1, org_id: 1, full_name: "Abdullayev Javohir", phone: "+998901234501", group: "5-A", card_number: "5A001", is_active: true},
    {id: 2, org_id: 1, full_name: "Yusupova Madina", phone: "+998901234502", group: "5-A", card_number: "5A002", is_active: true},
    {id: 3, org_id: 1, full_name: "Karimov Abbos", phone: "+998901234503", group: "5-A", card_number: "5A003", is_active: true},
    // 5-B sinf
    {id: 4, org_id: 1, full_name: "Rahmonova Nilufar", phone: "+998901234504", group: "5-B", card_number: "5B001", is_active: true},
    {id: 5, org_id: 1, full_name: "Toshmatov Sardor", phone: "+998901234505", group: "5-B", card_number: "5B002", is_active: true},
    // 6-A sinf
    {id: 6, org_id: 1, full_name: "Olimov Jasur", phone: "+998901234506", group: "6-A", card_number: "6A001", is_active: true},
    {id: 7, org_id: 1, full_name: "Umarova Dildora", phone: "+998901234507", group: "6-A", card_number: "6A002", is_active: true},
    // 7-A sinf
    {id: 8, org_id: 1, full_name: "Nazarov Timur", phone: "+998901234508", group: "7-A", card_number: "7A001", is_active: true},
    {id: 9, org_id: 1, full_name: "Sharipova Zarina", phone: "+998901234509", group: "7-A", card_number: "7A002", is_active: true},
    // 8-A sinf
    {id: 10, org_id: 1, full_name: "Mirzayev Otabek", phone: "+998901234510", group: "8-A", card_number: "8A001", is_active: true},
    {id: 11, org_id: 1, full_name: "Sultonova Feruza", phone: "+998901234511", group: "8-A", card_number: "8A002", is_active: true},
    // 9-A sinf
    {id: 12, org_id: 1, full_name: "Rashidov Eldor", phone: "+998901234512", group: "9-A", card_number: "9A001", is_active: true},
    {id: 13, org_id: 1, full_name: "Azizova Kamila", phone: "+998901234513", group: "9-A", card_number: "9A002", is_active: true},
    // 10-A sinf  
    {id: 14, org_id: 1, full_name: "Hamidov Javlon", phone: "+998901234514", group: "10-A", card_number: "10A001", is_active: true},
    {id: 15, org_id: 1, full_name: "Qodirova Shoira", phone: "+998901234515", group: "10-A", card_number: "10A002", is_active: true},
    // 11-A sinf
    {id: 16, org_id: 1, full_name: "Aliyev Sherzod", phone: "+998901234516", group: "11-A", card_number: "11A001", is_active: true},
    {id: 17, org_id: 1, full_name: "Mahmudova Gulnoza", phone: "+998901234517", group: "11-A", card_number: "11A002", is_active: true},
    // 11-B sinf
    {id: 18, org_id: 1, full_name: "Ismoilov Bobur", phone: "+998901234518", group: "11-B", card_number: "11B001", is_active: true},
    {id: 19, org_id: 1, full_name: "Nurmatova Dilfuza", phone: "+998901234519", group: "11-B", card_number: "11B002", is_active: true},
    {id: 20, org_id: 1, full_name: "Valijonov Akmal", phone: "+998901234520", group: "11-B", card_number: "11B003", is_active: true},
  ],

  // Kitoblar
  books: [
    // O'zbek adabiyoti
    {id: 1, org_id: 1, title: "O'tkan kunlar", authors: "Abdulla Qodiriy", isbn: "9789943234567", genre: "Roman", publisher: "Sharq", year: 2020, pages: 384, language: "O'zbek", description: "O'zbek klassik adabiyotining durdonasi"},
    {id: 2, org_id: 1, title: "Mehrobdan chayon", authors: "Abdulla Qodiriy", isbn: "9789943234568", genre: "Roman", publisher: "Sharq", year: 2019, pages: 352, language: "O'zbek", description: "Tarixiy roman"},
    {id: 3, org_id: 1, title: "Sarob", authors: "Abdulla Qahhor", isbn: "9789943234569", genre: "Hikoya", publisher: "O'zbekiston", year: 2021, pages: 256, language: "O'zbek", description: "Hayotiy hikoyalar to'plami"},
    {id: 4, org_id: 1, title: "Kecha va kunduz", authors: "Cho'lpon", isbn: "9789943234570", genre: "She'rlar", publisher: "Sharq", year: 2020, pages: 192, language: "O'zbek", description: "She'rlar to'plami"},
    {id: 5, org_id: 1, title: "Ikki eshik orasi", authors: "O'tkir Hoshimov", isbn: "9789943234571", genre: "Qissa", publisher: "Sharq", year: 2022, pages: 128, language: "O'zbek", description: "Zamonaviy qissa"},
    
    // Rus klassiklari
    {id: 6, org_id: 1, title: "Война и мир", authors: "Лев Толстой", isbn: "9785170123456", genre: "Roman", publisher: "AST", year: 2020, pages: 1300, language: "Rus", description: "Dunyo adabiyotining eng buyuk asarlaridan biri"},
    {id: 7, org_id: 1, title: "Преступление и наказание", authors: "Федор Достоевский", isbn: "9785170123457", genre: "Roman", publisher: "AST", year: 2019, pages: 592, language: "Rus", description: "Falsafiy-psixologik roman"},
    {id: 8, org_id: 1, title: "Евгений Онегин", authors: "Александр Пушкин", isbn: "9785170123458", genre: "She'riy roman", publisher: "Eksmo", year: 2021, pages: 224, language: "Rus", description: "Rus adabiyotining bosh asari"},
    {id: 9, org_id: 1, title: "Мастер и Маргарита", authors: "Михаил Булгаков", isbn: "9785170123459", genre: "Roman", publisher: "AST", year: 2020, pages: 480, language: "Rus", description: "Mistik roman"},
    {id: 10, org_id: 1, title: "Анна Каренина", authors: "Лев Толстой", isbn: "9785170123460", genre: "Roman", publisher: "Eksmo", year: 2019, pages: 864, language: "Rus", description: "Sevgi va oila haqida"},

    // Ingliz adabiyoti
    {id: 11, org_id: 1, title: "Harry Potter and the Philosopher's Stone", authors: "J.K. Rowling", isbn: "9780747532699", genre: "Fantasy", publisher: "Bloomsbury", year: 2014, pages: 223, language: "Ingliz", description: "Sehrgarlik haqida"},
    {id: 12, org_id: 1, title: "To Kill a Mockingbird", authors: "Harper Lee", isbn: "9780061120084", genre: "Drama", publisher: "HarperCollins", year: 2006, pages: 324, language: "Ingliz", description: "Adolat haqida"},
    {id: 13, org_id: 1, title: "1984", authors: "George Orwell", isbn: "9780452284234", genre: "Dystopiya", publisher: "Signet", year: 1961, pages: 328, language: "Ingliz", description: "Totalitar jamiyat haqida"},
    {id: 14, org_id: 1, title: "The Great Gatsby", authors: "F. Scott Fitzgerald", isbn: "9780743273565", genre: "Roman", publisher: "Scribner", year: 2004, pages: 180, language: "Ingliz", description: "Amerika orzusi haqida"},
    {id: 15, org_id: 1, title: "Pride and Prejudice", authors: "Jane Austen", isbn: "9780141439518", genre: "Roman", publisher: "Penguin", year: 2003, pages: 480, language: "Ingliz", description: "Muhabbat va mag'rurlik"},

    // Ilmiy-ommabop
    {id: 16, org_id: 1, title: "Fizika asoslari", authors: "Ahmedov A.", isbn: "9789943234572", genre: "Darslik", publisher: "O'qituvchi", year: 2023, pages: 256, language: "O'zbek", description: "9-sinf fizika darsligi"},
    {id: 17, org_id: 1, title: "Matematika", authors: "Rahimov R.", isbn: "9789943234573", genre: "Darslik", publisher: "O'qituvchi", year: 2023, pages: 304, language: "O'zbek", description: "10-sinf algebra va geometriya"},
    {id: 18, org_id: 1, title: "Kimyo", authors: "Qodirov Q.", isbn: "9789943234574", genre: "Darslik", publisher: "O'qituvchi", year: 2023, pages: 224, language: "O'zbek", description: "8-sinf kimyo darsligi"},
    {id: 19, org_id: 1, title: "Biologiya", authors: "Usmonov U.", isbn: "9789943234575", genre: "Darslik", publisher: "O'qituvchi", year: 2023, pages: 192, language: "O'zbek", description: "7-sinf biologiya"},
    {id: 20, org_id: 1, title: "Jahon tarixi", authors: "Murodov M.", isbn: "9789943234576", genre: "Darslik", publisher: "O'qituvchi", year: 2023, pages: 272, language: "O'zbek", description: "11-sinf tarix"},
  ],

  // Kitob nusxalari (bir kitobdan bir necha nusxa)
  copies: [
    // O'tkan kunlar - 3 nusxa
    {id: 1, org_id: 1, book_id: 1, barcode: "OTK001", status: "loaned", created_at: "2024-01-10"},
    {id: 2, org_id: 1, book_id: 1, barcode: "OTK002", status: "available", created_at: "2024-01-10"},
    {id: 3, org_id: 1, book_id: 1, barcode: "OTK003", status: "available", created_at: "2024-01-10"},
    
    // Mehrobdan chayon - 2 nusxa
    {id: 4, org_id: 1, book_id: 2, barcode: "MEH001", status: "available", created_at: "2024-01-10"},
    {id: 5, org_id: 1, book_id: 2, barcode: "MEH002", status: "loaned", created_at: "2024-01-10"},
    
    // Sarob - 2 nusxa
    {id: 6, org_id: 1, book_id: 3, barcode: "SAR001", status: "loaned", created_at: "2024-01-10"},
    {id: 7, org_id: 1, book_id: 3, barcode: "SAR002", status: "available", created_at: "2024-01-10"},

    // Война и мир - 3 nusxa
    {id: 8, org_id: 1, book_id: 6, barcode: "VOY001", status: "loaned", created_at: "2024-01-10"},
    {id: 9, org_id: 1, book_id: 6, barcode: "VOY002", status: "available", created_at: "2024-01-10"},
    {id: 10, org_id: 1, book_id: 6, barcode: "VOY003", status: "loaned", created_at: "2024-01-10"},

    // Harry Potter - 5 nusxa
    {id: 11, org_id: 1, book_id: 11, barcode: "HP001", status: "loaned", created_at: "2024-01-10"},
    {id: 12, org_id: 1, book_id: 11, barcode: "HP002", status: "loaned", created_at: "2024-01-10"},
    {id: 13, org_id: 1, book_id: 11, barcode: "HP003", status: "available", created_at: "2024-01-10"},
    {id: 14, org_id: 1, book_id: 11, barcode: "HP004", status: "available", created_at: "2024-01-10"},
    {id: 15, org_id: 1, book_id: 11, barcode: "HP005", status: "loaned", created_at: "2024-01-10"},

    // Fizika - 10 nusxa (darslik)
    {id: 16, org_id: 1, book_id: 16, barcode: "FIZ001", status: "loaned", created_at: "2024-01-10"},
    {id: 17, org_id: 1, book_id: 16, barcode: "FIZ002", status: "loaned", created_at: "2024-01-10"},
    {id: 18, org_id: 1, book_id: 16, barcode: "FIZ003", status: "available", created_at: "2024-01-10"},
    {id: 19, org_id: 1, book_id: 16, barcode: "FIZ004", status: "available", created_at: "2024-01-10"},
    {id: 20, org_id: 1, book_id: 16, barcode: "FIZ005", status: "loaned", created_at: "2024-01-10"},
  ],

  // Qarzlar (loans)
  loans: [
    // Aktiv qarzlar
    {id: 1, org_id: 1, copy_id: 1, member_id: 1, issued_at: "2024-12-01T10:00:00", due_date: "2024-12-15", returned_at: null, issued_by_id: 2},
    {id: 2, org_id: 1, copy_id: 5, member_id: 2, issued_at: "2024-12-05T11:00:00", due_date: "2024-12-19", returned_at: null, issued_by_id: 2},
    {id: 3, org_id: 1, copy_id: 6, member_id: 3, issued_at: "2024-12-10T09:00:00", due_date: "2024-12-24", returned_at: null, issued_by_id: 2},
    {id: 4, org_id: 1, copy_id: 8, member_id: 6, issued_at: "2024-11-25T14:00:00", due_date: "2024-12-09", returned_at: null, issued_by_id: 2}, // kechikkan!
    {id: 5, org_id: 1, copy_id: 10, member_id: 8, issued_at: "2024-12-08T10:30:00", due_date: "2024-12-22", returned_at: null, issued_by_id: 2},
    {id: 6, org_id: 1, copy_id: 11, member_id: 10, issued_at: "2024-12-12T15:00:00", due_date: "2024-12-26", returned_at: null, issued_by_id: 2},
    {id: 7, org_id: 1, copy_id: 12, member_id: 12, issued_at: "2024-12-14T11:00:00", due_date: "2024-12-28", returned_at: null, issued_by_id: 2},
    {id: 8, org_id: 1, copy_id: 15, member_id: 14, issued_at: "2024-12-16T09:30:00", due_date: "2024-12-30", returned_at: null, issued_by_id: 2},
    {id: 9, org_id: 1, copy_id: 16, member_id: 16, issued_at: "2024-11-20T13:00:00", due_date: "2024-12-04", returned_at: null, issued_by_id: 2}, // kechikkan!
    {id: 10, org_id: 1, copy_id: 17, member_id: 18, issued_at: "2024-12-17T10:00:00", due_date: "2024-12-31", returned_at: null, issued_by_id: 2},
  ],

  // Sozlamalar
  settings: {
    1: {org_id: 1, loan_days: 14, max_loans: 3, fine_type: "points", fine_per_day: 500, points1: 1, points2: 2, points3: 3, points_tier1_days: 3, points_tier2_days: 7}
  }
};

// ============ MOCK API ============

const MOCK_API = {
  currentUser: null,
  token: null,

  // Login
  login(username, password) {
    const user = MOCK_DATA.users.find(u => u.username === username && u.password === password);
    if (!user) throw new Error("Login yoki parol noto'g'ri");
    if (user.locked_until && new Date(user.locked_until) > new Date()) {
      const mins = Math.ceil((new Date(user.locked_until) - new Date()) / 60000);
      throw new Error(`Akkaunt vaqtincha bloklangan. ${mins} daqiqadan keyin urinib ko'ring`);
    }
    
    const org = MOCK_DATA.orgs.find(o => o.id === user.org_id);
    this.token = 'mock_token_' + Date.now();
    this.currentUser = {
      ...user,
      org: org ? {id: org.id, name: org.name} : null,
      roles: user.is_org_admin ? ['admin'] : user.is_librarian ? ['librarian'] : []
    };
    return {token: this.token, user: this.currentUser};
  },

  // Dashboard stats
  dashboard() {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    const today = new Date().toISOString().split('T')[0];
    const loans = MOCK_DATA.loans.filter(l => l.org_id === this.currentUser.org_id);
    
    return {
      issued_today: loans.filter(l => l.issued_at.startsWith(today)).length,
      returned_today: loans.filter(l => l.returned_at && l.returned_at.startsWith(today)).length,
      open: loans.filter(l => !l.returned_at).length,
      overdue: loans.filter(l => !l.returned_at && l.due_date < today).length,
    };
  },

  // Check member for lending
  checkMember(card) {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    const member = MOCK_DATA.members.find(m => m.card_number === card && m.org_id === this.currentUser.org_id);
    if (!member) throw new Error("Bunday karta topilmadi");
    if (!member.is_active) throw new Error("O'quvchi faol emas");

    const openLoans = MOCK_DATA.loans.filter(l => l.member_id === member.id && !l.returned_at);
    const settings = MOCK_DATA.settings[this.currentUser.org_id];
    const canBorrow = openLoans.length < settings.max_loans;
    const today = new Date().toISOString().split('T')[0];

    return {
      member,
      can_borrow: canBorrow,
      max_loans: settings.max_loans,
      message: canBorrow ? '' : `Maksimal ${settings.max_loans} ta kitob olish mumkin`,
      open_loans: openLoans.map(l => {
        const copy = MOCK_DATA.copies.find(c => c.id === l.copy_id);
        const book = MOCK_DATA.books.find(b => b.id === copy.book_id);
        const daysLeft = Math.floor((new Date(l.due_date) - new Date(today)) / 86400000);
        return {
          book_title: book.title,
          barcode: copy.barcode,
          due_date: l.due_date,
          days_left: daysLeft
        };
      })
    };
  },

  // Lend book
  lend(card, barcode) {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    
    const member = MOCK_DATA.members.find(m => m.card_number === card && m.org_id === this.currentUser.org_id);
    if (!member) throw new Error("O'quvchi topilmadi");

    const copy = MOCK_DATA.copies.find(c => c.barcode === barcode && c.org_id === this.currentUser.org_id);
    if (!copy) throw new Error("Nusxa topilmadi");
    if (copy.status !== 'available') throw new Error("Bu nusxa mavjud emas (allaqachon berilgan)");

    const openLoans = MOCK_DATA.loans.filter(l => l.member_id === member.id && !l.returned_at);
    const settings = MOCK_DATA.settings[this.currentUser.org_id];
    if (openLoans.length >= settings.max_loans) throw new Error(`Maksimal ${settings.max_loans} ta kitob`);

    // Yozish
    copy.status = 'loaned';
    const dueDate = new Date();
    dueDate.setDate(dueDate.getDate() + settings.loan_days);
    
    const newLoan = {
      id: Math.max(...MOCK_DATA.loans.map(l => l.id), 0) + 1,
      org_id: this.currentUser.org_id,
      copy_id: copy.id,
      member_id: member.id,
      issued_at: new Date().toISOString(),
      due_date: dueDate.toISOString().split('T')[0],
      returned_at: null,
      issued_by_id: this.currentUser.id
    };
    MOCK_DATA.loans.push(newLoan);

    const book = MOCK_DATA.books.find(b => b.id === copy.book_id);
    return {message: `"${book.title}" berildi. Muddati: ${newLoan.due_date}`};
  },

  // Get members
  getMembers(group) {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    let members = MOCK_DATA.members.filter(m => m.org_id === this.currentUser.org_id);
    if (group) members = members.filter(m => m.group === group);
    return members;
  },

  // Get books
  getBooks(search) {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    let books = MOCK_DATA.books.filter(b => b.org_id === this.currentUser.org_id);
    if (search) {
      const s = search.toLowerCase();
      books = books.filter(b => 
        b.title.toLowerCase().includes(s) || 
        b.authors.toLowerCase().includes(s) ||
        b.isbn.includes(s)
      );
    }
    
    // Add copy counts
    return books.map(b => {
      const copies = MOCK_DATA.copies.filter(c => c.book_id === b.id);
      const available = copies.filter(c => c.status === 'available').length;
      return {...b, total_copies: copies.length, available_copies: available};
    });
  },

  // Get staff (xodimlar)
  getStaff() {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    return MOCK_DATA.users.filter(u => u.org_id === this.currentUser.org_id);
  },

  // Create staff
  createStaff(data) {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    if (!this.currentUser.is_org_admin) throw new Error("Ruxsat yo'q");
    
    const tempPassword = 'temp' + Math.random().toString(36).slice(2, 10);
    const newUser = {
      id: Math.max(...MOCK_DATA.users.map(u => u.id), 0) + 1,
      username: data.username,
      password: tempPassword,
      full_name: data.full_name,
      org_id: this.currentUser.org_id,
      is_org_admin: data.is_org_admin || false,
      is_librarian: data.is_librarian || false,
      roles: data.is_org_admin ? ['admin'] : data.is_librarian ? ['librarian'] : [],
      must_change_password: true,
      failed_logins: 0,
      locked_until: null
    };
    MOCK_DATA.users.push(newUser);
    return {user: newUser, temp_password: tempPassword};
  },

  // Get open loans
  getLoans(state = 'open') {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    let loans = MOCK_DATA.loans.filter(l => l.org_id === this.currentUser.org_id);
    
    if (state === 'open') loans = loans.filter(l => !l.returned_at);
    else if (state === 'returned') loans = loans.filter(l => l.returned_at);
    
    const today = new Date().toISOString().split('T')[0];
    
    return loans.map(l => {
      const copy = MOCK_DATA.copies.find(c => c.id === l.copy_id);
      const book = MOCK_DATA.books.find(b => b.id === copy.book_id);
      const member = MOCK_DATA.members.find(m => m.id === l.member_id);
      const daysLeft = Math.floor((new Date(l.due_date) - new Date(today)) / 86400000);
      
      return {
        id: l.id,
        book_title: book.title,
        book_authors: book.authors,
        member_name: member.full_name,
        member_card: member.card_number,
        barcode: copy.barcode,
        issued_at: l.issued_at,
        due_date: l.due_date,
        returned_at: l.returned_at,
        days_left: daysLeft,
        is_overdue: !l.returned_at && l.due_date < today
      };
    });
  },

  // Return book
  returnBook(barcode) {
    if (!this.currentUser) throw new Error("Avtorizatsiya kerak");
    
    const copy = MOCK_DATA.copies.find(c => c.barcode === barcode && c.org_id === this.currentUser.org_id);
    if (!copy) throw new Error("Nusxa topilmadi");
    
    const loan = MOCK_DATA.loans.find(l => l.copy_id === copy.id && !l.returned_at);
    if (!loan) throw new Error("Bu kitob berilmagan (zaten kutubxonada)");

    // Qaytarish
    copy.status = 'available';
    loan.returned_at = new Date().toISOString();
    loan.returned_by_id = this.currentUser.id;

    const book = MOCK_DATA.books.find(b => b.id === copy.book_id);
    const member = MOCK_DATA.members.find(m => m.id === loan.member_id);
    
    return {message: `"${book.title}" qaytarildi (${member.full_name})`};
  }
};

// ============ OVERRIDE FETCH ============

const originalFetch = window.fetch;
window.fetch = function(url, options = {}) {
  // Faqat /api/ so'rovlarni mock qilamiz
  if (!url.includes('/api/')) {
    return originalFetch(url, options);
  }

  return new Promise((resolve) => {
    setTimeout(() => { // Simulate network delay
      try {
        const path = url.replace(/^.*\/api\//, '');
        const method = options.method || 'GET';
        let result;

        // Parse body
        let body = null;
        if (options.body && typeof options.body === 'string') {
          body = JSON.parse(options.body);
        }

        // Route requests
        if (path === 'auth/login' && method === 'POST') {
          result = MOCK_API.login(body.username, body.password);
        } else if (path === 'dashboard') {
          result = MOCK_API.dashboard();
        } else if (path.startsWith('loans/check')) {
          const params = new URLSearchParams(path.split('?')[1]);
          result = MOCK_API.checkMember(params.get('card'));
        } else if (path === 'loans/lend' && method === 'POST') {
          result = MOCK_API.lend(body.card, body.barcode);
        } else if (path === 'members') {
          result = MOCK_API.getMembers();
        } else if (path === 'books') {
          result = MOCK_API.getBooks();
        } else if (path === 'loans') {
          result = MOCK_API.getLoans();
        } else if (path === 'loans/return' && method === 'POST') {
          result = MOCK_API.returnBook(body.barcode);
        } else if (path === 'staff') {
          result = MOCK_API.getStaff();
        } else if (path === 'staff/create' && method === 'POST') {
          result = MOCK_API.createStaff(body);
        } else if (path === 'auth/logout' && method === 'POST') {
          MOCK_API.currentUser = null;
          MOCK_API.token = null;
          result = null;
        } else if (path.startsWith('books?')) {
          const params = new URLSearchParams(path.split('?')[1]);
          result = MOCK_API.getBooks(params.get('search'));
        } else if (path.startsWith('members?')) {
          const params = new URLSearchParams(path.split('?')[1]);
          result = MOCK_API.getMembers(params.get('group'));
        } else if (path.startsWith('loans?')) {
          const params = new URLSearchParams(path.split('?')[1]);
          result = MOCK_API.getLoans(params.get('state'));
        } else {
          // Default: return empty array
          result = [];
        }

        resolve({
          ok: true,
          status: 200,
          headers: new Headers({'content-type': 'application/json'}),
          json: async () => result
        });
      } catch (error) {
        resolve({
          ok: false,
          status: 400,
          headers: new Headers({'content-type': 'application/json'}),
          json: async () => ({detail: error.message})
        });
      }
    }, 100 + Math.random() * 200); // 100-300ms delay
  });
};

console.log('✅ SmartLibrary Demo Mock Backend loaded');
console.log('📚 Demo credentials:');
console.log('   Admin: admin / admin123');
console.log('   Kutubxonachi: demo.kutubxonachi / demo123');
