from django.urls import include, path
from rest_framework.routers import DefaultRouter

from api.views.tags import TagViewSet
from api.views.users import UserViewSet
from api.views.workspaces import WorkspaceViewSet
from api.views.documents import DocumentViewSet
from api.views.comments import CommentViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'workspaces', WorkspaceViewSet, basename='workspace')
router.register(r'tags', TagViewSet, basename='tag')

# Person B: register documents, comments, and audit-logs ViewSets below
router.register(r'documents', DocumentViewSet, basename='document')
router.register(r'comments', CommentViewSet, basename='comment')
# router.register(r'audit-logs', AuditLogViewSet, basename='audit-log')

urlpatterns = [
    path('', include(router.urls)),
]
