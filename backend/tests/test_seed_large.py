from io import StringIO

from django.core.management import call_command

from library.models import Loan, Member
from orgs.models import Organization

from .base import Base


class SeedLargeTests(Base):
    def test_seed_is_consistent_and_idempotent(self):
        call_command("seed_large", password="Demo-parol-2026", only="ZUKKO,GAT", stdout=StringIO())
        self.assertEqual(set(Organization.objects.filter(code__in=["ZUKKO", "GAT"]).values_list("code", flat=True)),
                         {"ZUKKO", "GAT"})
        n = Member.objects.filter(org__code="ZUKKO").count()
        self.assertTrue(100 <= n <= 500)
        self.assertGreater(Loan.objects.filter(org__code="GAT").count(), 100)
        out = StringIO()
        call_command("seed_large", password="Demo-parol-2026", only="ZUKKO", stdout=out)
        self.assertIn("o'tkazib yuborildi", out.getvalue())
        # check_data xato topsa CommandError ko'taradi
        call_command("check_data", password="Demo-parol-2026", only="ZUKKO,GAT", stdout=StringIO())
