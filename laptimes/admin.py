from django.contrib import admin

from .models import LapTime


@admin.register(LapTime)
class LapTimeAdmin(admin.ModelAdmin):
    list_display = (
        'circuit',
        'user',
        'category',
        'formatted_time',
        'track_condition',
        'bike_model',
        'session_date',
    )
    list_filter = ('category', 'track_condition', 'circuit', 'session_date')
    search_fields = ('user__username', 'circuit__name', 'bike_model', 'notes')
    ordering = ('time_ms',)

    @admin.display(description='Time', ordering='time_ms')
    def formatted_time(self, obj: LapTime) -> str:
        return obj.formatted()
