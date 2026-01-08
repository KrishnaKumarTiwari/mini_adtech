
import asyncio
import uuid
import random
import time
from typing import Dict, Any

class SSP:
    def __init__(self, exchange, name="MiniSSP"):
        self.exchange = exchange
        self.name = name
        # Publisher-specific floor prices
        self.publisher_floors = {
            "pub_1": 1.50,  # Premium publisher
            "pub_10": 1.00,
            "pub_20": 0.80,
            "pub_30": 0.50,
        }
        self.default_floor = 0.10

    def _generate_bid_request(self) -> Dict[str, Any]:
        """Generates a random bid request similar to OpenRTB."""
        pub_id = f"pub_{random.randint(1, 50)}"
        floor_price = self.publisher_floors.get(pub_id, self.default_floor)

        return {
            "id": str(uuid.uuid4()),
            "at": 1, # Auction Type: 1 = First Price
            "imp": [{
                "id": "1",
                "banner": {"w": 320, "h": 50},
                "bidfloor": floor_price
            }],
            "app": {
                "id": random.choice(["news_app", "game_app", "social_app"]),
                "publisher": {"id": pub_id}
            },
            "device": {
                "os": random.choice(["android", "ios"]),
                "geo": {"country": "US"}
            },
            "user": {
                "id": f"user_{random.randint(1000, 9999)}"
            },
            "timestamp": time.time()
        }

    async def simulate_traffic(self, num_requests=10, interval=0.1, on_event=None):
        """
        Simulates a stream of ad requests.
        :param on_event: A async callback function(event_type, data) to report real-time stats.
        """
        print(f"[{self.name}] Starting traffic simulation: {num_requests} requests.")
        
        results = {
            "requests": 0,
            "filled": 0,
            "total_revenue": 0.0,
            "errors": 0
        }

        for i in range(num_requests):
            req = self._generate_bid_request()
            results["requests"] += 1
            
            try:
                # Send to Exchange
                auction_result = await self.exchange.handle_bid_request(req)
                
                if auction_result and auction_result.get("winner"):
                    # Winner found
                    winner = auction_result["winner"]
                    price = winner["price"]
                    algo = winner["algo"]
                    results["filled"] += 1
                    results["total_revenue"] += price
                    if on_event:
                        await on_event("FILLED", {
                            "req_id": i+1,
                            "price": price,
                            "algo": algo,
                            "timestamp": time.time(),
                            "publisher_id": req["app"]["publisher"]["id"],
                            "auction_details": auction_result
                        })
                    print(f"[{self.name}] Req {i+1}: FILLED request by {algo} for ${price:.2f}")
                else:
                    if on_event:
                        await on_event("UNFILLED", {
                            "req_id": i+1,
                            "timestamp": time.time(),
                            "publisher_id": req["app"]["publisher"]["id"],
                            "auction_details": auction_result
                        })
                    print(f"[{self.name}] Req {i+1}: UNFILLED")

            
            except Exception as e:
                if on_event:
                     await on_event("ERROR", {"req_id": i+1, "error": str(e)})
                print(f"[{self.name}] Req {i+1}: ERROR - {e}")
                results["errors"] += 1
                
            await asyncio.sleep(interval)
            
        print(f"[{self.name}] Simulation Completed. Summary: {results}")
        return results
