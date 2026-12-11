from rest_framework import serializers

from api.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source='actor.username', read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = ['id', 'actor', 'actor_username', 'action', 'model_name',
                  'object_id', 'details', 'timestamp']
        read_only_fields = fields
