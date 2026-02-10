from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError

class CorporateClient(models.Model):
    name = models.CharField(max_length=255)
    users = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='corporate_clients', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        # Check for case-insensitive duplicate names
        existing = CorporateClient.objects.filter(
            name__iexact=self.name
        ).exclude(id=self.id)
        if existing.exists():
            raise ValidationError(
                "A client with this name already exists."
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Scheme(models.Model):
    client = models.ForeignKey(CorporateClient, on_delete=models.CASCADE, related_name='schemes')
    scheme_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=255)
    grouping = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        pass

    def __str__(self):
        return f"{self.client.name} - {self.name} ({self.scheme_id})"
