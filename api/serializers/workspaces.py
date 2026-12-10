from rest_framework import serializers

from api.models import User, Workspace, WorkspaceMember


class WorkspaceMemberSerializer(serializers.ModelSerializer):
    """Serializer for workspace membership records."""

    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    workspace_name = serializers.CharField(source='workspace.name', read_only=True)

    class Meta:
        model = WorkspaceMember
        fields = [
            'id',
            'workspace',
            'workspace_name',
            'user',
            'username',
            'email',
            'role',
            'joined_at',
        ]
        read_only_fields = ['id', 'workspace', 'joined_at']


class AddWorkspaceMemberSerializer(serializers.Serializer):
    """Input validation for adding a member to a workspace."""

    user = serializers.UUIDField()
    role = serializers.ChoiceField(
        choices=WorkspaceMember.Role.choices,
        default=WorkspaceMember.Role.VIEWER,
    )


class WorkspaceSerializer(serializers.ModelSerializer):
    """Serializer for Workspace CRUD with owner details and member count."""

    owner = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Workspace
        fields = [
            'id',
            'name',
            'description',
            'owner',
            'owner_username',
            'is_active',
            'member_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_member_count(self, obj):
        if hasattr(obj, 'members_count'):
            return obj.members_count
        return obj.members.count()

    def validate_name(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError('Workspace name must be at least 2 characters long.')
        return cleaned
