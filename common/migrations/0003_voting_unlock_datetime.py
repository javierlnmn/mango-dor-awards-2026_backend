from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('common', '0002_winners_reveal_datetime'),
    ]

    operations = [
        migrations.RenameField(
            model_name='siteparameters',
            old_name='winners_reveal_datetime',
            new_name='voting_unlock_datetime',
        ),
    ]
