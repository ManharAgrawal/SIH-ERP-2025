from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import authenticate
from users.models import CustomUser
from users.serializers import UserSerializer

# Register
class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        import pdb;pdb.set_trace()
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            # Save user with hashed password
            user = serializer.save()
            user.set_password(request.data.get("password"))
            user.save()

            return Response(
                {"message": "Registration successful", "user": serializer.data},
                status=status.HTTP_201_CREATED,
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Login
class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        # Authenticate using Django built-in method
        user = authenticate(request, email=email, password=password)
        if user is not None:
            return Response(
                {
                    "message": "Login successful",
                    "user_id": user.id,
                    "user_role": user.user_role,
                },
                status=status.HTTP_200_OK,
            )
        return Response({"error": "Invalid credentials"}, status=status.HTTP_400_BAD_REQUEST)
