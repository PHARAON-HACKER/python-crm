from functools import partial

from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Contract


def remove_unused_document(name: str) -> None:
    """Удаляем файл только после фиксации последней ссылки на него."""
    if name and not Contract.objects.filter(document=name).exists():
        default_storage.delete(name)


@receiver(pre_save, sender=Contract)
def track_replacement(instance: Contract, **_kwargs: object) -> None:
    """Имя до изменения нужно прочитать, пока оно ещё есть в БД."""
    instance.previous_document = ""
    if instance.pk:
        old_name = (
            Contract.objects.filter(pk=instance.pk)
            .values_list("document", flat=True)
            .first()
        )
        if old_name and old_name != instance.document.name:
            instance.previous_document = old_name


@receiver(post_save, sender=Contract)
def clean_replacement(instance: Contract, **_kwargs: object) -> None:
    """Регистрируем очистку после успешной записи, в том числе в autocommit."""
    if instance.previous_document:
        transaction.on_commit(
            partial(remove_unused_document, instance.previous_document)
        )


@receiver(post_delete, sender=Contract)
def track_deletion(instance: Contract, **_kwargs: object) -> None:
    """Откат транзакции должен сохранять документ."""
    transaction.on_commit(partial(remove_unused_document, instance.document.name))
