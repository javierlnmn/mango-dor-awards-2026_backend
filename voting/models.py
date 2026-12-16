from django.core.exceptions import ValidationError
from django.db import models, transaction

from accounts.models import CustomUser
from categories.models import Category
from nominees.models import Nominee


class VotingPointChoice(models.IntegerChoices):
    ONE_POINT = 1, '1 point'
    TWO_POINTS = 2, '2 points'
    FOUR_POINTS = 4, '4 points'


class Vote(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='votes')
    nominee = models.ForeignKey(Nominee, on_delete=models.CASCADE, related_name='votes')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='votes')
    points = models.IntegerField(choices=VotingPointChoice.choices)

    class Meta:
        unique_together = ['user', 'nominee', 'category']

    @classmethod
    @transaction.atomic
    def replace_ballot(cls, user, category, picks):
        category.ensure_open_for_voting()

        cls.objects.filter(user=user, category=category).delete()
        for pick in picks:
            vote = cls(user=user, category=category, **pick)
            vote.clean()
            vote.save()

    def clean(self):
        self.category.ensure_open_for_voting()

        votes_qs = Vote.objects.filter(user=self.user, category=self.category)
        if self.pk:
            votes_qs = votes_qs.exclude(pk=self.pk)

        errors = {}

        if not self.category.is_nominee_eligible(self.nominee):
            errors['nominee'] = 'Este nominado no compite en esta categoría.'

        if votes_qs.filter(nominee=self.nominee).exists():
            errors['nominee'] = 'Ya has votado a este nominado en esta categoría.'

        if votes_qs.filter(points=self.points).exists():
            errors['points'] = f'Ya has dado {self.points} puntos en esta categoría.'

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f'{self.user} gave {self.get_points_display()} to {self.nominee} in {self.category}'
