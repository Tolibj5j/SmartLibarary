from django.core.management.base import BaseCommand

from library import jobs


class Command(BaseCommand):
    help = "Qaytarish muddati eslatmalarini yuboradi va band qilish muddatini tekshiradi (bir marta)"

    def handle(self, *args, **opts):
        r = jobs.daily()
        self.stdout.write(f"Eslatmalar: {r['reminders']}, muddati o'tgan band qilishlar: {r['expired_holds']}")
