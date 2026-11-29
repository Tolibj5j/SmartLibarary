from datetime import timedelta

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import IsOrgAdmin, IsOrgStaff, IsPlatformAdmin
from accounts.serializers import validate_login
from audit.models import AuditLog
from audit.services import log
from config.exceptions import RuleError
from library.models import Copy, CopyStatus, Loan, Member

from .models import Organization, OrgStatus, OrgType, Plan, PlanLimit, PlatformPayment, Ticket, TicketMessage, \
    TicketStatus
from .serializers import (OrganizationCreateSerializer, OrganizationSerializer, OrgSettingsSerializer,
                          PaymentSerializer, PlanLimitSerializer, TicketSerializer)


def org_counts(org):
    """NFR-03: super-admin faqat umumiy sonlarni ko'radi."""
    month_start = timezone.localdate().replace(day=1)
    today = timezone.localdate()
    return {
        "members": Member.objects.filter(org=org, is_active=True).count(),
        "copies": Copy.objects.filter(org=org).exclude(status=CopyStatus.WRITTEN_OFF).count(),
        "titles": Copy.objects.filter(org=org).exclude(status=CopyStatus.WRITTEN_OFF)
        .values("book").distinct().count(),
        "librarians": User.objects.filter(org=org, is_librarian=True, is_active=True).count(),
        "loans_this_month": Loan.objects.filter(org=org, issued_at__date__gte=month_start).count(),
        "overdue": Loan.objects.filter(org=org, returned_at__isnull=True, due_date__lt=today).count(),
    }


class OrganizationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                          mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """FR-13, FR-14: super-admin muassasalarni boshqaradi."""

    permission_classes = [IsPlatformAdmin]
    queryset = Organization.objects.all()
    pagination_class = None

    def get_serializer_class(self):
        return OrganizationCreateSerializer if self.action == "create" else OrganizationSerializer

    def get_queryset(self):
        qs = Organization.objects.all()
        p = self.request.query_params
        for f in ("type", "region", "plan", "status"):
            if p.get(f):
                qs = qs.filter(**{f: p[f]})
        if p.get("q"):
            qs = qs.filter(Q(name__icontains=p["q"]) | Q(code__icontains=p["q"]))
        return qs

    def list(self, request, *args, **kwargs):
        data = OrganizationSerializer(self.get_queryset(), many=True).data
        members = dict(Member.objects.filter(is_active=True).values_list("org").annotate(c=Count("id")))
        copies = dict(Copy.objects.exclude(status=CopyStatus.WRITTEN_OFF).values_list("org").annotate(c=Count("id")))
        for row in data:
            row["members"] = members.get(row["id"], 0)
            row["copies"] = copies.get(row["id"], 0)
        return Response(data)

    def retrieve(self, request, *args, **kwargs):
        org = self.get_object()
        data = OrganizationSerializer(org).data
        data["stats"] = org_counts(org)
        data["admins"] = [
            {"id": u.id, "full_name": u.full_name, "username": u.username, "is_active": u.is_active}
            for u in User.objects.filter(org=org, is_org_admin=True)
        ]
        data["history"] = [
            {"at": e.created_at, "summary": e.summary, "actor": e.actor_name}
            for e in AuditLog.objects.filter(org=org, platform_visible=True)[:30]
        ]
        return Response(data)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = dict(s.validated_data)
        admin_name = d.pop("admin_full_name")
        admin_login = d.pop("admin_username")
        org = Organization.objects.create(status=OrgStatus.TRIAL, **d)
        org.get_settings()
        admin = User(org=org, username=admin_login, full_name=admin_name, is_org_admin=True)
        pwd = admin.set_temp_password()
        admin.save()
        log(request.user, "org.created", f"Muassasa qo'shildi (sinov): {org.name}", org=org, platform=True)
        log(request.user, "org.admin_created", f"Admin qo'shildi: {admin_login}", org=org, platform=True)
        data = OrganizationSerializer(org).data
        data["admin"] = {"username": admin_login, "temp_password": pwd}
        return Response(data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        # Tarif va holat alohida amallar orqali o'zgaradi
        serializer.validated_data.pop("plan", None)
        serializer.validated_data.pop("expires_at", None)
        if serializer.validated_data.get("type") == OrgType.SCHOOL and serializer.instance.plan != Plan.STANDARD:
            raise RuleError("Turi «Maktab» bo'lsa, tarif Standart bo'lishi kerak. Avval tarifni o'zgartiring")
        org = serializer.save()
        log(self.request.user, "org.updated", "Ma'lumotlar tahrirlandi", org=org, platform=True)

    @action(detail=True, methods=["post"], url_path="set-status")
    def set_status(self, request, pk=None):
        org = self.get_object()
        new = request.data.get("status")
        if new not in (OrgStatus.ACTIVE, OrgStatus.SUSPENDED):
            raise RuleError("Holat: active yoki suspended")
        org.status = new
        org.save(update_fields=["status"])
        if new == OrgStatus.SUSPENDED:
            Token.objects.filter(user__org=org).delete()
        log(request.user, "org.status", "Faollashtirildi" if new == OrgStatus.ACTIVE else "To'xtatildi", org=org,
            platform=True)
        return Response(OrganizationSerializer(org).data)

    @action(detail=True, methods=["post"])
    def extend(self, request, pk=None):
        org = self.get_object()
        try:
            days = int(request.data.get("days"))
        except (TypeError, ValueError):
            raise RuleError("Kunlar sonini kiriting")
        if not 1 <= days <= 1100:
            raise RuleError("1 dan 1100 kungacha")
        base = max(org.expires_at, timezone.localdate())
        org.expires_at = base + timedelta(days=days)
        org.save(update_fields=["expires_at"])
        log(request.user, "org.extended", f"Muddat uzaytirildi: {org.expires_at} gacha", org=org, platform=True)
        return Response(OrganizationSerializer(org).data)

    @action(detail=True, methods=["post"], url_path="change-plan")
    def change_plan(self, request, pk=None):
        org = self.get_object()
        plan = request.data.get("plan")
        if plan not in Plan.values:
            raise RuleError("Noma'lum tarif")
        if org.type == OrgType.SCHOOL and plan != Plan.STANDARD:
            raise RuleError("Davlat maktabi uchun tarif faqat Standart")
        if plan == org.plan:
            raise RuleError("Tarif o'zgarmadi")
        org.plan = plan
        org.save(update_fields=["plan"])
        log(request.user, "org.plan", f"Tarif o'zgartirildi: {org.get_plan_display()}", org=org, platform=True)
        return Response(OrganizationSerializer(org).data)

    @action(detail=True, methods=["post"], url_path="admins")
    def add_admin(self, request, pk=None):
        org = self.get_object()
        name = str(request.data.get("full_name", "")).strip()
        if not name:
            raise RuleError("Admin ismini kiriting")
        from rest_framework import serializers as drf

        try:
            login = validate_login(str(request.data.get("username", "")))
        except drf.ValidationError as e:
            raise RuleError(str(e.detail[0]))
        u = User(org=org, username=login, full_name=name, is_org_admin=True)
        pwd = u.set_temp_password()
        u.save()
        log(request.user, "org.admin_created", f"Admin qo'shildi: {login}", org=org, platform=True)
        return Response({"id": u.id, "username": login, "temp_password": pwd}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"admins/(?P<user_id>\d+)/reset-password")
    def reset_admin(self, request, pk=None, user_id=None):
        org = self.get_object()
        u = User.objects.filter(org=org, is_org_admin=True, pk=user_id).first()
        if not u:
            raise RuleError("Admin topilmadi", status_code=404)
        pwd = u.set_temp_password()
        u.save()
        Token.objects.filter(user=u).delete()
        log(request.user, "org.admin_reset", f"Parol tiklandi: {u.username}", org=org, platform=True)
        return Response({"username": u.username, "temp_password": pwd})


class PlanLimitViewSet(mixins.ListModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsPlatformAdmin]
    serializer_class = PlanLimitSerializer
    lookup_field = "plan"
    pagination_class = None

    def get_queryset(self):
        for p in Plan.values:
            PlanLimit.for_plan(p)
        return PlanLimit.objects.order_by("id")

    def perform_update(self, serializer):
        p = serializer.save()
        log(self.request.user, "plan.limits", f"{p.get_plan_display()} limitlari o'zgartirildi", platform=True)


class PaymentViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsPlatformAdmin]
    serializer_class = PaymentSerializer
    queryset = PlatformPayment.objects.select_related("org")

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get("org"):
            qs = qs.filter(org_id=self.request.query_params["org"])
        return qs

    def perform_create(self, serializer):
        p = serializer.save(recorded_by=self.request.user)
        log(self.request.user, "payment", f"To'lov qayd etildi: {p.amount} so'm", org=p.org, platform=True)


@api_view(["GET"])
@permission_classes([IsPlatformAdmin])
def platform_stats(request):
    orgs = Organization.objects.all()
    today = timezone.localdate()
    by = lambda f: list(orgs.values(f).annotate(n=Count("id")).order_by("-n"))  # noqa: E731
    activity = {}
    for d in (1, 7, 30):
        activity[str(d)] = orgs.filter(last_activity_at__gte=timezone.now() - timedelta(days=d)).count()
    return Response({
        "orgs": orgs.count(),
        "by_status": by("status"),
        "by_region": by("region"),
        "by_type": by("type"),
        "by_plan": by("plan"),
        "expiring_30": orgs.exclude(status=OrgStatus.SUSPENDED).filter(expires_at__lte=today + timedelta(days=30))
        .count(),
        "members": Member.objects.filter(is_active=True).count(),
        "copies": Copy.objects.exclude(status=CopyStatus.WRITTEN_OFF).count(),
        "librarians": User.objects.filter(is_librarian=True, is_active=True).count(),
        "loans_this_month": Loan.objects.filter(issued_at__date__gte=today.replace(day=1)).count(),
        "active_orgs": activity,
        "payments_total": PlatformPayment.objects.aggregate(s=Sum("amount"))["s"] or 0,
    })


@api_view(["GET"])
@permission_classes([IsPlatformAdmin])
def platform_log(request):
    qs = AuditLog.objects.filter(platform_visible=True).select_related("org")
    q = request.query_params.get("q")
    if q:
        qs = qs.filter(Q(summary__icontains=q) | Q(org__name__icontains=q))
    if request.query_params.get("action"):
        qs = qs.filter(action__startswith=request.query_params["action"])
    return Response([
        {"at": e.created_at, "actor": e.actor_name, "org": e.org.name if e.org else "Platforma", "action": e.action,
         "summary": e.summary}
        for e in qs[:200]
    ])


class SuperAdminViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsPlatformAdmin]
    pagination_class = None

    def get_queryset(self):
        return User.objects.filter(is_platform_admin=True)

    def list(self, request, *args, **kwargs):
        return Response([{"id": u.id, "full_name": u.full_name, "username": u.username, "is_active": u.is_active}
                         for u in self.get_queryset()])

    def create(self, request, *args, **kwargs):
        from rest_framework import serializers as drf

        name = str(request.data.get("full_name", "")).strip()
        if not name:
            raise RuleError("Ism kiriting")
        try:
            login = validate_login(str(request.data.get("username", "")))
        except drf.ValidationError as e:
            raise RuleError(str(e.detail[0]))
        u = User(username=login, full_name=name, is_platform_admin=True)
        pwd = u.set_temp_password()
        u.save()
        log(request.user, "sa.created", f"Super-admin qo'shildi: {login}", platform=True)
        return Response({"id": u.id, "username": login, "temp_password": pwd}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="set-active")
    def set_active(self, request, pk=None):
        u = self.get_queryset().filter(pk=pk).first()
        if not u:
            raise RuleError("Topilmadi", status_code=404)
        active = bool(request.data.get("is_active"))
        if u.pk == request.user.pk and not active:
            raise RuleError("O'zingizni o'chira olmaysiz")
        if not active and self.get_queryset().filter(is_active=True).exclude(pk=u.pk).count() == 0:
            raise RuleError("Kamida bitta faol super-admin qolishi kerak")
        u.is_active = active
        u.save(update_fields=["is_active"])
        if not active:
            Token.objects.filter(user=u).delete()
        log(request.user, "sa.updated", f"Super-admin {'faollashtirildi' if active else 'o‘chirildi'}: {u.username}",
            platform=True)
        return Response({"id": u.id, "is_active": u.is_active})


@api_view(["GET", "PUT", "PATCH"])
@permission_classes([IsOrgStaff])
def org_settings(request):
    """GET: barcha xodimlar; o'zgartirish: faqat admin (FR-11)."""
    obj = request.user.org.get_settings()
    if request.method == "GET":
        return Response(OrgSettingsSerializer(obj).data)
    if not request.user.is_org_admin:
        raise RuleError("Sozlamalarni faqat admin o'zgartiradi", status_code=403)
    s = OrgSettingsSerializer(obj, data=request.data, partial=request.method == "PATCH")
    s.is_valid(raise_exception=True)
    s.save()
    log(request.user, "settings.updated", "Sozlamalar o'zgartirildi", changes=s.validated_data)
    return Response(s.data)


class TicketViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                    viewsets.GenericViewSet):
    """FR-16. Admin o'z muassasasi murojaatlarini, super-admin hammasini ko'radi."""

    serializer_class = TicketSerializer
    pagination_class = None

    def get_permissions(self):
        u = self.request.user
        if u.is_authenticated and u.is_platform_admin:
            return [IsPlatformAdmin()]
        return [IsOrgAdmin()]

    def get_queryset(self):
        qs = Ticket.objects.select_related("org").prefetch_related("messages__author")
        u = self.request.user
        if u.is_platform_admin:
            st = self.request.query_params.get("status")
            return qs.filter(status=st) if st else qs
        return qs.filter(org=u.org)

    def create(self, request, *args, **kwargs):
        if request.user.is_platform_admin:
            raise RuleError("Murojaatni muassasa admini ochadi")
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        t = Ticket.objects.create(org=request.user.org, subject=s.validated_data["subject"], created_by=request.user)
        TicketMessage.objects.create(ticket=t, author=request.user, text=s.validated_data["text"])
        log(request.user, "ticket.created", f"Murojaat: {t.subject}", platform=True)
        return Response(TicketSerializer(t).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def reply(self, request, pk=None):
        t = self.get_object()
        text = str(request.data.get("text", "")).strip()
        if not text:
            raise RuleError("Xabar matnini kiriting")
        if t.status == TicketStatus.CLOSED:
            raise RuleError("Murojaat yopilgan")
        platform = request.user.is_platform_admin
        TicketMessage.objects.create(ticket=t, author=request.user, text=text[:4000], from_platform=platform)
        t.status = TicketStatus.ANSWERED if platform else TicketStatus.OPEN
        t.save(update_fields=["status", "updated_at"])
        return Response(TicketSerializer(t).data)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        t = self.get_object()
        t.status = TicketStatus.CLOSED
        t.save(update_fields=["status", "updated_at"])
        log(request.user, "ticket.closed", f"Murojaat yopildi: {t.subject}", org=t.org, platform=True)
        return Response(TicketSerializer(t).data)
