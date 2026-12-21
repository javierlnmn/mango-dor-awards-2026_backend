import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('nominees', '0003_optional_nominee_details'),
    ]

    operations = [
        migrations.CreateModel(
            name='ImageDetails',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                (
                    'nominee',
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='image_details',
                        to='nominees.nominee',
                    ),
                ),
                (
                    'people',
                    models.ManyToManyField(
                        blank=True,
                        limit_choices_to={'type': 'person'},
                        related_name='images',
                        to='nominees.nominee',
                    ),
                ),
            ],
            options={
                'verbose_name': 'Image details',
                'verbose_name_plural': 'Image details',
            },
        ),
    ]
