from django.db import IntegrityError
from django.db.models import Count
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
        ).order_by('-date_joined')

        params = self.request.query_params
        username = params.get('username')
        if username:
            queryset = queryset.filter(username__icontains=username)

        email = params.get('email')
        if email:
            queryset = queryset.filter(email__icontains=email)

        is_active = params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() in ('true', '1', 'yes'))

        joined_after = params.get('joined_after')
        if joined_after:
            queryset = queryset.filter(date_joined__gte=joined_after)

        joined_before = params.get('joined_before')
        if joined_before:
            queryset = queryset.filter(date_joined__lte=joined_before)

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
            return error_response('A user with this username or email already exists.', status.HTTP_409_CONFLICT)
        return Response(self.get_serializer(user).data, status=status.HTTP_201_CREATED)
