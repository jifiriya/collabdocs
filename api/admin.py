from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    AuditLog,
    Comment,
    Document,
    DocumentVersion,
    Tag,
    User,
    Workspace,
    WorkspaceMember,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('id', 'username', 'email', 'is_active', 'date_joined')


admin.site.register(Workspace)
admin.site.register(WorkspaceMember)
admin.site.register(Document)
admin.site.register(DocumentVersion)
admin.site.register(Comment)
admin.site.register(Tag)
admin.site.register(AuditLog)
