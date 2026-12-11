import re

from rest_framework import serializers

from api.models import User


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User CRUD with custom validation and workspace count."""

    full_name = serializers.SerializerMethodField()
    owned_workspace_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'first_name',
            'last_name',
            'full_name',
            'email',
            'phone',
            'owned_workspace_count',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_full_name(self, obj):
        return f'{obj.first_name} {obj.last_name}'.strip()

    def get_owned_workspace_count(self, obj):
        if hasattr(obj, 'owned_workspaces_count'):
            return obj.owned_workspaces_count
        return obj.owned_workspaces.count()

    def validate_email(self, value):
        normalized = value.strip().lower()
        if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', normalized):
            raise serializers.ValidationError('Enter a valid email address.')
        qs = User.objects.filter(email__iexact=normalized)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return normalized

    def validate_phone(self, value):
        cleaned = value.strip()
        if not re.match(r'^\+?\d{7,14}$', cleaned):
            raise serializers.ValidationError(
                'Phone must be 7 to 14 digits, optionally starting with +.'
            )
        qs = User.objects.filter(phone=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('A user with this phone already exists.')
        return cleaned