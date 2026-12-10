from django.db import IntegrityError
from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from api.models import Document, Tag
from api.serializers.tags import TagDocumentSerializer, TagSerializer
from api.utils import error_response


class TagViewSet(viewsets.ModelViewSet):
    """CRUD ViewSet for tags with filtering and document assignment."""

    serializer_class = TagSerializer

    def get_queryset(self):
        queryset = Tag.objects.annotate(
            documents_count=Count('documents', distinct=True),
        ).order_by('name')

        params = self.request.query_params
        name = params.get('name')
        if name:
            queryset = queryset.filter(name__icontains=name)

        names = params.get('names')
        if names:
            name_list = [item.strip().lower() for item in names.split(',') if item.strip()]
            queryset = queryset.filter(name__in=name_list)

        document_id = params.get('document')
        if document_id:
            queryset = queryset.filter(documents__id=document_id)

        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response(serializer.errors, status.HTTP_400_BAD_REQUEST)
        try:
            tag = serializer.save()
        except IntegrityError:
            return error_response('A tag with this name already exists.', status.HTTP_409_CONFLICT)
        return Response(self.get_serializer(tag).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post', 'delete'], url_path='documents')
    def documents(self, request, pk=None):
        """Attach or detach a document from this tag."""
        tag = self.get_object()
        input_serializer = TagDocumentSerializer(data=request.data)
        if not input_serializer.is_valid():
            return error_response(input_serializer.errors, status.HTTP_400_BAD_REQUEST)

        document_id = input_serializer.validated_data['document']
        try:
            document = Document.objects.get(pk=document_id)
        except Document.DoesNotExist:
            return error_response('Document not found.', status.HTTP_404_NOT_FOUND)

        if request.method == 'POST':
            tag.documents.add(document)
            return Response(
                {
                    'tag': tag.name,
                    'document_id': str(document.id),
                    'message': 'Tag attached to document.',
                },
                status=status.HTTP_200_OK,
            )

        tag.documents.remove(document)
        return Response(
            {
                'tag': tag.name,
                'document_id': str(document.id),
                'message': 'Tag removed from document.',
            },
            status=status.HTTP_200_OK,
        )
