
import asyncio
import aiohttp
import time
from typing import List, Dict, Any, Optional

class AdExchange:
    def __init__(self, dsp_endpoints: List[str], timeout_ms=150):
        self.dsp_endpoints = dsp_endpoints
        self.timeout_ms = timeout_ms / 1000.0  # Convert to seconds
        self.session = None

    async def start(self):
        self.session = aiohttp.ClientSession()

    async def stop(self):
        if self.session:
            await self.session.close()

    async def _call_dsp(self, endpoint: str, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Sends bid request to a single DSP with timeout."""
        try:
            # Flatten request for the simple DSP server if needed, or send as is.
            # Our current DSP server expects a flat JSON structure in the body.
            # Let's adapt the OpenRTB-like request to the DSP's expected format.
            
            dsp_payload = {
                "id": request["id"],
                "app_id": request["app"]["id"],
                "publisher_id": request["app"]["publisher"]["id"],
                "device_os": request["device"]["os"],
                "geo": request["device"]["geo"]["country"],
                "hour_of_day": int(time.localtime(request["timestamp"]).tm_hour)
            }
            
            # Add identity to the request
            dsp_id = f"DSP-{chr(65 + self.dsp_endpoints.index(endpoint))}"
            headers = {"X-DSP-ID": dsp_id}
            
            start_t = time.time()
            async with self.session.post(endpoint, json=dsp_payload, headers=headers, timeout=self.timeout_ms) as resp:
                if resp.status == 200:
                    bid_response = await resp.json()
                    latency = (time.time() - start_t) * 1000
                    return {
                        "dsp_url": endpoint,
                        "bid": bid_response, # Expecting {price, bid_id, ...}
                        "latency": latency
                    }
        except asyncio.TimeoutError:
            # print(f"  [Exchange] Timeout from {endpoint}")
            pass
        except Exception as e:
            print(f"  [Exchange] Error calling {endpoint}: {e}")
        
        return None

    async def handle_bid_request(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Broadcasts request to all DSPs and runs First Price Auction."""
        
        # 1. Broadcast to all DSPs
        tasks = [self._call_dsp(url, request) for url in self.dsp_endpoints]
        responses = await asyncio.gather(*tasks)
        
        # Track all bids for visualization
        all_bids = []
        for i, resp in enumerate(responses):
            dsp_id = f"DSP-{chr(65+i)}" # A, B, C...
            if resp:
                all_bids.append({
                    "dsp": dsp_id,
                    "price": resp["bid"]["price"],
                    "algo": resp["bid"].get("algo", "unknown"),
                    "prob": resp["bid"].get("prob", 0.0),
                    "latency": resp["latency"],
                    "status": "VALID"
                })
            else:
                # Mocking the reason for failure for visualization
                reason = "TIMEOUT" if random.random() > 0.5 else "NO_BID"
                all_bids.append({
                    "dsp": dsp_id,
                    "status": reason
                })

        valid_bids = [r for r in responses if r is not None]
        floor = request["imp"][0]["bidfloor"]
        
        auction_result = {
            "bid_request": request,
            "all_bids": all_bids,
            "floor": floor,
            "winner": None
        }

        if not valid_bids:
            return auction_result

        # 2. Run Auction (First Price)
        valid_bids.sort(key=lambda x: x["bid"]["price"], reverse=True)
        winner_resp = valid_bids[0]
        
        if winner_resp["bid"]["price"] < floor:
            return auction_result

        # 3. Construct Winning Response
        winner_bid = winner_resp["bid"]
        # Find the friendly ID for the winner
        winner_dsp_id = next((b["dsp"] for b in all_bids if b["status"] == "VALID" and b["price"] == winner_bid["price"]), "Unknown")
        
        # 4. Notify Winner (Async for performance)
        asyncio.create_task(self._notify_win(winner_resp["dsp_url"], winner_dsp_id, winner_bid["price"]))

        auction_result["winner"] = {
            "dsp": winner_dsp_id,
            "dsp_url": winner_resp["dsp_url"],
            "price": winner_bid["price"],
            "algo": winner_bid.get("algo", "unknown"),
            "bid_id": winner_bid["bid_id"]
        }
        
        return auction_result

    async def _notify_win(self, dsp_url: str, dsp_id: str, price: float):
        """Notifies DSP of a win so it can track budget."""
        try:
            win_url = dsp_url.replace("/bid", "/win")
            async with self.session.post(win_url, json={"dsp_id": dsp_id, "price": price}, timeout=0.1) as resp:
                pass
        except:
            pass
