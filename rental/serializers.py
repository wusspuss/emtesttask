from rest_framework import serializers
from django.contrib.auth.models import User
from rental.models import Offer


class OfferSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.username')
    co_hosts = serializers.SlugRelatedField(
        many=True,
        slug_field='username',
        queryset=User.objects.all(),
        required=False,
        allow_empty=True
    )
    url = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        fields = ['url', 'id', 'address', 'size', 'type', 'price', 'sharing', 'text', 'owner', 'co_hosts']

    def get_url(self, obj):
        request = self.context.get('request')
        if request is not None:
            return request.build_absolute_uri(f'/offers/{obj.pk}/')
        return f'/offers/{obj.pk}/'


class UserRegistrationSerializer(serializers.HyperlinkedModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'password', 'email']

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password']
        )
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
