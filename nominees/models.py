from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from imagekit.models import ImageSpecField

from common.image_specs import Thumbnail


class NomineeType(models.TextChoices):
    PERSON = 'person', 'Person'
    MOMENT = 'moment', 'Moment'
    IMAGE = 'image', 'Image'


class Nominee(models.Model):
    type = models.CharField(max_length=16, choices=NomineeType.choices)
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    image = models.ImageField(upload_to='nominee_images/', null=True, blank=True)
    thumbnail = ImageSpecField(source='image', spec=Thumbnail)

    def __str__(self):
        return f'{self.name} ({self.get_type_display()})'

    def get_linked_people(self):
        details_names = {NomineeType.MOMENT: 'moment_details', NomineeType.IMAGE: 'image_details'}
        details_name = details_names.get(self.type)
        details = getattr(self, details_name, None) if details_name else None
        return details.people.all() if details else []

    @classmethod
    def featured_in_categories(cls):
        return cls.objects.filter(
            Q(categories__isnull=False)
            | Q(moments__nominee__categories__isnull=False)
            | Q(images__nominee__categories__isnull=False)
        ).distinct()


class NomineeDetails(models.Model):
    nominee_type = None

    class Meta:
        abstract = True

    def clean(self):
        if self.nominee_id and self.nominee.type != self.nominee_type:
            raise ValidationError(
                {'nominee': f'El nominado debe ser de tipo {NomineeType(self.nominee_type).label}.'}
            )


class PersonDetails(NomineeDetails):
    nominee_type = NomineeType.PERSON

    nominee = models.OneToOneField(Nominee, on_delete=models.CASCADE, related_name='person_details')
    age = models.IntegerField(null=True, blank=True)
    gender = models.CharField(max_length=64, blank=True)
    nationalities = models.CharField(
        max_length=255, blank=True, help_text='Comma-separated, e.g. "Spain, France".'
    )
    education = models.TextField(blank=True)
    experience = models.TextField(blank=True)
    skills = models.TextField(blank=True)
    languages = models.TextField(blank=True)
    linkedin_profile = models.URLField(max_length=200, blank=True)

    class Meta:
        verbose_name = 'Person details'
        verbose_name_plural = 'Person details'

    def __str__(self):
        return self.nominee.name


class MomentDetails(NomineeDetails):
    nominee_type = NomineeType.MOMENT

    nominee = models.OneToOneField(Nominee, on_delete=models.CASCADE, related_name='moment_details')
    happened_on = models.DateField(null=True, blank=True)
    people = models.ManyToManyField(
        Nominee,
        related_name='moments',
        blank=True,
        limit_choices_to={'type': NomineeType.PERSON},
    )

    class Meta:
        verbose_name = 'Moment details'
        verbose_name_plural = 'Moment details'

    def __str__(self):
        return f'{self.nominee.name} ({self.happened_on})'


class ImageDetails(NomineeDetails):
    nominee_type = NomineeType.IMAGE

    nominee = models.OneToOneField(Nominee, on_delete=models.CASCADE, related_name='image_details')
    people = models.ManyToManyField(
        Nominee,
        related_name='images',
        blank=True,
        limit_choices_to={'type': NomineeType.PERSON},
    )

    class Meta:
        verbose_name = 'Image details'
        verbose_name_plural = 'Image details'

    def __str__(self):
        return self.nominee.name
