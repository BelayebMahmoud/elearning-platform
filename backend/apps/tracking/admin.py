from django.contrib import admin

from .models import InteractionHistory, ReadingState


@admin.register(InteractionHistory)
class InteractionHistoryAdmin(admin.ModelAdmin):
    list_display = ("student", "material", "interaction_type", "interaction_date")
    list_filter = ("interaction_type",)


@admin.register(ReadingState)
class ReadingStateAdmin(admin.ModelAdmin):
    list_display = ("student", "material", "progress", "completed", "last_read_at")
    list_filter = ("completed",)
