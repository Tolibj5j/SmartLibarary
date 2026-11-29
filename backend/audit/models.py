from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """FR-15 / NFR-07: kim, qachon, nima qildi.

    org bo'sh bo'lsa — platforma darajasidagi amal (super-admin).
    details ichiga o'quvchining shaxsiy ma'lumoti yozilmaydi, faqat ID va nomlar.
    """

    org = models.ForeignKey("orgs.Organization", on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    actor_name = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=40, db_index=True)
    summary = models.CharField(max_length=300)
    platform_visible = models.BooleanField(
        default=False, help_text="Super-admin jurnalida ko'rinadi (shaxsiy ma'lumotsiz)"
    )
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
