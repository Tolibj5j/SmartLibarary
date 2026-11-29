"""Shell va fon jarayonlari yo'q xostinglar (Render bepul tarifi) uchun HTTP kirish nuqtalari."""
import hmac
import logging

from django.conf import settings
from django.http import HttpResponseForbidden, HttpResponseNotFound, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

logger = logging.getLogger("smartlibrary.hooks")


def _same(a, b):
    return bool(a) and bool(b) and hmac.compare_digest(str(a), str(b))


@csrf_exempt
@require_POST
def telegram_webhook(request):
    """Telegram update'larini qabul qiladi. Sarlavhadagi maxfiy kalit tekshiriladi."""
    if not settings.TELEGRAM_WEBHOOK_SECRET:
        return HttpResponseNotFound()
    if not _same(request.headers.get("X-Telegram-Bot-Api-Secret-Token"), settings.TELEGRAM_WEBHOOK_SECRET):
        return HttpResponseForbidden()
    import json

    from .handlers import handle_update

    try:
        update = json.loads(request.body)
    except ValueError:
        return JsonResponse({"ok": False}, status=400)
    handle_update(update)
    return JsonResponse({"ok": True})


@csrf_exempt
def cron_daily(request):
    """Kunlik ishlar: eslatmalar va band qilish muddati. ?key=CRON_SECRET yoki X-Cron-Key sarlavhasi."""
    if not settings.CRON_SECRET:
        return HttpResponseNotFound()
    key = request.headers.get("X-Cron-Key") or request.GET.get("key")
    if not _same(key, settings.CRON_SECRET):
        return HttpResponseForbidden()
    from library import jobs

    return JsonResponse(jobs.daily())
