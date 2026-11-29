from rest_framework.permissions import BasePermission


class _Base(BasePermission):
    message = "Ruxsat yo'q"

    def has_permission(self, request, view):
        u = request.user
        if not (u and u.is_authenticated and u.is_active):
            return False
        if u.must_change_password:
            self.message = "Avval vaqtinchalik parolni almashtiring"
            return False
        return self.check(u)

    def check(self, u):  # pragma: no cover - override
        return True


class IsPlatformAdmin(_Base):
    def check(self, u):
        return u.is_platform_admin


class IsOrgStaff(_Base):
    def check(self, u):
        return bool(u.org_id) and (u.is_org_admin or u.is_librarian)


class IsOrgAdmin(_Base):
    def check(self, u):
        return bool(u.org_id) and u.is_org_admin


class IsLibrarian(_Base):
    def check(self, u):
        return bool(u.org_id) and u.is_librarian
