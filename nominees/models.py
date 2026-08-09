from django.core.exceptions import ValidationError
from django.db import models


class NomineeType(models.TextChoices):
    PERSON = 'person', 'Person'
    MOMENT = 'moment', 'Moment'
    IMAGE = 'image', 'Image'


class Nominee(models.Model):
    type = models.CharField(max_length=16, choices=NomineeType.choices)
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)

    def __str__(self):
        return f'{self.name} ({self.get_type_display()})'


class NomineeImage(models.Model):
    nominee = models.ForeignKey(Nominee, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='nominee_images/')
    main_image = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        siblings = NomineeImage.objects.filter(nominee=self.nominee).exclude(id=self.id)

        if not self.main_image:
            # The first image of a nominee becomes its main one.
            self.main_image = not siblings.filter(main_image=True).exists()
            return super().save(*args, **kwargs)

        super().save(*args, **kwargs)
        siblings.filter(main_image=True).update(main_image=False)

    def __str__(self):
        return f'{self.nominee.name} - image {self.id}'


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
