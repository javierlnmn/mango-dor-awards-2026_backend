from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import models

from accounts.models import CustomUser
from categories.models import Category, CategoryVotingStatus
from nominees.models import Nominee


class VotingPointChoice(models.IntegerChoices):
    ONE_POINT = 1, '1 point'
    TWO_POINTS = 2, '2 points'
    FOUR_POINTS = 4, '4 points'


class VotingProgress(models.TextChoices):
    NOT_STARTED = 'not_started', 'Not Started'
    IN_PROGRESS = 'in_progress', 'In Progress'
    COMPLETED = 'completed', 'Completed'


class Vote(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='votes')
    nominee = models.ForeignKey(Nominee, on_delete=models.CASCADE, related_name='votes')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='votes')
    points = models.IntegerField(choices=VotingPointChoice.choices)

    class Meta:
        unique_together = ['user', 'nominee', 'category']

    def clean(self):
        if self.category.voting_status != CategoryVotingStatus.OPEN:
            raise ValidationError({NON_FIELD_ERRORS: 'This category is not open for voting.'})

        votes_qs = Vote.objects.filter(user=self.user, category=self.category)
        if self.pk:
            votes_qs = votes_qs.exclude(pk=self.pk)

        errors = {}

        if not self.category.is_nominee_eligible(self.nominee):
            errors['nominee'] = 'This nominee is not running in this category.'

        if votes_qs.filter(nominee=self.nominee).exists():
            errors['nominee'] = 'You have already voted for this nominee in this category.'

        if votes_qs.filter(points=self.points).exists():
            errors['points'] = f'You have already given {self.get_points_display()} in this category.'

        if votes_qs.count() >= 3:
            errors['__all__'] = 'You have already voted 3 times in this category.'

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f'{self.user} voted {self.get_points_display()} points for {self.nominee} in {self.category}'
