from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('nominees', '0002_single_nominee_image'),
    ]

    operations = [
        migrations.AlterField(
            model_name='persondetails',
            name='age',
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='persondetails',
            name='gender',
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AlterField(
            model_name='persondetails',
            name='nationalities',
            field=models.CharField(
                blank=True, help_text='Comma-separated, e.g. "Spain, France".', max_length=255
            ),
        ),
        migrations.AlterField(
            model_name='persondetails',
            name='education',
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name='persondetails',
            name='experience',
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name='persondetails',
            name='skills',
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name='persondetails',
            name='languages',
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name='persondetails',
            name='linkedin_profile',
            field=models.URLField(blank=True),
        ),
        migrations.AlterField(
            model_name='momentdetails',
            name='happened_on',
            field=models.DateField(blank=True, null=True),
        ),
    ]
