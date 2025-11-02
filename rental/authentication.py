import jwt
from rest_framework import authentication, exceptions
from django.contrib.auth.models import User
from django.conf import settings


class JWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        # Try to get token from Authorization header first
        auth_header = request.headers.get('Authorization')
        token = None

        if auth_header:
            try:
                prefix, token = auth_header.split(' ')
                if prefix.lower() != 'bearer':
                    token = None
            except ValueError:
                token = None

        # If no token in header, try cookie
        if not token:
            token = request.COOKIES.get('jwt')

        if not token:
            return None

        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            user = User.objects.get(id=payload['user_id'])

            # Check if user is active
            if not user.is_active:
                raise exceptions.AuthenticationFailed('User account is inactive')

            return (user, None)
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed('Token has expired')
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed('Invalid token')
        except User.DoesNotExist:
            raise exceptions.AuthenticationFailed('User not found')

    def authenticate_header(self, request):
        return 'Bearer'
