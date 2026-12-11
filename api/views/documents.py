import uuid

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.decorators import action

from api.models import Document, DocumentVersion, Tag
from api.serializers.documents import DocumentSerializer, DocumentVersionSerializer
from api.utils import error_response


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    http_method_names = ['get', 'post', 'put', 'head', 'options']

    def get_queryset(self):
        qs = (
            Document.objects
            .select_related('workspace', 'created_by')
            .prefetch_related('tags')
        )
        params = self.request.query_params

        workspace = params.get('workspace')
        if workspace:
            try:
                uuid.UUID(workspace)
            except ValueError:
                raise ValidationError({'workspace': 'Must be a valid UUID.'})
            qs = qs.filter(workspace_id=workspace)

        statuses = params.get('status')
        if statuses:
            qs = qs.filter(status__in=[s.strip() for s in statuses.split(',')])

        tag = params.get('tag')
        if tag:
            qs = qs.filter(tags__name__iexact=tag)

        search = params.get('search')
        if search:
            qs = qs.filter(
                Q(title__icontains=search) | Q(content__icontains=search)
            )

        return qs.distinct()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                document = serializer.save()
                DocumentVersion.objects.create(
                    document=document,
                    version_number=document.versions.count() + 1,
                    title=document.title,
                    content=document.content,
                    saved_by=document.created_by,
                )
                if request.headers.get('X-Force-Fail') == 'true':
                    raise IntegrityError('Forced failure for demo')
        except IntegrityError:
            return error_response(
                'Could not save the document and its first version.',
                status.HTTP_409_CONFLICT,
            )
        return Response(
            self.get_serializer(document).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        document = self.get_object()
        serializer = self.get_serializer(document, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                next_number = document.versions.count() + 1
                document = serializer.save()
                DocumentVersion.objects.create(
                    document=document,
                    version_number=next_number,
                    title=document.title,
                    content=document.content,
                    saved_by=document.created_by,
                )
        except IntegrityError:
            return error_response(
                'Version conflict, please retry.',
                status.HTTP_409_CONFLICT,
            )
        return Response(self.get_serializer(document).data)

    @action(detail=True, methods=['get'], url_path='versions')
    def versions(self, request, pk=None):
        document = self.get_object()
        versions = (
            document.versions
            .select_related('saved_by')
            .order_by('version_number')
        )
        serializer = DocumentVersionSerializer(versions, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='stats')
    def stats(self, request, pk=None):
        document = self.get_object()
        data = Document.objects.filter(pk=document.pk).aggregate(
            version_count=Count('versions', distinct=True),
            comment_count=Count('comments', distinct=True),
            contributor_count=Count('versions__saved_by', distinct=True),
        )
        return Response({'document': str(document.id), **data})

    @action(detail=True, methods=['post'], url_path='tags')
    def tags(self, request, pk=None):
        document = self.get_object()
        names = request.data.get('tags')
        if not isinstance(names, list) or not names:
            return error_response(
                'Send a non-empty list, e.g. {"tags": ["python"]}.',
                status.HTTP_400_BAD_REQUEST,
            )
        cleaned = {str(n).strip() for n in names if str(n).strip()}
        if not cleaned:
            return error_response(
                'Tag names cannot be blank.',
                status.HTTP_400_BAD_REQUEST,
            )
        already_tagged = set(document.tags.values_list('name', flat=True))
        with transaction.atomic():
            for name in cleaned - already_tagged:
                tag, _ = Tag.objects.get_or_create(name=name)
                tag.documents.add(document)
        document = (
            Document.objects
            .select_related('workspace', 'created_by')
            .prefetch_related('tags')
            .get(pk=document.pk)
        )
        return Response(self.get_serializer(document).data)