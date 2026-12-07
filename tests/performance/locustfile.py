"""NFR-02 workload for the dedicated LabGPU performance environment."""

import os

from gevent.event import Event
from locust import HttpUser, between, events, task
from locust.exception import StopUser


class GpuListUser(HttpUser):
    wait_time = between(0.5, 1.5)
    logged_in_users = 0
    all_logged_in = Event()

    def on_start(self):
        password = os.environ["LABGPU_DEMO_PASSWORD"]
        if not password:
            raise RuntimeError("LABGPU_DEMO_PASSWORD must be set for the performance run")

        headers = {"Accept": "application/json"}
        with self.client.get(
            "/login", headers=headers, name="login: get token", timeout=10, catch_response=True,
        ) as response:
            try:
                token = response.json()["data"]["csrf_token"]
                valid = response.status_code == 200 and isinstance(token, str) and bool(token)
            except (ValueError, KeyError, TypeError):
                valid = False
            if not valid:
                response.failure("Could not get the login CSRF token")
                raise StopUser()

        with self.client.post(
            "/login", headers={**headers, "X-CSRF-Token": token},
            json={"username": "demo", "password": password},
            name="login: sign in", timeout=10, catch_response=True,
        ) as response:
            try:
                valid = response.status_code == 200 and response.json()["data"]["user"]["role"] == "user"
            except (ValueError, KeyError, TypeError):
                valid = False
            if not valid:
                response.failure("Could not establish a demo user session")
                raise StopUser()

        GpuListUser.logged_in_users += 1
        if GpuListUser.logged_in_users == self.environment.parsed_options.num_users:
            self.all_logged_in.set()

    @task
    def list_gpus(self):
        # Only measure the GPU page once every requested user has signed in.
        self.all_logged_in.wait()
        with self.client.get(
            "/gpus", headers={"Accept": "text/html"}, allow_redirects=False,
            name="/gpus", timeout=10, catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.request_meta["name"] = "/gpus (failed)"
                response.failure(f"GET /gpus returned {response.status_code or 'a transport error'}")


@events.test_start.add_listener
def reset_login_gate(environment, **kwargs):
    GpuListUser.logged_in_users = 0
    GpuListUser.all_logged_in.clear()
