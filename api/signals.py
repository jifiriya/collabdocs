from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from api.models import AuditLog, Document


@receiver(pre_save, sender=Document)
def remember_if_new(sender, instance, **kwargs):
    # _state.adding is still accurate here; Django resets it before post_save
    instance._is_new = instance._state.adding


@receiver(post_save, sender=Document)
def log_document_save(sender, instance, created, **kwargs):
    is_new = getattr(instance, '_is_new', created)
    AuditLog.objects.create(
        actor=instance.created_by,
        action=AuditLog.Action.CREATED if is_new else AuditLog.Action.UPDATED,
        model_name='Document',
        object_id=str(instance.pk),
    )