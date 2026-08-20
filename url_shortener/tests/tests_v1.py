from django.test import TestCase
from models import URL, URLEntryClickLog
from django.contrib.auth import get_user_model

User = get_user_model()


def make_user(email, username='user', password='Test@123', **kwargs):
    return User.objects.create_user(username, email, password, **kwargs)


# Create your tests here.
