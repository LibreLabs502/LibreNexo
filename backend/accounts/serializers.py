from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ["id", "full_name", "email", "password"]

    def validate(self, attrs):
        password = attrs.get("passowrd")
        confirm_password = attrs.get("confirm_password")

        if password != confirm_password:
            raise serializers.ValidationError("las contraseñas deben coinsidir")
        return attrs

class LoginSerializer(TokenObtainPairSerializer):
    pass
