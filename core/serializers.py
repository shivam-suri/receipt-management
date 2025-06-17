from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
import re
from rest_framework.validators import UniqueValidator

UserProfile = get_user_model()  # This will be our 'api.UserProfile'
PHONE_PATTERN = re.compile(r'^\+?\d{7,15}$')

class UserSignupSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(
        validators=[UniqueValidator(queryset=UserProfile.objects.all(), message="This email address is already in use.")]
    )
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = UserProfile
        fields = ['email', 'password', 'first_name', 'last_name']

    def create(self, validated_data):
        pwd = validated_data.pop("password")
        user = UserProfile(**validated_data)
        user.username = validated_data["email"]          # keep AbstractUser happy
        user.set_password(pwd)
        user.save()
        return user
