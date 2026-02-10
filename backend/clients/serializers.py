from rest_framework import serializers
from .models import CorporateClient, Scheme
from django.contrib.auth import get_user_model

User = get_user_model()

class SchemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Scheme
        fields = ['id', 'client', 'scheme_id', 'name', 'grouping', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

class CorporateClientSerializer(serializers.ModelSerializer):
    schemes = SchemeSerializer(many=True, read_only=True)
    users = serializers.PrimaryKeyRelatedField(many=True, queryset=User.objects.all(), required=False)

    class Meta:
        model = CorporateClient
        fields = ['id', 'name', 'schemes', 'users', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_name(self, value):
        """Validate that the client name is unique (case-insensitive)."""
        queryset = CorporateClient.objects.filter(name__iexact=value)
        if self.instance:
            queryset = queryset.exclude(id=self.instance.id)
            
        if queryset.exists():
            raise serializers.ValidationError("A client with this name already exists.")
        return value


class CorporateClientMinimalSerializer(serializers.ModelSerializer):
    """Minimal serializer for sharing contexts — exposes only id and name."""
    class Meta:
        model = CorporateClient
        fields = ['id', 'name']
        read_only_fields = ['id', 'name']

    def validate_name(self, value):
        """Validate that the client name is unique (case-insensitive)."""
        # Exclude current instance from check if updating
        queryset = CorporateClient.objects.filter(name__iexact=value)
        if self.instance:
            queryset = queryset.exclude(id=self.instance.id)

        if queryset.exists():
            raise serializers.ValidationError(
                "A client with this name already exists (case-insensitive check)."
            )
        return value
