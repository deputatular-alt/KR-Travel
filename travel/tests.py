import os
import tempfile
from datetime import timedelta
from pathlib import Path

from config.settings import load_dotenv
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.settings import api_settings
from rest_framework.throttling import ScopedRateThrottle

from .models import Booking, Destination, Region, Tour


class PublicApiTests(TestCase):
    def setUp(self):
        # Test DB starts with the seed migration; clear it for deterministic fixtures.
        Booking.objects.all().delete()
        Destination.objects.all().delete()
        Tour.objects.all().delete()
        Region.objects.all().delete()
        cache.clear()
        self.region = Region.objects.create(name='Naryn', name_ky='Нарын', location_count=8)
        self.destination = Destination.objects.create(
            name='Son-Kul',
            region=self.region,
            tags='Озеро,Юрты',
            elevation='3016',
            coordinates='41.83° N, 75.16° E',
        )
        self.tour = Tour.objects.create(
            name='Конная степь',
            region=self.region,
            duration='4 дня',
            difficulty='Средняя',
            price='480.00',
            rating='4.9',
            review_count=78,
            tags='Конный,Юрты',
        )
        self.future_date = (timezone.localdate() + timedelta(days=30)).isoformat()

    def booking_payload(self, **overrides):
        payload = {
            'tour': self.tour.id,
            'guest_name': 'Айбек Токтобаев',
            'email': 'Aibek@Example.com',
            'guests': 2,
            'date': self.future_date,
        }
        payload.update(overrides)
        return payload

    def test_public_lists_load(self):
        for url in ('region-list', 'destination-list', 'tour-list'):
            response = self.client.get(reverse(url))
            self.assertEqual(response.status_code, 200)
            self.assertGreater(len(response.json()), 0)

    def test_booking_can_be_created(self):
        response = self.client.post(
            reverse('booking-list'),
            data=self.booking_payload(),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Booking.objects.filter(tour=self.tour, guest_name='Айбек Токтобаев').exists())
        self.assertEqual(response.json()['email'], 'aibek@example.com')
        self.assertEqual(response.json()['tour_name'], self.tour.name)

    def test_booking_without_date_can_be_created(self):
        response = self.client.post(
            reverse('booking-list'),
            data=self.booking_payload(date=None),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()['date'])

    def test_booking_validation(self):
        past_date = (timezone.localdate() - timedelta(days=1)).isoformat()
        invalid_payloads = [
            self.booking_payload(guests=0),
            self.booking_payload(guests=21),
            self.booking_payload(date=past_date),
            self.booking_payload(email='not-an-email'),
            self.booking_payload(guest_name='   '),
            self.booking_payload(tour=99999),
            self.booking_payload(guests='abc'),
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.post(
                    reverse('booking-list'),
                    data=payload,
                    content_type='application/json',
                )
                self.assertEqual(response.status_code, 400)
        self.assertEqual(Booking.objects.count(), 0)

    def test_tour_filtering_search_and_ordering(self):
        cheap_tour = Tour.objects.create(
            name='Культурный Бишкек',
            region=self.region,
            duration='3 дня',
            difficulty='Легкая',
            price='340.00',
            rating='4.7',
            tags='Культура,Город',
        )
        url = reverse('tour-list')

        self.assertEqual(len(self.client.get(url, {'region': self.region.name}).json()), 2)
        self.assertEqual(len(self.client.get(url, {'region': str(self.region.id)}).json()), 2)
        self.assertEqual(len(self.client.get(url, {'difficulty': 'легкая'}).json()), 1)
        self.assertEqual(len(self.client.get(url, {'min_price': 400, 'max_price': 500}).json()), 1)
        self.assertEqual(len(self.client.get(url, {'tags': 'Юрты'}).json()), 1)
        self.assertEqual(len(self.client.get(url, {'search': 'Бишкек'}).json()), 1)

        invalid = self.client.get(url, {'min_price': 'wrong'})
        self.assertEqual(invalid.status_code, 400)
        reversed_range = self.client.get(url, {'min_price': 900, 'max_price': 100})
        self.assertEqual(reversed_range.status_code, 400)

        ordered = self.client.get(url, {'ordering': 'price'}).json()
        self.assertEqual(ordered[0]['id'], cheap_tour.id)

    def test_destination_filtering_and_search(self):
        url = reverse('destination-list')
        self.assertEqual(len(self.client.get(url, {'region': 'Naryn'}).json()), 1)
        self.assertEqual(len(self.client.get(url, {'tags': 'Озеро'}).json()), 1)
        self.assertEqual(len(self.client.get(url, {'search': 'Son-Kul'}).json()), 1)
        self.assertEqual(len(self.client.get(url, {'region': 'Osh'}).json()), 0)

    def test_region_search_and_ordering(self):
        Region.objects.create(name='Osh', name_ky='Ош', location_count=7)
        response = self.client.get(reverse('region-list'), {'search': 'Ош'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['name'] for item in response.json()], ['Osh'])

    def test_booking_list_and_detail_are_private(self):
        booking = Booking.objects.create(
            tour=self.tour,
            guest_name='Гость',
            email='guest@example.com',
            guests=1,
        )
        list_url = reverse('booking-list')
        detail_url = reverse('booking-detail', args=[booking.id])

        # Anonymous users cannot read bookings.
        self.assertEqual(self.client.get(list_url).status_code, 403)
        self.assertEqual(self.client.get(detail_url).status_code, 403)

        # Authenticated non-staff users cannot read bookings either.
        guest_user = User.objects.create_user(username='guest', password='guest-password-123')
        self.client.force_login(guest_user)
        self.assertEqual(self.client.get(list_url).status_code, 403)

        # Staff can read bookings via the API.
        staff_user = User.objects.create_user(username='staff', password='staff-password-123', is_staff=True)
        self.client.force_login(staff_user)
        list_response = self.client.get(list_url)
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(len(list_response.json()), 1)
        self.assertEqual(self.client.get(detail_url).status_code, 200)

        # No updates or deletions through the public API.
        self.assertEqual(self.client.patch(detail_url, {'guests': 3}, content_type='application/json').status_code, 405)
        self.assertEqual(self.client.delete(detail_url).status_code, 405)

    def test_token_authentication(self):
        staff_user = User.objects.create_user(username='manager', password='manager-password-123', is_staff=True)
        response = self.client.post(
            reverse('api-token'),
            data={'username': 'manager', 'password': 'manager-password-123'},
        )
        self.assertEqual(response.status_code, 200)
        token = response.json()['token']
        self.assertTrue(Token.objects.filter(user=staff_user, key=token).exists())

        self.client.logout()
        authorized = self.client.get(reverse('booking-list'), HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(authorized.status_code, 200)

    def test_booking_creation_is_rate_limited(self):
        cache.clear()
        allowed_requests, _ = ScopedRateThrottle().parse_rate(
            api_settings.DEFAULT_THROTTLE_RATES['booking']
        )
        for _ in range(allowed_requests):
            response = self.client.post(
                reverse('booking-list'),
                data=self.booking_payload(),
                content_type='application/json',
            )
            self.assertEqual(response.status_code, 201)
        throttled = self.client.post(
            reverse('booking-list'),
            data=self.booking_payload(),
            content_type='application/json',
        )
        self.assertEqual(throttled.status_code, 429)

    def test_health_check(self):
        response = self.client.get(reverse('health-check'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok', 'database': 'ok'})

    def test_home_page_renders(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '/api/tours/')
        self.assertContains(response, '/api/bookings/')


class ConfigTests(TestCase):
    def test_load_dotenv_handles_bom_comments_and_quotes(self):
        key = 'KT_TEST_DOTENV_VALUE'
        self.addCleanup(os.environ.pop, key, None)
        os.environ.pop(key, None)

        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / '.env'
            env_file.write_text(
                '# comment\r\n\r\n'
                f'{key}="secret-from-file"\r\n',
                encoding='utf-8-sig',
            )
            load_dotenv(env_file)

        self.assertEqual(os.environ.get(key), 'secret-from-file')

    def test_load_dotenv_does_not_override_os_environment(self):
        key = 'KT_TEST_DOTENV_OVERRIDE'
        self.addCleanup(os.environ.pop, key, None)
        os.environ[key] = 'from-os'

        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / '.env'
            env_file.write_text(f'{key}=from-file\n', encoding='utf-8')
            load_dotenv(env_file)

        self.assertEqual(os.environ.get(key), 'from-os')
