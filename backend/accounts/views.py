from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from audit.services import log
from config.exceptions import RuleError

from .models import User
from .permissions import IsOrgAdmin
from .serializers import ChangePasswordSerializer, MeSerializer, StaffSerializer


class LoginThrottle(AnonRateThrottle):
    rate = "30/min"


def _fresh_token(user):
    Token.objects.filter(user=user).delete()
    return Token.objects.create(user=user)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login(request):
    username = str(request.data.get("username", "")).strip().lower()
    password = str(request.data.get("password", ""))
    user = User.objects.filter(username=username).select_related("org").first()
    generic = RuleError("Login yoki parol noto'g'ri", code="bad_credentials", status_code=401)
    if not user or not user.is_active:
        raise generic
    if user.is_locked:
        minutes = max(1, int((user.locked_until - timezone.now()).total_seconds() // 60) + 1)
        raise RuleError(f"Akkaunt vaqtincha bloklangan. {minutes} daqiqadan keyin urinib ko'ring", code="locked",
                        status_code=423)
    if not user.check_password(password):
        user.register_failed_login()
        if user.is_locked:
            log(user, "auth.locked", f"{user.username}: 5 marta noto'g'ri parol, akkaunt bloklandi",
                platform=user.is_platform_admin)
        raise generic
    if user.org_id and user.org.status == "suspended":
        raise RuleError("Muassasa to'xtatilgan. Platforma bilan bog'laning", code="org_suspended", status_code=403)
    if user.org_id and user.org.is_expired:
        raise RuleError("Muassasa obunasi muddati tugagan. Platforma bilan bog'laning", code="org_expired",
                        status_code=403)
    user.failed_logins = 0
    user.locked_until = None
    user.last_login = timezone.now()
    user.save(update_fields=["failed_logins", "locked_until", "last_login"])
    if user.org_id:
        type(user.org).objects.filter(pk=user.org_id).update(last_activity_at=timezone.now())
    token = _fresh_token(user)
    return Response({"token": token.key, "user": MeSerializer(user).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    return Response(MeSerializer(request.user).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password(request):
    s = ChangePasswordSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    u = request.user
    if not u.check_password(s.validated_data["old_password"]):
        raise RuleError("Joriy parol noto'g'ri")
    new = s.validated_data["new_password"]
    if new == s.validated_data["old_password"]:
        raise RuleError("Yangi parol eskisidan farq qilishi kerak")
    try:
        password_validation.validate_password(new, u)
    except DjangoValidationError as e:
        raise RuleError(" ".join(e.messages))
    u.set_password(new)
    u.must_change_password = False
    u.save(update_fields=["password", "must_change_password"])
    log(u, "auth.password_changed", f"{u.username} parolini almashtirdi", platform=u.is_platform_admin)
    token = _fresh_token(u)
    return Response({"token": token.key, "user": MeSerializer(u).data})


class StaffViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, mixins.UpdateModelMixin,
                   mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """FR-11: admin xodimlarni qo'shadi, parolni tiklaydi."""

    serializer_class = StaffSerializer
    permission_classes = [IsOrgAdmin]
    pagination_class = None

    def get_queryset(self):
        return User.objects.filter(org=self.request.user.org)

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = User(org=request.user.org, **s.validated_data)
        pwd = user.set_temp_password()
        user.save()
        log(request.user, "staff.created", f"Xodim qo'shildi: {user.full_name} ({user.username})", user_id=user.id)
        data = StaffSerializer(user).data
        data["temp_password"] = pwd
        return Response(data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        inst = serializer.instance
        if inst.pk == self.request.user.pk:
            if serializer.validated_data.get("is_active") is False:
                raise RuleError("O'zingizni o'chira olmaysiz")
            if serializer.validated_data.get("is_org_admin") is False:
                raise RuleError("O'zingizdan admin rolini olib bo'lmaydi")
        user = serializer.save()
        if not user.is_active:
            Token.objects.filter(user=user).delete()
        log(self.request.user, "staff.updated", f"Xodim tahrirlandi: {user.full_name}", user_id=user.id,
            changes={k: v for k, v in serializer.validated_data.items()})

    @action(detail=True, methods=["post"], url_path="reset-password")
    def reset_password(self, request, pk=None):
        user = self.get_object()
        pwd = user.set_temp_password()
        user.save()
        Token.objects.filter(user=user).delete()
        log(request.user, "staff.password_reset", f"Parol tiklandi: {user.username}", user_id=user.id)
        return Response({"username": user.username, "temp_password": pwd})
