import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

TEMP_PASSWORD_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def generate_temp_password(length=10):
    return "".join(secrets.choice(TEMP_PASSWORD_ALPHABET) for _ in range(length))


class User(AbstractUser):
    """Xodim akkaunti. O'quvchilar bu jadvalda emas (library.Member).

    Rollar bir-birini istisno qilmaydi: kichik muassasada bitta akkaunt
    ham admin, ham kutubxonachi bo'lishi mumkin.
    """

    org = models.ForeignKey(
        "orgs.Organization", on_delete=models.CASCADE, null=True, blank=True, related_name="staff"
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=32, blank=True)
    is_platform_admin = models.BooleanField(default=False, help_text="Super-admin")
    is_org_admin = models.BooleanField(default=False)
    is_librarian = models.BooleanField(default=False)
    must_change_password = models.BooleanField(default=True)
    failed_logins = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name or self.username

    @property
    def roles(self):
        r = []
        if self.is_platform_admin:
            r.append("super")
        if self.is_org_admin:
            r.append("admin")
        if self.is_librarian:
            r.append("librarian")
        return r

    def set_temp_password(self):
        pwd = generate_temp_password()
        self.set_password(pwd)
        self.must_change_password = True
        self.failed_logins = 0
        self.locked_until = None
        return pwd

    @property
    def is_locked(self):
        return bool(self.locked_until and self.locked_until > timezone.now())

    def register_failed_login(self):
        self.failed_logins += 1
        if self.failed_logins >= settings.LOGIN_MAX_ATTEMPTS:
            self.locked_until = timezone.now() + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
            self.failed_logins = 0
        self.save(update_fields=["failed_logins", "locked_until"])
