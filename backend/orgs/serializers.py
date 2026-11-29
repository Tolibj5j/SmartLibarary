import re

from rest_framework import serializers

from accounts.serializers import validate_login

from .models import Organization, OrgSettings, OrgType, Plan, PlanLimit, PlatformPayment, Ticket, TicketMessage

CODE_RE = re.compile(r"^[A-Z0-9]{2,16}$")


def check_school_plan(org_type, plan):
    if org_type == OrgType.SCHOOL and plan != Plan.STANDARD:
        raise serializers.ValidationError("Davlat maktabi uchun tarif faqat Standart")


class OrganizationSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    plan_label = serializers.CharField(source="get_plan_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    days_left = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = ["id", "name", "code", "type", "type_label", "region", "district", "phone", "plan", "plan_label",
                  "expires_at", "days_left", "status", "status_label", "created_at", "last_activity_at"]
        read_only_fields = ["status", "created_at", "last_activity_at"]
        extra_kwargs = {"code": {"validators": []}}  # tekshiruv validate_code'da (o'zbekcha xabar)

    def get_days_left(self, o):
        from django.utils import timezone

        return (o.expires_at - timezone.localdate()).days

    def validate_code(self, v):
        v = v.strip().upper()
        if not CODE_RE.match(v):
            raise serializers.ValidationError("Kod 2-16 ta lotin harfi yoki raqam bo'lsin")
        qs = Organization.objects.filter(code=v)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"«{v}» kodi band, boshqa kod tanlang")
        return v

    def validate(self, attrs):
        t = attrs.get("type", getattr(self.instance, "type", None))
        p = attrs.get("plan", getattr(self.instance, "plan", None))
        check_school_plan(t, p)
        return attrs


class OrganizationCreateSerializer(OrganizationSerializer):
    admin_full_name = serializers.CharField(write_only=True, max_length=150)
    admin_username = serializers.CharField(write_only=True, validators=[validate_login])

    class Meta(OrganizationSerializer.Meta):
        fields = OrganizationSerializer.Meta.fields + ["admin_full_name", "admin_username"]


class OrgSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrgSettings
        exclude = ["id", "org"]

    def validate(self, attrs):
        t1 = attrs.get("points_tier1_days", getattr(self.instance, "points_tier1_days", 3))
        t2 = attrs.get("points_tier2_days", getattr(self.instance, "points_tier2_days", 7))
        if not (1 <= t1 < t2):
            raise serializers.ValidationError("Ball chegaralari: 1-chegara 2-chegaradan kichik bo'lsin")
        days = attrs.get("loan_days", getattr(self.instance, "loan_days", 14))
        if not 1 <= days <= 365:
            raise serializers.ValidationError("Berish muddati 1-365 kun")
        limit = attrs.get("max_loans", getattr(self.instance, "max_loans", 3))
        if not 1 <= limit <= 50:
            raise serializers.ValidationError("Kitob limiti 1-50")
        return attrs


class PlanLimitSerializer(serializers.ModelSerializer):
    plan_label = serializers.CharField(source="get_plan_display", read_only=True)
    org_count = serializers.SerializerMethodField()

    class Meta:
        model = PlanLimit
        fields = ["plan", "plan_label", "max_members", "max_copies", "price", "org_count"]
        read_only_fields = ["plan"]

    def get_org_count(self, p):
        return Organization.objects.filter(plan=p.plan).count()


class PaymentSerializer(serializers.ModelSerializer):
    org_name = serializers.CharField(source="org.name", read_only=True)

    class Meta:
        model = PlatformPayment
        fields = ["id", "org", "org_name", "amount", "period_note", "paid_at", "created_at"]


class TicketMessageSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = TicketMessage
        fields = ["id", "text", "from_platform", "author_name", "created_at"]

    def get_author_name(self, m):
        return "Platforma" if m.from_platform else (str(m.author) if m.author else "")


class TicketSerializer(serializers.ModelSerializer):
    org_name = serializers.CharField(source="org.name", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    messages = TicketMessageSerializer(many=True, read_only=True)
    text = serializers.CharField(write_only=True, max_length=4000)

    class Meta:
        model = Ticket
        fields = ["id", "org_name", "subject", "status", "status_label", "created_at", "updated_at", "messages",
                  "text"]
        read_only_fields = ["status"]
