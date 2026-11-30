from django.contrib import admin

from .models import AttendanceRecord, CallSession


class AttendanceInline(admin.TabularInline):
    model = AttendanceRecord
    extra = 0


@admin.register(CallSession)
class CallSessionAdmin(admin.ModelAdmin):
    list_display = ("course", "tutor", "status", "started_at", "ended_at")
    list_filter = ("status",)
    inlines = (AttendanceInline,)
