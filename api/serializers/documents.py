from rest_framework import serializers

from api.models import Document, DocumentVersion


class DocumentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentVersion
        fields = ['id', 'document', 'version_number', 'title',
                  'content', 'saved_by', 'saved_at']
        read_only_fields = fields


class DocumentSerializer(serializers.ModelSerializer):
    workspace_name = serializers.CharField(source='workspace.name', read_only=True)
    tag_names = serializers.SerializerMethodField()
    version_count = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = ['id', 'title', 'content', 'status', 'workspace',
                  'workspace_name', 'created_by', 'tag_names',
                  'version_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_tag_names(self, obj):
        return [tag.name for tag in obj.tags.all()]

    def get_version_count(self, obj):
        return obj.versions.count()

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Title cannot be blank.')
        return value

    def validate_workspace(self, value):
        if not value.is_active:
            raise serializers.ValidationError(
                'Cannot add documents to an inactive workspace.')
        return value
