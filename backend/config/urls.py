from django.conf import settings
from django.db import connection
from django.http import FileResponse, Http404, JsonResponse
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts import views as acc
from bot import hooks
from bot import miniapp_views as mini
from library import views as lib
from orgs import views as orgs
from reports import views as rep

router = DefaultRouter(trailing_slash=False)
# Muassasa xodimlari
router.register("staff", acc.StaffViewSet, basename="staff")
router.register("books", lib.BookViewSet, basename="book")
router.register("copies", lib.CopyViewSet, basename="copy")
router.register("members", lib.MemberViewSet, basename="member")
router.register("loans", lib.LoanViewSet, basename="loan")
router.register("penalties", lib.PenaltyViewSet, basename="penalty")
router.register("reservations", lib.ReservationViewSet, basename="reservation")
router.register("reviews", lib.ReviewViewSet, basename="review")
router.register("writeoffs", lib.WriteOffViewSet, basename="writeoff")
router.register("tickets", orgs.TicketViewSet, basename="ticket")
# Platforma (super-admin)
router.register("platform/orgs", orgs.OrganizationViewSet, basename="platform-org")
router.register("platform/plans", orgs.PlanLimitViewSet, basename="platform-plan")
router.register("platform/payments", orgs.PaymentViewSet, basename="platform-payment")
router.register("platform/superadmins", orgs.SuperAdminViewSet, basename="platform-sa")


def health(request):
    with connection.cursor() as c:
        c.execute("SELECT 1")
    return JsonResponse({"ok": True})


def page(name):
    def view(request):
        f = settings.WEB_DIR / name
        if not f.exists():
            raise Http404
        resp = FileResponse(open(f, "rb"), content_type="text/html; charset=utf-8")
        resp["Cache-Control"] = "no-cache"
        return resp
    return view


api = [
    path("health", health),
    path("auth/login", acc.login),
    path("auth/logout", acc.logout),
    path("auth/me", acc.me),
    path("auth/change-password", acc.change_password),
    path("settings", orgs.org_settings),
    path("dashboard", lib.dashboard),
    path("audit", lib.org_audit),
    path("reports/data-export", rep.data_export),
    path("reports/<str:name>", rep.report),
    path("platform/stats", orgs.platform_stats),
    path("platform/log", orgs.platform_log),
    path("telegram/webhook", hooks.telegram_webhook),
    path("cron/daily", hooks.cron_daily),
    path("miniapp/me", mini.me),
    path("miniapp/books", mini.books),
    path("miniapp/books/<int:pk>", mini.book_detail),
    path("miniapp/books/<int:pk>/reserve", mini.reserve),
    path("miniapp/reservations/<int:pk>/cancel", mini.cancel_reservation),
    # ISBN Scanner Queue API
    path("library/scan-isbn", lib.scan_isbn_view),
    path("library/scan-queue", lib.scan_queue_view),
    path("library/scan-queue/<int:scan_id>", lib.scan_detail_view),
    path("library/scan-queue/<int:scan_id>/process", lib.process_scan_view),
    path("library/scan-queue/<int:scan_id>/reject", lib.reject_scan_view),
    # Scanner Session API (QR kod)
    path("library/scanner-session/create", lib.create_scanner_session_view),
    path("library/scanner-session/<str:session_id>/qr", lib.scanner_session_qr_view),
    path("library/scanner-session/<str:session_id>/scan", lib.scan_to_session_view),
    path("library/scanner-session/<str:session_id>/mobile-login", lib.mobile_qr_login_view),
    path("", include(router.urls)),
]

urlpatterns = [
    path("api/", include(api)),
    path("", page("app.html")),
    path("miniapp/", page("miniapp.html")),
    path("mobile-scanner.html", page("mobile-scanner.html")),
]
