"""Sinov uchun uydirma ma'lumotlar (prototipdagi kabi). Haqiqiy ma'lumot emas."""
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from library import services
from library.models import Book, Loan, Review, ReviewStatus
from orgs.models import Organization, OrgStatus, OrgType, Plan

BOOKS = [
    ("O'tkan kunlar", "Abdulla Qodiriy", "Roman", 3),
    ("Mehrobdan chayon", "Abdulla Qodiriy", "Roman", 2),
    ("Alpomish", "Xalq dostoni", "Doston", 2),
    ("Fizika 9", "Darslik", "Darslik", 5),
    ("Sariq devni minib", "Xudoyberdi To'xtaboyev", "Bolalar", 1),
    ("Ikki eshik orasi", "O'tkir Hoshimov", "Roman", 2),
]
MEMBERS = [("Dilnoza Aliyeva", "9-A"), ("Bobur Toshpo'latov", "9-B"), ("Aziza Rahimova", "10-A"),
           ("Jasur Mamatov", "11-A")]


class Command(BaseCommand):
    help = "Demo muassasa, xodimlar, kitoblar va o'quvchilar yaratadi"

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Demo xodimlar paroli (kamida 8 belgi)")

    @transaction.atomic
    def handle(self, *args, password, **opts):
        if len(password) < 8:
            raise CommandError("Parol kamida 8 belgi")
        if Organization.objects.filter(code="DEMO").exists():
            raise CommandError("Demo muassasa allaqachon bor")
        today = timezone.localdate()
        org = Organization.objects.create(name="Demo maktab", code="DEMO", type=OrgType.SCHOOL,
                                          region="Toshkent sh.", district="Olmazor", plan=Plan.STANDARD,
                                          expires_at=today + timedelta(days=365), status=OrgStatus.ACTIVE)
        org.get_settings()
        users = {}
        for login, name, admin, lib, sa in [("demo.owner", "Demo super-admin", False, False, True),
                                             ("demo.admin", "Malika Karimova", True, False, False),
                                             ("demo.kutubxonachi", "Sherzod Nazarov", False, True, False)]:
            u = User(username=login, full_name=name, org=None if sa else org, is_org_admin=admin, is_librarian=lib,
                     is_platform_admin=sa, must_change_password=False)
            u.set_password(password)
            u.save()
            users[login] = u
        lib = users["demo.kutubxonachi"]
        books = []
        for title, author, genre, n in BOOKS:
            b = Book.objects.create(org=org, title=title, authors=author, genre=genre)
            services.add_copies(lib, b, count=n)
            books.append(b)
        members = [services.register_member(lib, n, group=g) for n, g in MEMBERS]
        # Bitta muddati o'tgan va bitta oddiy berish
        for m, b, days_ago in [(members[1], books[1], 20), (members[2], books[3], 3)]:
            loan = services.lend(lib, m.card_number, b.copies.first().barcode)
            Loan.objects.filter(pk=loan.pk).update(issued_at=timezone.now() - timedelta(days=days_ago),
                                                   due_date=today - timedelta(days=days_ago - 14))
        # Qaytarilgan kitob va tasdiqlangan sharh
        loan = services.lend(lib, members[0].card_number, books[0].copies.first().barcode)
        services.return_copy(lib, loan.copy.barcode)
        Review.objects.create(org=org, book=books[0], member=members[0], loan=loan, scores=[5, 4, 5, 5, 5],
                              text="Til boy, voqealar qiziq.", status=ReviewStatus.APPROVED)
        self.stdout.write("Demo tayyor. Loginlar: demo.owner (super-admin), demo.admin, demo.kutubxonachi")
        self.stdout.write("Kartalar: " + ", ".join(f"{m.full_name} #{m.card_number} (bot kodi {m.link_code})"
                                                   for m in members))
