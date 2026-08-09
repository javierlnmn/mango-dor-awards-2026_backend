from django.core.exceptions import ValidationError
from django.db import models

from nominees.models import Nominee, NomineeType


class Category(models.Model):
    code = models.CharField(max_length=3, unique=True)
    name = models.CharField(max_length=255)
    nominee_type = models.CharField(max_length=16, choices=NomineeType.choices)
    nominees = models.ManyToManyField(Nominee, related_name='categories', blank=True)
    image = models.ImageField(upload_to='category_images/', null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    winner = models.ForeignKey(
        Nominee,
        on_delete=models.PROTECT,
        related_name='won_categories',
        blank=True,
        null=True,
    )
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name_plural = 'Categories'

    def is_nominee_eligible(self, nominee):
        return self.nominees.filter(pk=nominee.pk).exists()

    def user_category_voting_complete(self, user):
        votes_in_category = self.votes.filter(user=user).count()
        return False if votes_in_category < 3 else True

    def clean(self):
        if not self.winner:
            return

        if self.winner.type != self.nominee_type:
            raise ValidationError({'winner': 'Winner must be of the same nominee type as the category.'})

        # The m2m is only reachable once the category exists.
        if self.pk and not self.is_nominee_eligible(self.winner):
            raise ValidationError({'winner': 'Winner must be one of the nominees of the category.'})

    def __str__(self):
        return f'{self.name} ({self.code})'
