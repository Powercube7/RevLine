from django.conf import settings
from django.db import models


class Circuit(models.Model):
    name = models.CharField(max_length=120, unique=True)
    country = models.CharField(max_length=80)
    length_km = models.DecimalField(max_digits=6, decimal_places=3)
    latitude = models.FloatField()
    longitude = models.FloatField()

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return f'{self.name} ({self.country})'

    def record(self, category: str | None = None):
        """Return the fastest LapTime for this circuit (optionally filtered by category)."""
        qs = self.laptimes.all()
        if category:
            qs = qs.filter(category=category)
        return qs.order_by('time_ms').first()


class Comment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comments',
    )
    circuit = models.ForeignKey(
        Circuit,
        on_delete=models.CASCADE,
        related_name='comments',
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self) -> str:
        return f'{self.user} on {self.circuit.name}'
