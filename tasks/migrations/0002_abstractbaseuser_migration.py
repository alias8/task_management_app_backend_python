"""
Migration to convert User model to AbstractBaseUser.
Adds last_login and username fields, populates username for existing users.
"""
from django.db import migrations, models


def populate_usernames(apps, schema_editor):
    """Populate username field for existing users."""
    User = apps.get_model('tasks', 'User')
    for user in User.objects.all():
        user.username = f"{user.org_id}:{user.email}"
        user.save(update_fields=['username'])


def reverse_populate_usernames(apps, schema_editor):
    """Reverse: clear username field."""
    User = apps.get_model('tasks', 'User')
    User.objects.all().update(username='')


class Migration(migrations.Migration):

    dependencies = [
        ('tasks', '0001_initial'),
    ]

    operations = [
        # Add last_login field (from AbstractBaseUser)
        migrations.AddField(
            model_name='user',
            name='last_login',
            field=models.DateTimeField(blank=True, null=True, verbose_name='last login'),
        ),
        # Add username field without unique constraint first
        migrations.AddField(
            model_name='user',
            name='username',
            field=models.CharField(blank=True, default='', editable=False, max_length=300),
        ),
        # Populate username for existing users
        migrations.RunPython(populate_usernames, reverse_populate_usernames),
        # Now add the unique constraint
        migrations.AlterField(
            model_name='user',
            name='username',
            field=models.CharField(blank=True, default='', editable=False, max_length=300, unique=True),
        ),
        # Update password field to match AbstractBaseUser
        migrations.AlterField(
            model_name='user',
            name='password',
            field=models.CharField(max_length=128, verbose_name='password'),
        ),
    ]