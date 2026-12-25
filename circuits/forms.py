from django import forms
from django.core.exceptions import ValidationError

from .models import Comment


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['body']
        labels = {'body': 'Track condition comment'}
        widgets = {
            'body': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Share grip level, tire pressure, surface wear, or hazards...',
                }
            ),
        }

    def clean_body(self) -> str:
        body = self.cleaned_data['body'].strip()
        if not body:
            raise ValidationError('Comment cannot be empty.')
        return body
