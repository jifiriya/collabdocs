from django.contrib import admin

from api.models import (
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
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'first_name', 'last_name', 'email', 'phone', 'created_at')
    search_fields = ('first_name', 'last_name', 'email', 'phone')


admin.site.register(Workspace)
admin.site.register(WorkspaceMember)
admin.site.register(Document)
admin.site.register(DocumentVersion)
admin.site.register(Comment)
admin.site.register(Tag)
admin.site.register(AuditLog)