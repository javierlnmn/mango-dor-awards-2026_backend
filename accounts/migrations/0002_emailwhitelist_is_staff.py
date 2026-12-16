from django.db import migrations, models


def mark_current_staff(apps, schema_editor):
    CustomUser = apps.get_model('accounts', 'CustomUser')
    EmailWhitelist = apps.get_model('accounts', 'EmailWhitelist')
    for staff_username in CustomUser.objects.filter(is_staff=True).values_list('username', flat=True):
        EmailWhitelist.objects.filter(email__iexact=staff_username).update(is_staff=True)


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='emailwhitelist',
            name='is_staff',
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(mark_current_staff, migrations.RunPython.noop),
    ]
