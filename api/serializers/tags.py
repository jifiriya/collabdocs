from rest_framework import serializers

from api.models import Tag


class TagSerializer(serializers.ModelSerializer):
    """Serializer for Tag CRUD with normalized name validation and document count."""

    document_count = serializers.SerializerMethodField()

    class Meta:
        model = Tag
        fields = ['id', 'name', 'document_count', 'created_at']
        read_only_fields = ['id', 'created_at']

    def get_document_count(self, obj):
        if hasattr(obj, 'documents_count'):
            return obj.documents_count
        return obj.documents.count()

    def validate_name(self, value):
        cleaned = value.strip().lower()
        if not cleaned:
            raise serializers.ValidationError('Tag name cannot be blank.')
        if ' ' in cleaned:
            raise serializers.ValidationError('Tag name cannot contain spaces; use hyphens instead.')
        qs = Tag.objects.filter(name__iexact=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('A tag with this name already exists.')
        return cleaned


class TagDocumentSerializer(serializers.Serializer):
    """Input validation for linking/unlinking a document to a tag."""

    document = serializers.UUIDField()
