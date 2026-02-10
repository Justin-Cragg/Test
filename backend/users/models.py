from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    """
    Custom user model for Corporate Job Cleanser.
    """
    # Add any additional fields here if needed
    
    def save(self, *args, **kwargs):
        # Superusers must always be staff so admin-only checks work consistently
        if self.is_superuser and not self.is_staff:
            self.is_staff = True
        
        # New users must be active on creation (prevent accidental inactive creation)
        # but don't override intentional deactivation on updates
        if self.pk is None and not self.is_active:
            self.is_active = True
        
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email
