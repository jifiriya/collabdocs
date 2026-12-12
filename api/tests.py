from rest_framework import status
from rest_framework.test import APITestCase

from api.models import Document, Tag, User, Workspace, WorkspaceMember


class PersonADay1Tests(APITestCase):
    """Tests for Person A's Day 1 endpoints: Users, Workspaces, Members, Stats, and Tags."""

    def setUp(self):
        self.owner = User.objects.create(
            first_name='Alice',
            last_name='Owner',
            email='alice@example.com',
            phone='9000000001',
        )
        self.collaborator = User.objects.create(
            first_name='Bob',
            last_name='Collab',
            email='bob@example.com',
            phone='9000000002',
        )

    def test_create_user_and_filter(self):
        response = self.client.post(
            '/api/users/',
            {
                'first_name': 'Charlie',
                'last_name': 'Dev',
                'email': 'CHARLIE@example.com',
                'phone': '9000000003',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], 'charlie@example.com')

        list_response = self.client.get('/api/users/?name=char')
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)

    def test_create_workspace_adds_owner_as_admin_atomically(self):
        response = self.client.post(
            '/api/workspaces/',
            {
                'name': 'Engineering',
                'description': 'Core engineering docs',
                'owner': str(self.owner.id),
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        workspace_id = response.data['id']
        self.assertEqual(response.data['member_count'], 1)
        self.assertTrue(
            WorkspaceMember.objects.filter(
                workspace_id=workspace_id,
                user=self.owner,
                role=WorkspaceMember.Role.ADMIN,
            ).exists()
        )

    def test_add_duplicate_workspace_member_returns_409(self):
        workspace = Workspace.objects.create(name='Design', owner=self.owner)
        WorkspaceMember.objects.create(
            workspace=workspace,
            user=self.owner,
            role=WorkspaceMember.Role.ADMIN,
        )

        first = self.client.post(
            f'/api/workspaces/{workspace.id}/members/',
            {'user': str(self.collaborator.id), 'role': 'editor'},
            format='json',
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)

        duplicate = self.client.post(
            f'/api/workspaces/{workspace.id}/members/',
            {'user': str(self.collaborator.id), 'role': 'viewer'},
            format='json',
        )
        self.assertEqual(duplicate.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('error', duplicate.data)

    def test_workspace_stats_aggregation(self):
        workspace = Workspace.objects.create(name='Product', owner=self.owner)
        WorkspaceMember.objects.create(
            workspace=workspace,
            user=self.owner,
            role=WorkspaceMember.Role.ADMIN,
        )
        Document.objects.create(
            workspace=workspace,
            title='Roadmap',
            content='Q1 goals',
            status=Document.Status.PUBLISHED,
            created_by=self.owner,
        )

        response = self.client.get(f'/api/workspaces/{workspace.id}/summary/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_members'], 1)
        self.assertEqual(response.data['total_documents'], 1)
        self.assertEqual(response.data['total_comments'], 0)
        self.assertEqual(response.data['member_ids'], [str(self.owner.id)])

    def test_tags_crud_and_document_link(self):
        tag_resp = self.client.post('/api/tags/', {'name': 'Python'}, format='json')
        self.assertEqual(tag_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(tag_resp.data['name'], 'python')

        workspace = Workspace.objects.create(name='Docs', owner=self.owner)
        doc = Document.objects.create(
            workspace=workspace,
            title='API Guide',
            created_by=self.owner,
        )

        attach_resp = self.client.post(
            f"/api/tags/{tag_resp.data['id']}/documents/",
            {'document': str(doc.id)},
            format='json',
        )
        self.assertEqual(attach_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(Tag.objects.get(pk=tag_resp.data['id']).documents.count(), 1)