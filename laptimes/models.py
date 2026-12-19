from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class LapTime(models.Model):
    class Category(models.TextChoices):
        SUPERSPORT_300 = 'Supersport 300', 'Supersport 300'
        SUPERSPORT = 'Supersport', 'Supersport'
        SUPERBIKE = 'Superbike', 'Superbike'

    class TrackCondition(models.TextChoices):
        DRY = 'dry', 'Dry'
        WET = 'wet', 'Wet'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='laptimes',
    )
    circuit = models.ForeignKey(
        'circuits.Circuit',
        on_delete=models.CASCADE,
        related_name='laptimes',
    )
    category = models.CharField(max_length=20, choices=Category.choices)
    time_ms = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    session_date = models.DateField()
    track_condition = models.CharField(
        max_length=10,
        choices=TrackCondition.choices,
        default=TrackCondition.DRY,
    )
    bike_model = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['time_ms']
        indexes = [
            models.Index(fields=['circuit', 'category', 'time_ms']),
        ]

    def formatted(self) -> str:
        """Convert milliseconds (e.g. 92450) into 'M:SS.mmm' (e.g. '1:32.450')."""
        minutes, remainder = divmod(self.time_ms, 60_000)
        seconds, millis = divmod(remainder, 1_000)
        return f'{minutes}:{seconds:02d}.{millis:03d}'

    def __str__(self) -> str:
        return f'{self.user} - {self.circuit.name} ({self.category}) - {self.formatted()}'
