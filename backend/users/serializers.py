from rest_framework import serializers
from django.contrib.auth import get_user_model
from clients.models import CorporateClient

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """User serializer used for user profile/details (non-admin context).
    
    SECURITY: is_staff and is_superuser are read-only to prevent privilege
    escalation. This serializer is also used by REST_AUTH as the
    USER_DETAILS_SERIALIZER, so any authenticated user could otherwise
    set themselves as staff/superuser via the profile update endpoint.
    """
    password = serializers.CharField(write_only=True, required=False)
    assigned_clients = serializers.PrimaryKeyRelatedField(
        many=True,
        read_only=True,
        source='corporate_clients'
    )

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'is_staff', 'is_superuser', 'password', 'assigned_clients')
        read_only_fields = ('id', 'is_staff', 'is_superuser', 'assigned_clients')

    def create(self, validated_data):
        # In the non-admin serializer, assigned_clients/corporate_clients
        # are read-only to prevent tenant access escalation.
        user = User.objects.create_user(**validated_data)
        return user

    def update(self, instance, validated_data):
        # Prevent non-admin users from modifying corporate_clients through
        # this serializer; only allow password and other profile fields.
        if 'password' in validated_data:
            password = validated_data.pop('password')
            instance.set_password(password)
        
        instance = super().update(instance, validated_data)
            
        return instance


class AdminUserSerializer(serializers.ModelSerializer):
    """User serializer for admin-only endpoints where is_staff/is_superuser
    need to be writable. Only used in UserViewSet which requires IsAdminUser."""
    password = serializers.CharField(write_only=True, required=False)
    email = serializers.EmailField(required=True)
    assigned_clients = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=CorporateClient.objects.all(),
        source='corporate_clients',
        required=False
    )

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'is_staff', 'is_superuser', 'password', 'assigned_clients')
        read_only_fields = ('id',)
        extra_kwargs = {
            'email': {'required': True}
        }

    def validate_email(self, value):
        """Validate that email is unique (case-insensitive)."""
        # Get the user instance if we're updating
        user_id = self.instance.id if self.instance else None
        
        # Check for existing user with same email (case-insensitive)
        existing_user = User.objects.filter(email__iexact=value).exclude(id=user_id).first()
        if existing_user:
            raise serializers.ValidationError("A user with this email already exists.")
        
        return value

    def validate(self, attrs):
        """Validate that password is provided for creation."""
        # Password is required for creation, but optional for updates
        if not self.instance and not attrs.get('password'):
            raise serializers.ValidationError({'password': 'This field is required.'})
        return attrs

    def create(self, validated_data):
        assigned_clients = validated_data.pop('corporate_clients', [])
        user = User.objects.create_user(**validated_data)
        if assigned_clients:
            user.corporate_clients.set(assigned_clients)
        return user

    def update(self, instance, validated_data):
        assigned_clients = validated_data.pop('corporate_clients', None)
        if 'password' in validated_data:
            password = validated_data.pop('password')
            instance.set_password(password)
        
        instance = super().update(instance, validated_data)
        
        if assigned_clients is not None:
            instance.corporate_clients.set(assigned_clients)
            
        return instance
