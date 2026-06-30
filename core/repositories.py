"""Generic repository base — thin abstraction over the Django ORM.

Keeps data-access concerns out of services and views (Repository Pattern).
"""
from typing import Generic, Iterable, Optional, TypeVar

from django.db.models import Model, QuerySet

T = TypeVar("T", bound=Model)


class BaseRepository(Generic[T]):
    model: type[T]

    def __init__(self, model: type[T] | None = None):
        if model is not None:
            self.model = model

    def all(self) -> QuerySet[T]:
        return self.model.objects.all()

    def get(self, **kwargs) -> Optional[T]:
        return self.model.objects.filter(**kwargs).first()

    def get_by_id(self, pk) -> Optional[T]:
        return self.model.objects.filter(pk=pk).first()

    def filter(self, **kwargs) -> QuerySet[T]:
        return self.model.objects.filter(**kwargs)

    def create(self, **kwargs) -> T:
        return self.model.objects.create(**kwargs)

    def bulk_create(self, objs: Iterable[T]) -> list[T]:
        return self.model.objects.bulk_create(list(objs))

    def update(self, instance: T, **kwargs) -> T:
        for field, value in kwargs.items():
            setattr(instance, field, value)
        instance.save(update_fields=list(kwargs.keys()) or None)
        return instance

    def delete(self, instance: T) -> None:
        instance.delete()

    def count(self, **kwargs) -> int:
        qs = self.model.objects
        return qs.filter(**kwargs).count() if kwargs else qs.count()
