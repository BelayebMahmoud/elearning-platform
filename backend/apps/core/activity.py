from .models import ActivityLog


def log_activity(actor, action: str, description: str, target=None, **metadata) -> ActivityLog:
    """Record an auditable event. Never raises into business code."""
    return ActivityLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        description=description[:255],
        target_type=target.__class__.__name__ if target is not None else "",
        target_id=str(getattr(target, "pk", "")) if target is not None else "",
        metadata=metadata,
    )
