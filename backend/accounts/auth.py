from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import exceptions
from rest_framework.authentication import TokenAuthentication


class ExpiringTokenAuthentication(TokenAuthentication):
    """Token TOKEN_TTL_HOURS soatdan keyin eskiradi.

    Muassasa to'xtatilsa yoki muddati tugasa, xodim tokeni darhol ishlamay qoladi.
    """

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if token.created < timezone.now() - timedelta(hours=settings.TOKEN_TTL_HOURS):
            token.delete()
            raise exceptions.AuthenticationFailed("Sessiya muddati tugadi, qaytadan kiring")
        if user.org_id and not user.org.can_work:
            raise exceptions.AuthenticationFailed("Muassasa faol emas")
        return user, token
