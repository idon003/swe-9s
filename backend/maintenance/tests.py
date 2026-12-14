from rest_framework.test import APITestCase

from accounts.models import CustomUser
from maintenance.models import MaintenancePersonnel
from vehicles.models import Vehicle


class MaintenancePermissionTests(APITestCase):
    def setUp(self):
        self.vehicle = Vehicle.objects.create(
            model="MAN", year=2019, license_plate="BB222", sitting_capacity=2,
            mileage=1, fuel_amount=1)
        m = MaintenancePersonnel(email="m@c.com", user_type="maintenance")
        m.set_password("pass12345")
        m.save()
        self.mech = m

    def test_mechanic_can_create_job_assignment(self):
        self.client.force_authenticate(self.mech)
        r = self.client.post("/api/job-assignments/create/", {
            "vehicle_id": self.vehicle.pk, "date": "2026-01-01T10:00:00Z",
            "description": "brakes", "maintenance_cost": "50.00"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)

    def test_driver_cannot_access_maintenance(self):
        d = CustomUser.objects.create_user("d@c.com", "pass12345", user_type="driver")
        self.client.force_authenticate(d)
        self.assertEqual(self.client.get("/api/job-assignments/").status_code, 403)
