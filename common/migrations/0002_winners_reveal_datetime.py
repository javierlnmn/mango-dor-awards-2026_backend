from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('common', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='siteparameters',
            old_name='winners_reveal_date',
            new_name='winners_reveal_datetime',
        ),
        migrations.AlterField(
            model_name='siteparameters',
            name='winners_reveal_datetime',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
