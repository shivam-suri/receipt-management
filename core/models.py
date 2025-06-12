from django.db import models
from django.contrib.auth.models import AbstractUser
import datetime
from django.contrib.auth import get_user_model
import uuid
from django.utils import timezone

# Create your models here.
class UserProfile(AbstractUser):
    """
    Custom user model that inherits from AbstractUser.
    This includes fields: username, email, password, first_name, last_name, etc.
    We add extra fields as needed, for example 'phone_number'.
    """
    # Extra fields
    phone_number = models.CharField(max_length=20, unique=True, null=True, blank=True)

    # Email verification fields
    is_email_verified = models.BooleanField(default=False, help_text="Whether the user's email has been verified")
    email_verified_at = models.DateTimeField(null=True, blank=True, help_text="When the email was verified")

    # User Tier Information
    FREE = 'free'
    PREMIUM = 'premium'
    SUBSCRIPTION_CHOICES = [
        (FREE, 'Free'),
        (PREMIUM, 'Premium'),
    ]

    subscription_type = models.CharField(
        max_length=10,
        choices=SUBSCRIPTION_CHOICES,
        default=FREE,
        db_index=True,
    )

    squirll_id = models.EmailField(
        unique=True,
        null=True, blank=True,
        help_text="Pseudo e-mail to receive email receipts. "
    )

    @property
    def is_premium(self) -> bool:
        """True for paid accounts, False for free accounts."""
        return self.subscription_type == self.PREMIUM

    def mark_email_verified(self):
        """Mark the user's email as verified"""
        self.is_email_verified = True
        self.email_verified_at = timezone.now()
        self.save(update_fields=['is_email_verified', 'email_verified_at'])

    def __str__(self):
        # Show username or any other identifying field
        return self.username
