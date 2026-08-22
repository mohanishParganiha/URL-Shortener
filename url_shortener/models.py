from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from uuid6 import uuid7

# Create your models here.


class UserManager(BaseUserManager):
    """ User manager for User model"""

    def create_user(self, email, password=None, **extra_field):
        if not email:
            raise ValueError('User must have an email address')

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_field)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_field):
        extra_field.setdefault('is_staff', True)
        extra_field.setdefault('is_superuser', True)

        return self.create_user(email, password, **extra_field)


class User(AbstractBaseUser, PermissionsMixin):
    """ User model for url shortener"""
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    username = models.CharField(max_length=100, blank=False, null=False)
    email = models.EmailField(blank=False, null=False, unique=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    date_created = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    def __str__(self) -> str:
        return self.email


class URL(models.Model):
    """ URL model"""
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    base_url = models.CharField(max_length=2048, unique=True, null=False, blank=False)
    short_code = models.CharField(max_length=6, unique=True, null=False, blank=False)
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, blank=False, null=False)
    date_created = models.DateTimeField(auto_now_add=True)


class URLEntryClickLog(models.Model):
    """Analytics of clicks"""
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    short_code = models.ForeignKey(
        URL, on_delete=models.CASCADE, blank=False, null=False
    )
    click_time = models.DateTimeField(auto_now_add=True)
