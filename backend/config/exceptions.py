"""API xatolarini bir xil ko'rinishga keltirish: {"detail": "...", ...}."""
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback


class RuleError(Exception):
    """Biznes qoidasi buzilganda (masalan, qarzdorga kitob berish)."""

    def __init__(self, message, code="rule", status_code=status.HTTP_400_BAD_REQUEST):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def handler(exc, context):
    if isinstance(exc, RuleError):
        set_rollback()
        return Response({"detail": exc.message, "code": exc.code}, status=exc.status_code)
    if isinstance(exc, DjangoValidationError):
        return Response({"detail": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
    response = exception_handler(exc, context)
    if response is not None and isinstance(response.data, dict) and "detail" not in response.data:
        # Maydon xatolaridan birinchisini umumiy xabarga chiqaramiz (frontend uchun qulay)
        first = next(iter(response.data.values()), None)
        if isinstance(first, list) and first:
            first = first[0]
        if first is not None:
            response.data["detail"] = str(first)
    return response
