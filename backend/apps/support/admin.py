from django.contrib import admin

from .models import Ticket


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "category", "status", "priority", "created_by", "created_at")
    list_filter = ("status", "category", "priority")
    search_fields = ("subject", "description")
