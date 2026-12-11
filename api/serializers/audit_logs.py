from rest_framework import serializers

from api.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.StringRelatedField(source='actor', read_only=True)

    class Meta:
        model = AuditLog
        fields = ['id', 'actor', 'actor_name', 'action', 'model_name',
                  'object_id', 'details', 'timestamp']
        read_only_fields = fields