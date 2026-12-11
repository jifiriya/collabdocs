import uuid

from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from api.models import Document, DocumentVersion
from api.serializers.documents import DocumentSerializer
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