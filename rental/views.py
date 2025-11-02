import jwt
from datetime import datetime, timedelta
from django.contrib.auth import authenticate
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rental.models import Offer
from rental.serializers import OfferSerializer, UserRegistrationSerializer, LoginSerializer
from rental.authentication import JWTAuthentication
from rental.permissions import IsOwnerOrCoHostOrReadOnly
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.decorators import api_view

@api_view(['GET'])
def api_root(request):
    return Response({
        'offers': reverse('offers', request=request),
        'register': reverse('register', request=request),
        'login': reverse('login', request=request),
        'logout': reverse('logout', request=request),
        'delete-account': reverse('delete-account', request=request),
    })

class OfferList(APIView):
    serializer_class = OfferSerializer
    authentication_classes = [JWTAuthentication]

    def get(self, request):
        offers = Offer.objects.all()
        serializer = OfferSerializer(offers, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        if not request.user or not request.user.is_authenticated:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

        serializer = OfferSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save(owner=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OfferDetail(APIView):
    serializer_class = OfferSerializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsOwnerOrCoHostOrReadOnly]

    def get_object(self, pk):
        try:
            return Offer.objects.get(pk=pk)
        except Offer.DoesNotExist:
            return None

    def get(self, request, pk):
        offer = self.get_object(pk)
        if offer is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = OfferSerializer(offer, context={'request': request})
        return Response(serializer.data)

    def put(self, request, pk):
        offer = self.get_object(pk)
        if offer is None:
            return Response(status=status.HTTP_404_NOT_FOUND)

        # Check permissions
        self.check_object_permissions(request, offer)

        serializer = OfferSerializer(offer, data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        offer = self.get_object(pk)
        if offer is None:
            return Response(status=status.HTTP_404_NOT_FOUND)

        # Check permissions (only owner can delete)
        self.check_object_permissions(request, offer)

        offer.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RegisterView(APIView):
    serializer_class = UserRegistrationSerializer

    def get(self, request):
        serializer = self.serializer_class()
        return Response(serializer.data)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'username': user.username,
                'email': user.email
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    authentication_classes = [JWTAuthentication]
    serializer_class = LoginSerializer

    def get(self, request):
        if request.user and request.user.is_authenticated:
            return Response({'username': request.user.username})
        return Response({'error': 'Not authenticated'}, status=status.HTTP_401_UNAUTHORIZED)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        user = authenticate(username=username, password=password)

        if user is None:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        payload = {
            'user_id': user.id,
            'exp': datetime.utcnow() + timedelta(days=1)
        }
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')

        response = Response({'token': token})
        response.set_cookie(
            key='jwt',
            value=token,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite='Lax',
            max_age=86400  # 24 hours in seconds
        )
        return response


class LogoutView(APIView):
    authentication_classes = [JWTAuthentication]

    def post(self, request):
        response = Response({'message': 'Logged out successfully'}, status=status.HTTP_200_OK)
        response.delete_cookie('jwt')
        return response


class DeleteAccountView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_view_name(self):
        return "Account"

    def delete(self, request):
        if not request.user or not request.user.is_authenticated:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

        # Soft delete: mark user as inactive
        user = request.user
        user.is_active = False
        user.save()

        # Log out the user by deleting the JWT cookie
        response = Response({'message': 'Account deleted successfully'}, status=status.HTTP_200_OK)
        response.delete_cookie('jwt')
        return response