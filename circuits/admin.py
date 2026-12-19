from django.contrib import admin

from .models import Circuit, Comment


@admin.register(Circuit)
class CircuitAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'length_km', 'latitude', 'longitude')
    list_filter = ('country',)
    search_fields = ('name', 'country')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('circuit', 'user', 'created_at', 'short_body')
    list_filter = ('circuit', 'created_at')
    search_fields = ('body', 'user__username', 'circuit__name')

    @admin.display(description='Comment')
    def short_body(self, obj: Comment) -> str:
        return obj.body if len(obj.body) <= 60 else f'{obj.body[:57]}...'
