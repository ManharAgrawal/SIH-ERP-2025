from rest_framework import serializers
from users.models import CustomUser

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'password', 'phone_number', 'user_role', 'profile_pic')

    def create(self, validated_data):
        user = CustomUser(
            email=validated_data['email'],
            username=validated_data.get('username'),
            phone_number=validated_data.get('phone_number'),
            user_role=validated_data.get('user_role', 'student'),
            profile_pic=validated_data.get('profile_pic')
        )
        user.set_password(validated_data['password'])
        user.save()
        return user
