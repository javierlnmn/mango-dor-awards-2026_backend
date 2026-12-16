from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class CustomUserManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError('The Username field must be set')
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(username, password, **extra_fields)


class CustomUser(AbstractUser):
    email = None

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    def __str__(self):
        return f'{self.username} ({self.first_name} {self.last_name})'


class EmailWhitelist(models.Model):
    email = models.EmailField(unique=True)
    # Source of truth for CustomUser.is_staff: change it with change_staff_access() so the user stays in sync.
    # Editing CustomUser.is_staff directly (e.g. in the Django admin) leaves this flag out of date.
    is_staff = models.BooleanField(default=False)

    def __str__(self):
        return self.email

    @classmethod
    def find_by_email(cls, email):
        return cls.objects.filter(email__iexact=email).first()

    def change_staff_access(self, is_staff):
        self.is_staff = is_staff
        self.save(update_fields=['is_staff'])
        CustomUser.objects.filter(username__iexact=self.email).update(is_staff=is_staff)

    @classmethod
    def add_emails(cls, emails):
        whitelisted_emails = {email.lower() for email in cls.objects.values_list('email', flat=True)}
        requested_emails = {email.lower() for email in emails}
        added_emails = sorted(requested_emails - whitelisted_emails)
        cls.objects.bulk_create(cls(email=email) for email in added_emails)
        return added_emails, sorted(requested_emails & whitelisted_emails)

    class Meta:
        verbose_name = 'Email Whitelist'
        verbose_name_plural = 'Email Whitelist'
