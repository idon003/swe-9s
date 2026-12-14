from rest_framework.test import APITestCase

from accounts.models import CustomUser
from drivers.models import Driver


class VehicleTests(APITestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_user(
            "adm@c.com", "pass12345", user_type="admin", is_staff=True)
        d = Driver(email="d@c.com", user_type="driver", government_id="1",
                   driving_license_code="L9", address="x")
        d.set_password("pass12345")
        d.save()
        self.driver = d

    def payload(self, plate="CC333"):
        return {"model": "Scania", "year": 2021, "license_plate": plate,
                "sitting_capacity": 3, "mileage": 100.0, "fuel_amount": 50.0,
                "driver_id": self.driver.pk}

    def test_admin_creates_vehicle_with_driver(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/vehicles/create/", self.payload(), format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["driver"]["id"], self.driver.pk)

    def test_license_plate_is_unique(self):
        self.client.force_authenticate(self.admin)
        self.client.post("/api/vehicles/create/", self.payload(), format="json")
        r = self.client.post("/api/vehicles/create/", self.payload(), format="json")
        self.assertEqual(r.status_code, 400)

    def test_non_admin_cannot_list(self):
        u = CustomUser.objects.create_user("u@c.com", "pass12345", user_type="client")
        self.client.force_authenticate(u)
        self.assertEqual(self.client.get("/api/vehicles/").status_code, 403)
