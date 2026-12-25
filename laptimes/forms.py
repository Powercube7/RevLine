import re

from django import forms
from django.core.exceptions import ValidationError

from .models import LapTime

LAP_TIME_PATTERN = re.compile(r'^(\d+):([0-5]\d)\.(\d{1,3})$')


def parse_lap_time(raw: str) -> int:
    """Parse 'M:SS.m/mm/mmm' text (e.g. '1:32.450' or '1:45.2') into positive milliseconds."""
    value = raw.strip()
    match = LAP_TIME_PATTERN.match(value)
    if not match:
        raise ValidationError('Enter a valid lap time in M:SS.mmm format (e.g. 1:32.450).')

    minutes_str, seconds_str, millis_str = match.groups()
    minutes = int(minutes_str)
    seconds = int(seconds_str)
    millis = int(millis_str.ljust(3, '0'))
    total_ms = minutes * 60_000 + seconds * 1_000 + millis
    if total_ms <= 0:
        raise ValidationError('Lap time must be greater than 0:00.000.')
    return total_ms


class LapTimeForm(forms.ModelForm):
    time = forms.CharField(
        label='Lap time',
        help_text='Format: M:SS.mmm (e.g. 1:32.450)',
        widget=forms.TextInput(attrs={'placeholder': '1:32.450'}),
    )

    class Meta:
        model = LapTime
        fields = [
            'circuit',
            'category',
            'session_date',
            'track_condition',
            'bike_model',
            'notes',
        ]
        widgets = {
            'session_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.order_fields(
            [
                'circuit',
                'category',
                'time',
                'session_date',
                'track_condition',
                'bike_model',
                'notes',
            ]
        )
        if self.instance.pk and self.instance.time_ms:
            self.fields['time'].initial = self.instance.formatted()

    def clean_time(self) -> int:
        return parse_lap_time(self.cleaned_data['time'])

    def save(self, commit: bool = True) -> LapTime:
        instance = super().save(commit=False)
        instance.time_ms = self.cleaned_data['time']
        if commit:
            instance.save()
        return instance
