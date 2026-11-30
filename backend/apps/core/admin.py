from django.contrib import admin

from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "description")
    list_filter = ("action",)
    search_fields = ("description", "actor__username")
    readonly_fields = [f.name for f in ActivityLog._meta.fields]
