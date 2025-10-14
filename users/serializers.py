from rest_framework import serializers
from users.models import CustomUser

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'password', 'phone_number', 'user_role', 'profile_pic')

    def create(self, validated_data):
        # Use the CustomUserManager's create_user method for proper user creation
        password = validated_data.pop('password')
        email = validated_data.pop('email')
        user = CustomUser.objects.create_user(
            email=email,
            password=password,
            **validated_data
        )
        return user
