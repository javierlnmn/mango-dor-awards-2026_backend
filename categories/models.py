from django.core.exceptions import ValidationError
from django.db import models

from common.models import SiteParameters
from nominees.models import Nominee, NomineeType


class CategoryVotingStatus(models.TextChoices):
    LOCKED = 'locked', 'Locked'
    OPEN = 'open', 'Open'
    CLOSED = 'closed', 'Closed'
    REVEALED = 'revealed', 'Revealed'


LIVE_VOTING_STATUSES = (CategoryVotingStatus.OPEN, CategoryVotingStatus.CLOSED)


class Category(models.Model):
    code = models.CharField(max_length=3, unique=True)
    name = models.CharField(max_length=255)
    nominee_type = models.CharField(max_length=16, choices=NomineeType.choices)
    nominees = models.ManyToManyField(Nominee, related_name='categories', blank=True)
    image = models.ImageField(upload_to='category_images/', null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    slug = models.SlugField(unique=True)
    voting_status = models.CharField(
        max_length=16, choices=CategoryVotingStatus.choices, default=CategoryVotingStatus.LOCKED
    )
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['display_order', 'id']

    def is_nominee_eligible(self, nominee):
        return self.nominees.filter(pk=nominee.pk).exists()

    def clean(self):
        if self.voting_status == CategoryVotingStatus.LOCKED:
            return

        if not SiteParameters.load().is_voting_unlocked:
            raise ValidationError({'voting_status': 'Voting is not unlocked yet.'})

        if self.voting_status in LIVE_VOTING_STATUSES:
            other_live_category = (
                Category.objects.filter(voting_status__in=LIVE_VOTING_STATUSES).exclude(pk=self.pk).first()
            )
            if other_live_category:
                raise ValidationError({'voting_status': f'{other_live_category} is already live.'})

    def __str__(self):
        return f'{self.name} ({self.code})'
