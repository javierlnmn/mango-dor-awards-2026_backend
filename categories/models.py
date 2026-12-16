from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import models, transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.utils.text import slugify
from imagekit.models import ImageSpecField

from common.image_specs import Thumbnail
from common.models import SiteParameters
from nominees.models import Nominee, NomineeType


class CategoryVotingStatus(models.TextChoices):
    LOCKED = 'locked', 'Locked'
    OPEN = 'open', 'Open'
    CLOSED = 'closed', 'Closed'
    REVEALED = 'revealed', 'Revealed'


LIVE_VOTING_STATUSES = (CategoryVotingStatus.OPEN, CategoryVotingStatus.CLOSED)

NEXT_VOTING_STATUS = {
    CategoryVotingStatus.LOCKED: CategoryVotingStatus.OPEN,
    CategoryVotingStatus.OPEN: CategoryVotingStatus.CLOSED,
    CategoryVotingStatus.CLOSED: CategoryVotingStatus.REVEALED,
}


class Category(models.Model):
    code = models.CharField(max_length=3, unique=True)
    name = models.CharField(max_length=255)
    nominee_type = models.CharField(max_length=16, choices=NomineeType.choices)
    nominees = models.ManyToManyField(Nominee, related_name='categories', blank=True)
    image = models.ImageField(upload_to='category_images/', null=True, blank=True)
    thumbnail = ImageSpecField(source='image', spec=Thumbnail)
    description = models.TextField(null=True, blank=True)
    slug = models.SlugField(unique=True)
    voting_status = models.CharField(
        max_length=16, choices=CategoryVotingStatus.choices, default=CategoryVotingStatus.LOCKED
    )
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['display_order', 'id']

    @classmethod
    def visible_to(cls, user):
        if user.is_staff:
            return cls.objects.all()
        return cls.objects.exclude(voting_status=CategoryVotingStatus.LOCKED)

    @classmethod
    def get_live_category(cls):
        live_category = cls.objects.filter(voting_status__in=LIVE_VOTING_STATUSES).first()
        if live_category:
            return live_category
        return cls.objects.filter(voting_status=CategoryVotingStatus.REVEALED).last()

    def move_to_voting_status(self, new_voting_status):
        if NEXT_VOTING_STATUS.get(self.voting_status) != new_voting_status:
            raise ValidationError(
                {'voting_status': f'No se puede pasar de {self.voting_status} a {new_voting_status}.'}
            )
        self.voting_status = new_voting_status
        self.clean()
        self.save(update_fields=['voting_status'])

    @classmethod
    def is_gala_finished(cls):
        unrevealed_categories = cls.objects.exclude(voting_status=CategoryVotingStatus.REVEALED)
        return cls.objects.exists() and not unrevealed_categories.exists()

    @classmethod
    @transaction.atomic
    def reorder(cls, ordered_category_ids):
        categories = list(cls.objects.all())
        current_category_ids = [category.id for category in categories]
        if sorted(ordered_category_ids) != sorted(current_category_ids):
            raise ValidationError({'categories': 'El nuevo orden debe incluir cada categoría una sola vez.'})
        for category in categories:
            has_moved = ordered_category_ids.index(category.id) != current_category_ids.index(category.id)
            if has_moved and category.voting_status != CategoryVotingStatus.LOCKED:
                raise ValidationError(
                    {'categories': 'Solo las categorías bloqueadas pueden cambiar de posición.'}
                )
        for category in categories:
            category.display_order = ordered_category_ids.index(category.id)
        cls.objects.bulk_update(categories, ['display_order'])

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def ensure_editable(self):
        if self.voting_status != CategoryVotingStatus.LOCKED:
            raise ValidationError({NON_FIELD_ERRORS: 'Solo se pueden editar las categorías bloqueadas.'})

    def ensure_open_for_voting(self):
        if self.voting_status != CategoryVotingStatus.OPEN:
            raise ValidationError({NON_FIELD_ERRORS: 'Esta categoría no está abierta a votación.'})

    def rank_nominees(self):
        votes_in_category = Q(votes__category=self)
        return self.nominees.annotate(
            total_points=Coalesce(Sum('votes__points', filter=votes_in_category), 0),
            total_votes=Count('votes', filter=votes_in_category),
        ).order_by('-total_points', '-total_votes', 'id')

    def count_voters(self):
        return self.votes.values('user').distinct().count()

    def is_nominee_eligible(self, nominee):
        return self.nominees.filter(pk=nominee.pk).exists()

    def clean(self):
        if self.voting_status == CategoryVotingStatus.LOCKED:
            return

        if not SiteParameters.load().is_voting_unlocked:
            raise ValidationError({'voting_status': 'La votación todavía no está desbloqueada.'})

        if self.voting_status in LIVE_VOTING_STATUSES:
            other_live_category = (
                Category.objects.filter(voting_status__in=LIVE_VOTING_STATUSES).exclude(pk=self.pk).first()
            )
            if other_live_category:
                raise ValidationError({'voting_status': f'{other_live_category} ya está en directo.'})

    def __str__(self):
        return f'{self.name} ({self.code})'
