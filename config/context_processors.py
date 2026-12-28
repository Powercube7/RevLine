from pathlib import Path
from django.conf import settings
from django.urls import reverse

LOGO_EXTS = ('svg', 'png', 'webp', 'jpg', 'jpeg', 'ico')


def find_upbride_logo():
    img_dir = Path(settings.BASE_DIR) / 'static' / 'img'
    for ext in LOGO_EXTS:
        if (img_dir / f'upbride-logo.{ext}').exists():
            return f'img/upbride-logo.{ext}'
    return None


def nav_context(request):
    match = getattr(request, 'resolver_match', None)
    ns = match.namespace if match else ''
    user = getattr(request, 'user', None)

    items = [
        {
            'label': 'Circuits',
            'url': reverse('circuits:list'),
            'active': ns == 'circuits',
        }
    ]

    if user and user.is_authenticated:
        items.append({
            'label': 'My Laps',
            'url': reverse('laptimes:list'),
            'active': ns == 'laptimes',
        })
        items.append({
            'label': 'PDF Report',
            'url': reverse('report_pdf'),
            'active': False,
        })

    return {
        'nav_items': items,
        'upbride_logo': find_upbride_logo(),
    }
    