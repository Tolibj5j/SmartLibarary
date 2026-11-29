from django.conf import settings
from django.db import models
from django.utils import timezone


class Plan(models.TextChoices):
    BASIC = "basic", "Boshlang'ich"
    STANDARD = "standard", "Standart"
    PREMIUM = "premium", "Premium"


class OrgType(models.TextChoices):
    SCHOOL = "school", "Maktab"
    LYCEUM = "lyceum", "Litsey"
    COLLEGE = "college", "Kollej"
    UNIVERSITY = "university", "OTM"
    PRIVATE_SCHOOL = "private_school", "Xususiy maktab"
    OTHER = "other", "Boshqa"


class OrgStatus(models.TextChoices):
    TRIAL = "trial", "Sinov"
    ACTIVE = "active", "Faol"
    SUSPENDED = "suspended", "To'xtatilgan"


# Tarif imkoniyatlari (prototipdagi tariflar jadvali asosida)
PLAN_FEATURES = {
    Plan.BASIC: {"reviews": False, "miniapp": False, "export": False, "backup": False, "branches": False},
    Plan.STANDARD: {"reviews": True, "miniapp": True, "export": True, "backup": True, "branches": False},
    Plan.PREMIUM: {"reviews": True, "miniapp": True, "export": True, "backup": True, "branches": True},
}


class PlanLimit(models.Model):
    """Super-admin tahrirlaydigan tarif limitlari. Bo'sh = cheklanmagan."""

    plan = models.CharField(max_length=16, choices=Plan.choices, unique=True)
    max_members = models.PositiveIntegerField(null=True, blank=True)
    max_copies = models.PositiveIntegerField(null=True, blank=True)
    price = models.PositiveIntegerField(null=True, blank=True, help_text="So'm/yil, namunaviy")

    def __str__(self):
        return self.get_plan_display()

    @classmethod
    def for_plan(cls, plan):
        defaults = {Plan.BASIC: {"max_members": 500, "max_copies": 5000}}.get(plan, {})
        obj, _ = cls.objects.get_or_create(plan=plan, defaults=defaults)
        return obj


class Organization(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=16, unique=True)
    type = models.CharField(max_length=20, choices=OrgType.choices)
    region = models.CharField(max_length=60)
    district = models.CharField(max_length=60)
    phone = models.CharField(max_length=32, blank=True)
    plan = models.CharField(max_length=16, choices=Plan.choices, default=Plan.STANDARD)
    expires_at = models.DateField()
    status = models.CharField(max_length=16, choices=OrgStatus.choices, default=OrgStatus.TRIAL)
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_expired(self):
        return self.expires_at < timezone.localdate()

    @property
    def can_work(self):
        return self.status != OrgStatus.SUSPENDED and not self.is_expired

    def feature(self, name):
        return PLAN_FEATURES[self.plan][name]

    def get_settings(self):
        obj, _ = OrgSettings.objects.get_or_create(org=self)
        return obj


class FineType(models.TextChoices):
    NONE = "none", "Yo'q"
    POINTS = "points", "Ball"
    MONEY = "money", "Pul"
    BOTH = "both", "Ball va pul"


class OrgSettings(models.Model):
    org = models.OneToOneField(Organization, on_delete=models.CASCADE, related_name="settings")
    loan_days = models.PositiveSmallIntegerField(default=14)
    max_loans = models.PositiveSmallIntegerField(default=3)
    fine_type = models.CharField(max_length=8, choices=FineType.choices, default=FineType.POINTS)
    fine_per_day = models.PositiveIntegerField(default=500, help_text="Pul jarimasi, so'm/kun")
    # Ball qoidasi: 1..tier1 kun -> points1, tier1+1..tier2 -> points2, undan ko'p -> points3
    points_tier1_days = models.PositiveSmallIntegerField(default=3)
    points_tier2_days = models.PositiveSmallIntegerField(default=7)
    points1 = models.PositiveSmallIntegerField(default=1)
    points2 = models.PositiveSmallIntegerField(default=2)
    points3 = models.PositiveSmallIntegerField(default=3)
    reminder_days_before = models.PositiveSmallIntegerField(default=2)
    hold_days = models.PositiveSmallIntegerField(default=3, help_text="Band qilingan kitob necha kun kutib turadi")

    def points_for(self, days_late):
        if days_late <= 0:
            return 0
        if days_late <= self.points_tier1_days:
            return self.points1
        if days_late <= self.points_tier2_days:
            return self.points2
        return self.points3

    def money_for(self, days_late):
        return max(days_late, 0) * self.fine_per_day


class TicketStatus(models.TextChoices):
    OPEN = "open", "Ochiq"
    ANSWERED = "answered", "Javob berilgan"
    CLOSED = "closed", "Yopilgan"


class Ticket(models.Model):
    """FR-16: admin va super-admin o'rtasidagi murojaat."""

    org = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="tickets")
    subject = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=TicketStatus.choices, default=TicketStatus.OPEN)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    from_platform = models.BooleanField(default=False)
    text = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class PlatformPayment(models.Model):
    """Super-admin qayd etadigan obuna to'lovi."""

    org = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="payments")
    amount = models.PositiveIntegerField()
    period_note = models.CharField(max_length=100, blank=True)
    paid_at = models.DateField(default=timezone.localdate)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_at", "-id"]
