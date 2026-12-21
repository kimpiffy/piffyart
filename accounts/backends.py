from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .models import VerifiedCustomerEmail
from .security import email_key


class CustomerEmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        verified = VerifiedCustomerEmail.objects.select_related("user").filter(
            email_key=email_key(username)
        ).first()
        if verified is None:
            get_user_model()().set_password(password)
            return None
        if (
            verified.user.check_password(password)
            and email_key(verified.user.email) == email_key(username)
            and self.user_can_authenticate(verified.user)
        ):
            return verified.user
        return None
