from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from booking.models import Equipment, Reservation


class ReservationAPITests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user_a = User.objects.create_user("api-a", password="pass-12345")
        self.user_b = User.objects.create_user("api-b", password="pass-12345")
        self.eq = Equipment.objects.create(
            name="Камера", inventory_number="CM-001", is_active=True
        )
        start = timezone.make_aware(datetime(2026, 12, 1, 10, 0))
        self.r_a = Reservation.objects.create(
            equipment=self.eq, user=self.user_a,
            start=start, end=start + timedelta(hours=1),
            purpose="Съёмка A", confirmed=True, is_cancelled=False
        )
        self.r_b = Reservation.objects.create(
            equipment=self.eq, user=self.user_b,
            start=start + timedelta(days=1),
            end=start + timedelta(days=1, hours=1),
            purpose="Съёмка B", confirmed=True, is_cancelled=False
        )

    # --- Обучающий (шаг 7), адаптированный под непустые данные ---
    def test_authenticated_user_gets_json_array(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("reservation_api"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)

    # --- Самостоятельно (задание 4) ---
    def test_unauthenticated_request_rejected(self):
        response = self.client.get(reverse("reservation_api"))
        # DRF IsAuthenticated → 403 для анонимного пользователя
        self.assertIn(response.status_code, (401, 403))

    def test_json_format_and_fields(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("reservation_api"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        row = data[0]
        for field in ("id", "purpose", "confirmed", "is_cancelled"):
            self.assertIn(field, row)
        self.assertEqual(row["purpose"], "Съёмка A")
        self.assertEqual(row["id"], self.r_a.pk)

    def test_api_does_not_return_other_user_records(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("reservation_api"))
        purposes = [row["purpose"] for row in response.json()]
        self.assertIn("Съёмка A", purposes)
        self.assertNotIn("Съёмка B", purposes)