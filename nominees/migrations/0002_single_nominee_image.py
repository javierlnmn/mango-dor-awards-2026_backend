from django.db import migrations, models


def copy_main_image_to_nominee(apps, schema_editor):
    Nominee = apps.get_model('nominees', 'Nominee')
    for nominee in Nominee.objects.all():
        nominee_image = nominee.images.order_by('-main_image', 'id').first()
        if nominee_image:
            nominee.image = nominee_image.image.name
            nominee.save(update_fields=['image'])


class Migration(migrations.Migration):
    dependencies = [
        ('nominees', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='nominee',
            name='image',
            field=models.ImageField(blank=True, null=True, upload_to='nominee_images/'),
        ),
        migrations.RunPython(copy_main_image_to_nominee, migrations.RunPython.noop),
        migrations.DeleteModel(name='NomineeImage'),
    ]
