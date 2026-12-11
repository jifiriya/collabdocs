from rest_framework import serializers

from api.models import Comment


class CommentSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'document', 'author', 'author_username', 'parent',
                  'content', 'replies', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
        extra_kwargs = {'author': {'required': True, 'allow_null': False}}

    def get_replies(self, obj):
        return CommentSerializer(obj.replies.all(), many=True).data

    def validate_content(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Comment cannot be blank.')
        return value

    def validate(self, attrs):
        parent = attrs.get('parent')
        document = attrs.get('document')
        if parent and document and parent.document_id != document.id:
            raise serializers.ValidationError(
                {'parent': 'The parent comment belongs to a different document.'}
            )
        return attrs
