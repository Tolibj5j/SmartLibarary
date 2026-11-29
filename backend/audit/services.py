from .models import AuditLog


def log(actor, action, summary, org=None, platform=False, **details):
    """Jurnalga yozish. actor None bo'lishi mumkin (tizim yoki bot)."""
    return AuditLog.objects.create(
        org=org if org is not None else getattr(actor, "org", None),
        actor=actor if getattr(actor, "pk", None) else None,
        actor_name=(str(actor) if actor else "Tizim")[:150],
        action=action,
        summary=summary[:300],
        platform_visible=platform,
        details=details,
    )
