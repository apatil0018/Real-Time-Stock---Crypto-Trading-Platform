from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    display_name  = models.CharField(max_length=100, blank=True)
    avatar_color  = models.CharField(max_length=7, default='#f59e0b')
    currency      = models.CharField(max_length=3, default='USD')
    created_at    = models.DateTimeField(auto_now_add=True)

    def get_display_name(self):
        return self.display_name or self.username

    def get_initials(self):
        n = self.get_display_name().split()
        return (n[0][0] + n[-1][0]).upper() if len(n) >= 2 else self.get_display_name()[:2].upper()

    def __str__(self):
        return self.get_display_name()
