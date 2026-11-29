import re

from django.conf import settings
from rest_framework import serializers

from .models import User

LOGIN_RE = re.compile(r"^[a-z0-9._-]{3,40}$")


def validate_login(value):
    value = value.strip().lower()
    if not LOGIN_RE.match(value):
        raise serializers.ValidationError("Login 3-40 belgi: kichik lotin harflari, raqam, nuqta, chiziqcha")
    if User.objects.filter(username=value).exists():
        raise serializers.ValidationError(f"«{value}» logini band, boshqa login tanlang")
    return value


class MeSerializer(serializers.ModelSerializer):
    org = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "roles", "must_change_password", "org"]

    def get_org(self, u):
        if not u.org_id:
            return None
        o = u.org
        return {
            "id": o.id,
            "name": o.name,
            "code": o.code,
            "plan": o.plan,
            "plan_label": o.get_plan_display(),
            "expires_at": o.expires_at,
            "features": {k: o.feature(k) for k in ("reviews", "miniapp", "export", "backup")},
            "bot_username": settings.TELEGRAM_BOT_USERNAME,
        }


class StaffSerializer(serializers.ModelSerializer):
    username = serializers.CharField(validators=[validate_login])

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "phone", "is_org_admin", "is_librarian", "is_active",
                  "must_change_password", "last_login"]
        read_only_fields = ["must_change_password", "last_login"]

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields["username"] = serializers.CharField(read_only=True)
        return fields

    def validate(self, attrs):
        admin = attrs.get("is_org_admin", getattr(self.instance, "is_org_admin", False))
        lib = attrs.get("is_librarian", getattr(self.instance, "is_librarian", False))
        if not (admin or lib):
            raise serializers.ValidationError("Kamida bitta rol tanlang: admin yoki kutubxonachi")
        if not attrs.get("full_name", getattr(self.instance, "full_name", "")).strip():
            raise serializers.ValidationError("Ism kiriting")
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField()
    new_password = serializers.CharField(min_length=8)
