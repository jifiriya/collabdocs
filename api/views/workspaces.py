from django.db import IntegrityError, transaction
from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from api.models import User, Workspace, WorkspaceMember
from api.serializers.workspaces import (
    AddWorkspaceMemberSerializer,
    WorkspaceMemberSerializer,
    WorkspaceSerializer,
)
from api.utils import error_response


class WorkspaceViewSet(viewsets.ModelViewSet):
    """CRUD ViewSet for workspaces, atomic member onboarding, and stats."""

    serializer_class = WorkspaceSerializer

    def get_queryset(self):
        queryset = (
            Workspace.objects.select_related('owner')
            .annotate(members_count=Count('members', distinct=True))
            .order_by('-created_at')
        )

        params = self.request.query_params
        name = params.get('name')
        if name:
            queryset = queryset.filter(name__icontains=name)

        is_active = params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() in ('true', '1', 'yes'))

        owner_id = params.get('owner')
        if owner_id:
            queryset = queryset.filter(owner_id=owner_id)

        created_after = params.get('created_after')
        if created_after:
            queryset = queryset.filter(created_at__gte=created_after)

        created_before = params.get('created_before')
        if created_before:
            queryset = queryset.filter(created_at__lte=created_before)

        return queryset

    def create(self, request, *args, **kwargs):
        """Create workspace and add its owner as admin inside one transaction.atomic()."""
        owner_id = request.data.get('owner')
        if owner_id:
            try:
                User.objects.get(pk=owner_id)
            except (User.DoesNotExist, ValueError):
                return error_response('Owner user not found.', status.HTTP_404_NOT_FOUND)

        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response(serializer.errors, status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                workspace = serializer.save()
                WorkspaceMember.objects.create(
                    workspace=workspace,
                    user=workspace.owner,
                    role=WorkspaceMember.Role.ADMIN,
                )
        except IntegrityError:
            return error_response('Could not create workspace membership.', status.HTTP_409_CONFLICT)

        output = self.get_serializer(
            Workspace.objects.select_related('owner')
            .annotate(members_count=Count('members', distinct=True))
            .get(pk=workspace.pk)
        )
        return Response(output.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'], url_path='members')
    def members(self, request, pk=None):
        """List workspace members or add a member (409 on duplicate)."""
        workspace = self.get_object()

        if request.method == 'GET':
            members_qs = WorkspaceMember.objects.filter(workspace=workspace).select_related(
                'user',
                'workspace',
            )
            role = request.query_params.get('role')
            if role:
                members_qs = members_qs.filter(role=role)
            serializer = WorkspaceMemberSerializer(members_qs, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        input_serializer = AddWorkspaceMemberSerializer(data=request.data)
        if not input_serializer.is_valid():
            return error_response(input_serializer.errors, status.HTTP_400_BAD_REQUEST)

        user_id = input_serializer.validated_data['user']
        role = input_serializer.validated_data['role']

        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return error_response('User not found.', status.HTTP_404_NOT_FOUND)

        try:
            with transaction.atomic():
                member = WorkspaceMember.objects.create(
                    workspace=workspace,
                    user=user,
                    role=role,
                )
        except IntegrityError:
            return error_response(
                'User is already a member of this workspace.',
                status.HTTP_409_CONFLICT,
            )

        return Response(WorkspaceMemberSerializer(member).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['patch', 'delete'], url_path=r'members/(?P<user_id>[^/.]+)')
    def member_detail(self, request, pk=None, user_id=None):
        """Update a member's role or remove a member from the workspace."""
        workspace = self.get_object()

        try:
            member = WorkspaceMember.objects.select_related('user', 'workspace').get(
                workspace=workspace,
                user_id=user_id,
            )
        except (WorkspaceMember.DoesNotExist, ValueError):
            return error_response('Workspace member not found.', status.HTTP_404_NOT_FOUND)

        if request.method == 'DELETE':
            if member.user_id == workspace.owner_id:
                return error_response('Cannot remove the workspace owner.', status.HTTP_400_BAD_REQUEST)
            member.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        role = request.data.get('role')
        if role not in WorkspaceMember.Role.values:
            return error_response(
                f'Invalid role. Choose from: {", ".join(WorkspaceMember.Role.values)}.',
                status.HTTP_400_BAD_REQUEST,
            )
        member.role = role
        member.save(update_fields=['role'])
        return Response(WorkspaceMemberSerializer(member).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='summary')
    def stats(self, request, pk=None):
        """Return aggregated workspace member and document statistics."""
        workspace = self.get_object()

        member_totals = workspace.members.aggregate(total_members=Count('id'))
        role_breakdown = list(
            workspace.members.values('role').annotate(count=Count('id')).order_by('role')
        )
        document_totals = workspace.documents.aggregate(
            total_documents=Count('id', distinct=True),
            total_comments=Count('comments', distinct=True),
        )
        status_breakdown = list(
            workspace.documents.values('status').annotate(count=Count('id')).order_by('status')
        )
        member_ids = list(workspace.members.values_list('user_id', flat=True))

        return Response(
            {
                'workspace_id': str(workspace.id),
                'workspace_name': workspace.name,
                'is_active': workspace.is_active,
                'total_members': member_totals['total_members'],
                'members_by_role': role_breakdown,
                'member_ids': [str(uid) for uid in member_ids],
                'total_documents': document_totals['total_documents'],
                'total_comments': document_totals['total_comments'],
                'documents_by_status': status_breakdown,
            },
            status=status.HTTP_200_OK,
        )
