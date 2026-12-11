import uuid

from django.utils.dateparse import parse_date
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from api.models import AuditLog
from api.serializers.audit_logs import AuditLogSerializer


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer

    def get_queryset(self):
        qs = AuditLog.objects.select_related('actor')
        params = self.request.query_params

        actor = params.get('actor')
        if actor:
            try:
                uuid.UUID(actor)
            except ValueError:
                raise ValidationError({'actor': 'Must be a valid UUID.'})
            qs = qs.filter(actor_id=actor)

        date_from = params.get('date_from')
        if date_from:
            parsed = parse_date(date_from)
            if parsed is None:
                raise ValidationError({'date_from': 'Use the format YYYY-MM-DD.'})
            qs = qs.filter(timestamp__date__gte=parsed)

        date_to = params.get('date_to')
        if date_to:
            parsed = parse_date(date_to)
            if parsed is None:
                raise ValidationError({'date_to': 'Use the format YYYY-MM-DD.'})
            qs = qs.filter(timestamp__date__lte=parsed)

        return qs
