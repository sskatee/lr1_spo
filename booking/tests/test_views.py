from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from booking.models import Equipment, Reservation


class BookingAccessTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user("owner", password="pass-12345")
        self.other = User.objects.create_user("other", password="pass-12345")
        self.eq = Equipment.objects.create(
            name="Проектор", inventory_number="PR-001", is_active=True
        )
        start = timezone.make_aware(datetime(2026, 11, 12, 9, 0))
        self.item = Reservation.objects.create(
            equipment=self.eq, user=self.owner,
            start=start, end=start + timedelta(hours=1),
            purpose="Лекция", confirmed=True, is_cancelled=False
        )

    # --- Обучающие (шаг 5) ---
    def test_other_user_cannot_open_edit_form(self):
        self.client.force_login(self.other)
        url = reverse("reservation_edit", args=[self.item.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_owner_can_open_edit_form(self):
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse("reservation_edit", args=[self.item.pk])
        )
        self.assertEqual(response.status_code, 200)

    # --- Самостоятельно: отмена (задание 1) ---
    def test_owner_can_cancel_own_reservation(self):
        self.client.force_login(self.owner)
        url = reverse("reservation_cancel", args=[self.item.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertTrue(self.item.is_cancelled)
        # запись не удалена из БД
        self.assertTrue(Reservation.objects.filter(pk=self.item.pk).exists())

    def test_other_user_cannot_cancel(self):
        self.client.force_login(self.other)
        url = reverse("reservation_cancel", args=[self.item.pk])
        response = self.client.post(url)
        self.item.refresh_from_db()
        self.assertFalse(self.item.is_cancelled)
        self.assertEqual(response.status_code, 404)  # get_object_or_404 по user

    # --- Самостоятельно: фильтрация (задание 2) ---
    def test_filter_by_equipment_returns_only_matching(self):
        eq2 = Equipment.objects.create(
            name="Колонка", inventory_number="SP-001", is_active=True
        )
        start2 = timezone.make_aware(datetime(2026, 11, 13, 9, 0))
        Reservation.objects.create(
            equipment=eq2, user=self.owner,
            start=start2, end=start2 + timedelta(hours=1),
            purpose="Репетиция", confirmed=True, is_cancelled=False
        )
        self.client.force_login(self.owner)
        url = reverse("reservation_list") + f"?equipment={self.eq.pk}"
        response = self.client.get(url)
        content = response.content.decode()
        self.assertIn("Лекция", content)
        self.assertNotIn("Репетиция", content)

    def test_filter_does_not_leak_other_user_data(self):
        start2 = timezone.make_aware(datetime(2026, 11, 14, 9, 0))
        Reservation.objects.create(
            equipment=self.eq, user=self.other,
            start=start2, end=start2 + timedelta(hours=1),
            purpose="Чужая", confirmed=True, is_cancelled=False
        )
        self.client.force_login(self.owner)
        url = reverse("reservation_list") + f"?equipment={self.eq.pk}"
        response = self.client.get(url)
        self.assertNotIn("Чужая", response.content.decode())

    # --- Самостоятельно: негативные HTTP (задание 3) ---
    def test_get_delete_does_not_delete(self):
        self.client.force_login(self.owner)
        url = reverse("reservation_delete", args=[self.item.pk])
        response = self.client.get(url)  # @require_POST → 405
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Reservation.objects.filter(pk=self.item.pk).exists())

    def test_invalid_interval_via_view_creates_nothing(self):
        self.client.force_login(self.owner)
        before = Reservation.objects.count()
        data = {
            "equipment": self.eq.pk,
            "start": "2026-11-20T12:00",
            "end": "2026-11-20T10:00",   # end < start
            "purpose": "Ошибка",
        }
        response = self.client.post(reverse("reservation_create"), data)
        self.assertEqual(response.status_code, 200)  # форма с ошибкой
        self.assertEqual(Reservation.objects.count(), before)
        self.assertContains(response, "Конец должен быть позже начала")

    def test_overlapping_via_view_rejected(self):
        self.client.force_login(self.owner)
        before = Reservation.objects.count()
        data = {
            "equipment": self.eq.pk,
            "start": "2026-11-12T09:30",
            "end": "2026-11-12T10:30",
            "purpose": "Конфликт",
        }
        response = self.client.post(reverse("reservation_create"), data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.count(), before)
        self.assertContains(response, "уже забронировано")