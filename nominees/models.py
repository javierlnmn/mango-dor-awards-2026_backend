from django.core.exceptions import ValidationError
from django.db import models
from imagekit.models import ImageSpecField

from common.image_specs import SquareThumbnail


class NomineeType(models.TextChoices):
    PERSON = 'person', 'Person'
    MOMENT = 'moment', 'Moment'
    IMAGE = 'image', 'Image'


class Nominee(models.Model):
    type = models.CharField(max_length=16, choices=NomineeType.choices)
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    image = models.ImageField(upload_to='nominee_images/', null=True, blank=True)
    thumbnail = ImageSpecField(source='image', spec=SquareThumbnail)

    def __str__(self):
        return f'{self.name} ({self.get_type_display()})'


class NomineeDetails(models.Model):
    nominee_type = None

    class Meta:
        abstract = True

    def clean(self):
        if self.nominee_id and self.nominee.type != self.nominee_type:
            raise ValidationError(
                {'nominee': f'Nominee must be of type {NomineeType(self.nominee_type).label}.'}
            )


class PersonDetails(NomineeDetails):
    nominee_type = NomineeType.PERSON

    nominee = models.OneToOneField(Nominee, on_delete=models.CASCADE, related_name='person_details')
    age = models.IntegerField()
    gender = models.CharField(max_length=64)
    nationalities = models.CharField(max_length=255, help_text='Comma-separated, e.g. "Spain, France".')
    education = models.TextField()
    experience = models.TextField()
    skills = models.TextField()
    languages = models.TextField()
    linkedin_profile = models.URLField(max_length=200)

    class Meta:
        verbose_name = 'Person details'
        verbose_name_plural = 'Person details'

    def __str__(self):
        return f'{self.nominee.name}, {self.age}'


class MomentDetails(NomineeDetails):
    nominee_type = NomineeType.MOMENT

    nominee = models.OneToOneField(Nominee, on_delete=models.CASCADE, related_name='moment_details')
    happened_on = models.DateField()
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
