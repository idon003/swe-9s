from datetime import timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from fueling.models import FuelingPersonnel, GasFueling
from maintenance.models import JobAssignment
from vehicles.models import Vehicle


class ReportTests(APITestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_user(
            "adm@c.com", "pass12345", user_type="admin", is_staff=True)
        self.vehicle = Vehicle.objects.create(
            model="Volvo", year=2020, license_plate="AA111", sitting_capacity=2,
            mileage=10, fuel_amount=5)
        self.now = timezone.now()

    def test_report_aggregates_period_data(self):
        person = FuelingPersonnel(email="f@c.com", user_type="fueling")
        person.set_password("pass12345")
        person.save()
        GasFueling.objects.create(
            vehicle=self.vehicle, fueling_person=person, date_and_time=self.now,
            amount_of_fuel=40, image_proof=SimpleUploadedFile("p.jpg", b"x"))
        JobAssignment.objects.create(
            vehicle=self.vehicle, date=self.now, description="oil",
            maintenance_cost=Decimal("100.50"))
        # вне периода — не должно попасть в отчёт
        JobAssignment.objects.create(
            vehicle=self.vehicle, date=self.now - timedelta(days=90),
            description="old", maintenance_cost=Decimal("999"))

        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/report/create/", {
            "vehicle_id": self.vehicle.pk,
            "start_date": (self.now - timedelta(days=1)).isoformat(),
            "end_date": (self.now + timedelta(days=1)).isoformat(),
        }, format="json")
        self.assertEqual(r.status_code, 201, r.data)

        r = self.client.get("/api/report/")
        item = r.data["results"][0]
        self.assertEqual(item["total_fuel"], 40)
        self.assertEqual(item["total_maintenance_cost"], "100.50")

    def test_report_rejects_inverted_period(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/report/create/", {
            "vehicle_id": self.vehicle.pk,
            "start_date": self.now.isoformat(),
            "end_date": (self.now - timedelta(days=1)).isoformat(),
        }, format="json")
        self.assertEqual(r.status_code, 400)

    def test_report_requires_admin(self):
        user = CustomUser.objects.create_user("u@c.com", "pass12345", user_type="client")
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get("/api/report/").status_code, 403)
