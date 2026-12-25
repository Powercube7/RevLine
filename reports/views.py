from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.text import slugify

from circuits.models import Circuit

from .pdf import build_pilot_report


@login_required
def pilot_report_pdf(request):
    circuit = None
    circuit_id = request.GET.get('circuit', '').strip()
    if circuit_id:
        if not circuit_id.isdigit():
            return HttpResponse('Invalid circuit parameter.', status=400)
        circuit = get_object_or_404(Circuit, pk=int(circuit_id))

    pdf_bytes = build_pilot_report(request.user, circuit=circuit)

    user_slug = slugify(request.user.username) or 'pilot'
    if circuit:
        circuit_slug = slugify(circuit.name) or f'circuit-{circuit.pk}'
        filename = f'revline-report-{user_slug}-{circuit_slug}.pdf'
    else:
        filename = f'revline-report-{user_slug}.pdf'

    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
