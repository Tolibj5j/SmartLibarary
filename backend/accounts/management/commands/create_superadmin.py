from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from audit.services import log


class Command(BaseCommand):
    help = "Birinchi super-adminni yaratadi va vaqtinchalik parolni bir marta chiqaradi"

    def add_arguments(self, parser):
        parser.add_argument("--username", default="owner")
        parser.add_argument("--full-name", default="Asosiy super-admin")

    def handle(self, *args, username, full_name, **opts):
        username = username.strip().lower()
        if User.objects.filter(username=username).exists():
            raise CommandError(f"«{username}» logini band")
        u = User(username=username, full_name=full_name, is_platform_admin=True)
        pwd = u.set_temp_password()
        u.save()
        log(None, "sa.created", f"Super-admin yaratildi (CLI): {username}", platform=True)
        self.stdout.write(f"Login: {username}\nVaqtinchalik parol: {pwd}\nBirinchi kirishda parolni almashtiring.")
