from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from rental.models import Offer
import jwt
from datetime import datetime, timedelta
from django.conf import settings


def _get_jwt_token(user):
    """Generate JWT token for a user"""
    payload = {
        'user_id': user.id,
        'exp': datetime.utcnow() + timedelta(days=1)
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


def _authenticate_user(client, user):
    """Authenticate a user by setting JWT cookie"""
    token = _get_jwt_token(user)
    client.cookies['jwt'] = token


class OfferPermissionsTestCase(TestCase):
    """Test cases for rental listing access control"""

    def setUp(self):
        """Set up test users and offers"""
        # Create users
        self.owner = User.objects.create_user(username='owner', password='pass123')
        self.cohost = User.objects.create_user(username='cohost', password='pass123')
        self.other_user = User.objects.create_user(username='other', password='pass123')

        # Create offer with owner and cohost
        self.offer = Offer.objects.create(
            owner=self.owner,
            address='123 Test St',
            size='1BR',
            type='APT',
            price=1000,
            sharing=False,
            text='Test listing'
        )
        self.offer.co_hosts.add(self.cohost)

        # Set up API client
        self.client = APIClient()

    # Owner tests
    def test_owner_can_read_offer(self):
        """Owner can read their listing"""
        _authenticate_user(self.client, self.owner)
        response = self.client.get(f'/offers/{self.offer.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['address'], '123 Test St')

    def test_owner_can_update_offer(self):
        """Owner can update their listing"""
        _authenticate_user(self.client, self.owner)
        response = self.client.put(
            f'/offers/{self.offer.pk}/',
            {'address': '456 New St', 'size': '2BR', 'type': 'APT', 'price': 1500, 'sharing': False, 'text': 'Updated'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.address, '456 New St')

    def test_owner_can_delete_offer(self):
        """Owner can delete their listing"""
        _authenticate_user(self.client, self.owner)
        response = self.client.delete(f'/offers/{self.offer.pk}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Offer.objects.filter(pk=self.offer.pk).exists())

    def test_owner_can_manage_cohosts(self):
        """Owner can add/remove co-hosts"""
        _authenticate_user(self.client, self.owner)
        new_cohost = User.objects.create_user(username='newcohost', password='pass123')
        response = self.client.put(
            f'/offers/{self.offer.pk}/',
            {
                'address': '123 Test St',
                'size': '1BR',
                'type': 'APT',
                'price': 1000,
                'sharing': False,
                'text': 'Test listing',
                'co_hosts': ['cohost', 'newcohost']
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.co_hosts.count(), 2)

    # Co-host tests
    def test_cohost_can_read_offer(self):
        """Co-host can read the listing"""
        _authenticate_user(self.client, self.cohost)
        response = self.client.get(f'/offers/{self.offer.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['address'], '123 Test St')

    def test_cohost_can_update_offer(self):
        """Co-host can update listing details"""
        _authenticate_user(self.client, self.cohost)
        response = self.client.put(
            f'/offers/{self.offer.pk}/',
            {'address': '789 Cohost St', 'size': '1BR', 'type': 'APT', 'price': 1200, 'sharing': False, 'text': 'Updated by cohost'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.address, '789 Cohost St')

    def test_cohost_cannot_change_cohosts(self):
        """Co-host cannot modify co-hosts list"""
        _authenticate_user(self.client, self.cohost)
        response = self.client.put(
            f'/offers/{self.offer.pk}/',
            {
                'address': '123 Test St',
                'size': '1BR',
                'type': 'APT',
                'price': 1000,
                'sharing': False,
                'text': 'Test listing',
                'co_hosts': []  # Trying to remove themselves
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_cohost_cannot_delete_offer(self):
        """Co-host cannot delete the listing"""
        _authenticate_user(self.client, self.cohost)
        response = self.client.delete(f'/offers/{self.offer.pk}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Offer.objects.filter(pk=self.offer.pk).exists())

    # Other authenticated user tests
    def test_authenticated_user_can_read_offer(self):
        """Authenticated user can read listings"""
        _authenticate_user(self.client, self.other_user)
        response = self.client.get(f'/offers/{self.offer.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_authenticated_user_cannot_update_offer(self):
        """Authenticated user cannot update others' listings"""
        _authenticate_user(self.client, self.other_user)
        response = self.client.put(
            f'/offers/{self.offer.pk}/',
            {'address': 'Hacked St', 'size': '1BR', 'type': 'APT', 'price': 1, 'sharing': False, 'text': 'Hacked'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authenticated_user_cannot_delete_offer(self):
        """Authenticated user cannot delete others' listings"""
        _authenticate_user(self.client, self.other_user)
        response = self.client.delete(f'/offers/{self.offer.pk}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # Unauthenticated user tests
    def test_unauthenticated_user_can_read_offer(self):
        """Unauthenticated user can read listings"""
        response = self.client.get(f'/offers/{self.offer.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unauthenticated_user_can_list_offers(self):
        """Unauthenticated user can list all offers"""
        response = self.client.get('/offers/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unauthenticated_user_cannot_update_offer(self):
        """Unauthenticated user cannot update listings"""
        response = self.client.put(
            f'/offers/{self.offer.pk}/',
            {'address': 'Hacked St', 'size': '1BR', 'type': 'APT', 'price': 1, 'sharing': False, 'text': 'Hacked'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_user_cannot_delete_offer(self):
        """Unauthenticated user cannot delete listings"""
        response = self.client.delete(f'/offers/{self.offer.pk}/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_user_cannot_create_offer(self):
        """Unauthenticated user cannot create listings"""
        response = self.client.post(
            '/offers/',
            {'address': 'New St', 'size': '1BR', 'type': 'APT', 'price': 1000, 'sharing': False, 'text': 'New'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # Create offer tests
    def test_authenticated_user_can_create_offer(self):
        """Authenticated user can create a listing and becomes owner"""
        _authenticate_user(self.client, self.other_user)
        response = self.client.post(
            '/offers/',
            {'address': 'New St', 'size': '2BR', 'type': 'H', 'price': 2000, 'sharing': True, 'text': 'Brand new'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_offer = Offer.objects.get(address='New St')
        self.assertEqual(new_offer.owner, self.other_user)


class SoftDeletionTestCase(TestCase):
    """Test cases for soft user deletion"""

    def setUp(self):
        """Set up test users"""
        self.user = User.objects.create_user(username='testuser', password='pass123')
        self.client = APIClient()

    def test_user_can_delete_account(self):
        """Authenticated user can soft delete their account"""
        _authenticate_user(self.client, self.user)
        response = self.client.delete('/delete-account/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify user is marked inactive
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_inactive_user_cannot_login(self):
        """Inactive user cannot authenticate"""
        # Mark user as inactive
        self.user.is_active = False
        self.user.save()

        # Try to authenticate
        _authenticate_user(self.client, self.user)
        response = self.client.get('/login/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_cannot_create_offer(self):
        """Inactive user cannot create offers"""
        # Mark user as inactive
        self.user.is_active = False
        self.user.save()

        _authenticate_user(self.client, self.user)
        response = self.client.post(
            '/offers/',
            {'address': 'Test St', 'size': '1BR', 'type': 'APT', 'price': 1000, 'sharing': False, 'text': 'Test'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_cannot_update_offer(self):
        """Inactive user cannot update offers they own"""
        # Create offer while active
        offer = Offer.objects.create(
            owner=self.user,
            address='123 Test St',
            size='1BR',
            type='APT',
            price=1000,
            sharing=False,
            text='Test'
        )

        # Mark user as inactive
        self.user.is_active = False
        self.user.save()

        _authenticate_user(self.client, self.user)
        response = self.client.put(
            f'/offers/{offer.pk}/',
            {'address': 'Updated St', 'size': '1BR', 'type': 'APT', 'price': 1200, 'sharing': False, 'text': 'Updated'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_user_cannot_delete_account(self):
        """Unauthenticated user cannot delete account"""
        response = self.client.delete('/delete-account/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
