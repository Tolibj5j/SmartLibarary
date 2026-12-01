"""ISBN Scanner Queue testlari (Mobil ilova → Desktop workflow)."""

from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from library.models import Book, ScannedBook, ScannedBookStatus
from library.services import fetch_isbn_data, scan_isbn, process_scan, reject_scan, get_scan_queue
from orgs.models import Organization


class ISBNScannerTest(TestCase):
    def setUp(self):
        self.org = Organization.objects.create(code="TST", name="Test Org", plan="free")
        self.librarian = User.objects.create_user(
            username="lib1", org=self.org, role="librarian", first_name="Ali", last_name="Valiyev"
        )
        self.mobile_user = User.objects.create_user(
            username="lib2", org=self.org, role="librarian", first_name="Vali", last_name="Aliyev"
        )

    @patch("library.services.requests.get")
    def test_fetch_isbn_data_google(self, mock_get):
        """Google Books API dan malumot olish."""
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "totalItems": 1,
            "items": [
                {
                    "volumeInfo": {
                        "title": "Test Book",
                        "authors": ["John Doe"],
                        "publisher": "Test Publisher",
                        "publishedDate": "2020",
                        "pageCount": 300,
                        "language": "en",
                        "description": "A test book",
                        "imageLinks": {"thumbnail": "https://example.com/cover.jpg"},
                        "categories": ["Fiction"],
                    }
                }
            ],
        }

        result = fetch_isbn_data("9781234567890")

        self.assertEqual(result["source"], "google")
        self.assertEqual(result["title"], "Test Book")
        self.assertEqual(result["authors"], "John Doe")
        self.assertEqual(result["pages"], 300)

    @patch("library.services.fetch_isbn_data")
    def test_scan_isbn_mobile(self, mock_fetch):
        """Mobil ilovadan ISBN skaner qilish."""
        mock_fetch.return_value = {
            "source": "google",
            "title": "Mobile Test Book",
            "authors": "Jane Smith",
            "publisher": "Mobile Publisher",
            "pages": 250,
        }

        scanned = scan_isbn(self.mobile_user, "978-5-17-123456-7")

        self.assertEqual(scanned.isbn, "9785171234567")  # Clean edilgan
        self.assertEqual(scanned.scanned_by, self.mobile_user)
        self.assertEqual(scanned.status, ScannedBookStatus.PENDING)
        self.assertEqual(scanned.google_data["title"], "Mobile Test Book")

    @patch("library.services.fetch_isbn_data")
    def test_process_scan_desktop(self, mock_fetch):
        """Desktop dan skaner qilingan ISBN ni qayta ishlash."""
        mock_fetch.return_value = {"title": "Desktop Book", "authors": "Desktop Author"}
        scanned = scan_isbn(self.mobile_user, "9780123456789")

        book_data = {
            "title": "Desktop Book (Edited)",
            "authors": "Desktop Author",
            "genre": "Fiction",
            "publisher": "Test Pub",
            "year": 2021,
            "pages": 400,
            "language": "en",
            "description": "Test description",
            "cover_url": "https://example.com/cover.jpg",
        }

        book, copies = process_scan(self.librarian, scanned.id, book_data, copies_count=3, shelf_code="A-1-1")

        # Book yaratilgan
        self.assertEqual(book.title, "Desktop Book (Edited)")
        self.assertEqual(book.isbn, "9780123456789")
        self.assertEqual(book.year, 2021)

        # Nusxalar yaratilgan
        self.assertEqual(len(copies), 3)
        self.assertEqual(copies[0].book, book)
        self.assertTrue(copies[0].barcode.startswith("TST"))

        # Scan holati o'zgargan
        scanned.refresh_from_db()
        self.assertEqual(scanned.status, ScannedBookStatus.COMPLETED)
        self.assertEqual(scanned.processed_by, self.librarian)
        self.assertIsNotNone(scanned.processed_at)
        self.assertEqual(scanned.created_book, book)

    @patch("library.services.fetch_isbn_data")
    def test_reject_scan(self, mock_fetch):
        """Desktop dan skaner qilingan ISBN ni bekor qilish."""
        mock_fetch.return_value = {"title": "Bad ISBN"}
        scanned = scan_isbn(self.mobile_user, "1234567890")

        reject_scan(self.librarian, scanned.id, "Noto'g'ri ISBN")

        scanned.refresh_from_db()
        self.assertEqual(scanned.status, ScannedBookStatus.REJECTED)
        self.assertEqual(scanned.reject_reason, "Noto'g'ri ISBN")
        self.assertEqual(scanned.processed_by, self.librarian)

    @patch("library.services.fetch_isbn_data")
    def test_get_scan_queue(self, mock_fetch):
        """Navbatni ko'rish (filter bo'yicha)."""
        mock_fetch.return_value = {"title": "Queue Test"}

        scan1 = scan_isbn(self.mobile_user, "1111111111111")
        scan2 = scan_isbn(self.mobile_user, "2222222222222")
        scan3 = scan_isbn(self.mobile_user, "3333333333333")

        reject_scan(self.librarian, scan3.id, "Test reject")

        # Hamma
        all_scans = get_scan_queue(self.org)
        self.assertEqual(all_scans.count(), 3)

        # Faqat pending
        pending = get_scan_queue(self.org, status=ScannedBookStatus.PENDING)
        self.assertEqual(pending.count(), 2)

        # Faqat rejected
        rejected = get_scan_queue(self.org, status=ScannedBookStatus.REJECTED)
        self.assertEqual(rejected.count(), 1)
        self.assertEqual(rejected.first().isbn, "3333333333333")

    @patch("library.services.fetch_isbn_data")
    def test_process_scan_already_completed(self, mock_fetch):
        """Completed scan ni qayta ishlash mumkin emas."""
        mock_fetch.return_value = {"title": "Completed Book"}
        scanned = scan_isbn(self.mobile_user, "9999999999999")

        # Birinchi marta saqlash
        process_scan(self.librarian, scanned.id, {"title": "First"}, copies_count=1)

        # Ikkinchi marta saqlash (xato)
        from config.exceptions import RuleError

        with self.assertRaises(RuleError):
            process_scan(self.librarian, scanned.id, {"title": "Second"}, copies_count=1)

    @patch("library.services.fetch_isbn_data")
    def test_scan_isbn_no_google_data(self, mock_fetch):
        """Google Books topilmasa ham navbatga qo'shadi."""
        mock_fetch.return_value = None  # Hech narsa topilmadi

        scanned = scan_isbn(self.mobile_user, "0000000000000")

        self.assertEqual(scanned.isbn, "0000000000000")
        self.assertIsNone(scanned.google_data)
        self.assertEqual(scanned.status, ScannedBookStatus.PENDING)
