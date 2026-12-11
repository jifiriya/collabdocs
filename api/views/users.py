from django.db import IntegrityError
from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.response import Response

from api.models import User
from api.serializers.users import UserSerializer
from api.utils import error_response


class UserViewSet(viewsets.ModelViewSet):
    """CRUD ViewSet for users with filtering and workspace count annotation."""

    serializer_class = UserSerializer

    def get_queryset(self):
        queryset = User.objects.annotate(
            owned_workspaces_count=Count('owned_workspaces', distinct=True),
        ).order_by('-created_at')

        params = self.request.query_params

        name = params.get('name')
        if name:
            queryset = queryset.filter(
                Q(first_name__icontains=name) | Q(last_name__icontains=name)
            )

        email = params.get('email')
        if email:
            queryset = queryset.filter(email__icontains=email)

        created_after = params.get('created_after')
        if created_after:
            queryset = queryset.filter(created_at__gte=created_after)

        created_before = params.get('created_before')
        if created_before:
            queryset = queryset.filter(created_at__lte=created_before)

        ids = params.get('ids')
        if ids:
            id_list = [item.strip() for item in ids.split(',') if item.strip()]
            queryset = queryset.filter(id__in=id_list)

        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response(serializer.errors, status.HTTP_400_BAD_REQUEST)
        try:
            user = serializer.save()
        except IntegrityError:
            return error_response(
                'A user with this email or phone already exists.',
                status.HTTP_409_CONFLICT,
            )
        return Response(self.get_serializer(user).data, status=status.HTTP_201_CREATED)