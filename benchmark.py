from locust import HttpUser, task, between
import random
import json

class DSPUser(HttpUser):
    wait_time = between(0.01, 0.1) # Simulate high frequency requests

    def on_start(self):
        # Pre-load some IDs to query
        self.app_ids = [f'app_{i}' for i in range(50)]
        self.pub_ids = [f'pub_{i}' for i in range(100)]
        self.geos = ['US', 'UK', 'CA', 'IN', 'JP', 'DE', 'FR', 'BR', 'MX', 'AU']
        self.os_types = ['Android', 'iOS']
    
    @task(3)
    def bid_deep(self):
        payload = {
            "id": f"req_{random.randint(1000, 99999)}",
            "app_id": random.choice(self.app_ids),
            "publisher_id": random.choice(self.pub_ids),
            "device_os": random.choice(self.os_types),
            "geo": random.choice(self.geos),
            "hour_of_day": random.randint(0, 23)
        }
        self.client.post("/bid/deep", json=payload)

    @task(1)
    def bid_classic(self):
        payload = {
            "id": f"req_{random.randint(1000, 99999)}",
            "app_id": random.choice(self.app_ids),
            "publisher_id": random.choice(self.pub_ids),
            "device_os": random.choice(self.os_types),
            "geo": random.choice(self.geos),
            "hour_of_day": random.randint(0, 23)
        }
        self.client.post("/bid/classic", json=payload)
