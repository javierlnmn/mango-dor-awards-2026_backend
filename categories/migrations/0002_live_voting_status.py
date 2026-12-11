from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('categories', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='category',
            options={'ordering': ['display_order', 'id'], 'verbose_name_plural': 'Categories'},
        ),
        migrations.RemoveField(
            model_name='category',
            name='winner',
        ),
        migrations.AddField(
            model_name='category',
            name='display_order',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='category',
            name='voting_status',
            field=models.CharField(
                choices=[
                    ('locked', 'Locked'),
                    ('open', 'Open'),
                    ('closed', 'Closed'),
                    ('revealed', 'Revealed'),
                ],
                default='locked',
                max_length=16,
            ),
        ),
    ]
