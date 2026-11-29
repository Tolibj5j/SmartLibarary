from django.core.management.base import BaseCommand

from library import jobs


class Command(BaseCommand):
    help = "Bazaning zaxira nusxasini oladi va eskilarini o'chiradi"

    def handle(self, *args, **opts):
        self.stdout.write(f"Saqlandi: {jobs.backup()}")
