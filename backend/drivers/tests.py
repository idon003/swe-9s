from rest_framework.test import APITestCase

from accounts.models import CustomUser
from drivers.models import Driver, Route


def make_driver(email, code):
    d = Driver(email=email, user_type="driver", government_id="1",
               driving_license_code=code, address="x")
    d.set_password("pass12345")
    d.save()
    return d


class RouteWorkflowTests(APITestCase):
    def setUp(self):
        self.client_user = CustomUser.objects.create_user(
            "c@c.com", "pass12345", user_type="client")
        self.admin = CustomUser.objects.create_user(
            "adm@c.com", "pass12345", user_type="admin", is_staff=True)
        self.driver = make_driver("d@c.com", "L1")
        self.other_driver = make_driver("d2@c.com", "L2")

    def _create_route(self):
        self.client.force_authenticate(self.client_user)
        r = self.client.post("/api/route/create/", {
            "name": "A-B", "description": "d", "start_position": "A",
            "end_position": "B", "latitude": 1.0, "longitude": 2.0,
            "status_route": "completed",   # должно игнорироваться
        }, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return Route.objects.get(pk=r.data["id"])

    def test_new_route_is_awaiting_and_owned_by_client(self):
        route = self._create_route()
        self.assertEqual(route.status_route, "awaiting")
        self.assertEqual(route.client, self.client_user)

    def test_client_cannot_see_awaiting_list(self):
        self._create_route()
        self.assertEqual(self.client.get("/api/route-list-awaiting/").status_code, 403)

    def test_admin_assigns_driver_and_driver_sees_route(self):
        route = self._create_route()
        self.client.force_authenticate(self.admin)
        r = self.client.patch(f"/api/route-assign-driver/{route.pk}/",
                              {"driver_id": self.driver.pk}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        route.refresh_from_db()
        self.assertEqual(route.assigned_driver_id, self.driver.pk)

        self.client.force_authenticate(Driver.objects.get(pk=self.driver.pk))
        r = self.client.get("/api/assigned-routes/")
        self.assertEqual(r.data["count"], 1)

    def test_only_assigned_driver_changes_status(self):
        route = self._create_route()
        route.assigned_driver = self.driver
        route.save()
        url = f"/api/change-route-status/{route.pk}/"

        self.client.force_authenticate(Driver.objects.get(pk=self.other_driver.pk))
        self.assertEqual(
            self.client.patch(url, {"status_route": "active"}, format="json").status_code, 403)

        self.client.force_authenticate(Driver.objects.get(pk=self.driver.pk))
        r = self.client.patch(url, {"status_route": "active"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        route.refresh_from_db()
        self.assertEqual(route.status_route, "active")

    def test_client_sees_only_own_route(self):
        route = self._create_route()
        stranger = CustomUser.objects.create_user("s@c.com", "pass12345", user_type="client")
        self.client.force_authenticate(stranger)
        self.assertEqual(self.client.get(f"/api/route/{route.pk}/").status_code, 403)
        self.client.force_authenticate(self.client_user)
        self.assertEqual(self.client.get(f"/api/route/{route.pk}/").status_code, 200)
