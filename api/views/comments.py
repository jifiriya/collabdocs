import uuid

from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from api.models import Comment
from api.serializers.comments import CommentSerializer


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        qs = (
            Comment.objects
            .select_related('author', 'document')
            .prefetch_related('replies__author')
        )

        document = self.request.query_params.get('document')
        if document:
            try:
                uuid.UUID(document)
            except ValueError:
                raise ValidationError({'document': 'Must be a valid UUID.'})
            qs = qs.filter(document_id=document)

        if self.action == 'list':
            # Threaded view: top-level comments, replies nested inside each
            qs = qs.filter(parent__isnull=True)

        return qs