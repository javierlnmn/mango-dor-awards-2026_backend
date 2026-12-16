from django.db import models
from django.utils import timezone


class AbstractSingleton(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def load(cls):
        singleton, _ = cls.objects.get_or_create(pk=1)
        return singleton


class SiteParameters(AbstractSingleton):
    voting_unlock_datetime = models.DateTimeField(null=True, blank=True)

    @property
    def is_voting_unlocked(self):
        if self.voting_unlock_datetime is None:
            return False
        return timezone.now() >= self.voting_unlock_datetime

    class Meta:
        verbose_name_plural = 'Site Parameters'
