from datetime import datetime, timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.exceptions import ValidationError
from booking.models import Equipment, Reservation


class ReservationModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="tester", password="Test-pass-123"
        )
        self.eq = Equipment.objects.create(
            name="Ноутбук", inventory_number="NB-001"
        )
        self.start = timezone.make_aware(datetime(2026, 11, 10, 10, 0))
        self.end = self.start + timedelta(hours=2)

    def create_reservation(self, start, end, equipment=None, user=None):
        item = Reservation(
            equipment=equipment or self.eq,
            user=user or self.user,
            start=start,
            end=end,
            purpose="Учебное занятие",
            confirmed=True,
        )
        item.full_clean()
        item.save()
        return item

    # --- Обучающие тесты (шаг 4) ---

    def test_valid_reservation_is_saved(self):
        self.create_reservation(self.start, self.end)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_overlapping_reservation_is_rejected(self):
        self.create_reservation(self.start, self.end)
        with self.assertRaises(ValidationError):
            self.create_reservation(
                self.start + timedelta(minutes=30),
                self.end + timedelta(minutes=30),
            )
        self.assertEqual(Reservation.objects.count(), 1)

    def test_touching_intervals_are_allowed(self):
        self.create_reservation(self.start, self.end)
        self.create_reservation(self.end, self.end + timedelta(hours=1))
        self.assertEqual(Reservation.objects.count(), 2)

    # --- Дополнительные проверки ---

    def test_zero_duration_interval_is_rejected(self):
        """Интервал нулевой длительности запрещён."""
        with self.assertRaises(ValidationError):
            self.create_reservation(self.start, self.start)

    def test_end_before_start_is_rejected(self):
        """Конец раньше начала — ошибка валидации."""
        with self.assertRaises(ValidationError):
            self.create_reservation(self.end, self.start)