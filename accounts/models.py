from django.conf import settings
from django.db import models
from django.utils import timezone


class PendingRegistration(models.Model):
    email = models.EmailField()
    email_key = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(default=timezone.now, db_index=True)


class RegistrationToken(models.Model):
    pending = models.ForeignKey(
        PendingRegistration, on_delete=models.CASCADE, related_name="tokens"
    )
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(db_index=True)


class VerifiedCustomerEmail(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    email_key = models.CharField(max_length=64, unique=True)


class AuthenticationThrottle(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)
