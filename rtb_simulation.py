import asyncio
import random
import json

# --- Component Definitions ---

class DSP:
    def __init__(self, name, bid_strategy, latency_range):
        self.name = name
        self.bid_strategy = bid_strategy
        self.latency_range = latency_range

    async def bid(self, bid_request):
        """Simulates RTBD (Real-Time Bidding Decision) inside a DSP."""
        print(f"  [{self.name}] Processing request...")
        
        # Simulate network/processing latency
        latency = random.randint(*self.latency_range) / 1000.0
        await asyncio.sleep(latency)
        
        # Internal Logic: Predict CTR & Calculate Bid
        ctr = self.bid_strategy['ctr']
        bid_price = self.bid_strategy['price']
        
        print(f"  [{self.name}] Predicted CTR: {ctr*100}% -> Bid: ${bid_price:.2f} (Latency: {latency*1000:.0f}ms)")
        
        return {
            "dsp": self.name,
            "bid": bid_price,
            "latency": latency
        }

class AdExchange:
    def __init__(self, dsps, timeout_ms=100):
        self.dsps = dsps
        self.timeout_ms = timeout_ms / 1000.0

    async def run_auction(self, bid_request):
        print(f"\n[Step 2] Exchange -> DSPs (RTB Begins, Timeout: {self.timeout_ms*1000}ms)")
        
        # Using wait_for on individual tasks is good, but let's be explicit about tasks
        # to ensure proper cleanup and avoid "coroutine never awaited" warnings if we drop them.
        
        async def call_dsp(dsp):
            try:
                # Wrap with timeout
                return await asyncio.wait_for(dsp.bid(bid_request), timeout=self.timeout_ms)
            except asyncio.TimeoutError:
                print(f"  [{dsp.name}] ❌ TIMED OUT (> {self.timeout_ms*1000}ms)")
                return None
            except Exception as e:
                print(f"  [{dsp.name}] ❌ ERROR: {e}")
                return None

        # Execute all concurrently
        responses = await asyncio.gather(*[call_dsp(dsp) for dsp in self.dsps])

        # Filter out None (timed out or error)
        valid_bids = [r for r in responses if r is not None]
        
        print("\n[Step 4] Exchange Runs Auction")
        if not valid_bids:
            return None

        # First Price Auction: Highest Bid Wins
        winner = max(valid_bids, key=lambda x: x['bid'])
        
        # Check floor price
        if winner['bid'] < bid_request['floor_price']:
            print(f"  Highest bid ${winner['bid']:.2f} is below floor ${bid_request['floor_price']:.2f}. No Winner.")
            return None
            
        return winner

class SSP:
    def __init__(self, exchange):
        self.exchange = exchange

    async def create_ad_request(self):
        # Request Payload
        req = {
            "app_id": "news_app",
            "user_geo": "IN",
            "device": "android",
            "floor_price": 0.30
        }
        
        print(f"[Step 1] Publisher -> SSP -> Exchange")
        print(json.dumps(req, indent=2))
        
        winner = await self.exchange.run_auction(req)
        
        print("\n[Step 5] Response Flows Back")
        if winner:
            print(f"  🎉 WINNER: {winner['dsp']} with Bid: ${winner['bid']:.2f}")
            print(f"  Publisher gets paid: ${winner['bid']:.2f}")
            print(f"  User sees ad from: {winner['dsp']}")
        else:
            print("  😞 Unfilled Impression.")


# --- Simulation Scenario ---

async def main():
    print("="*60)
    print("🎬 Scenario: News App, Swiggy Ad, Multi-DSP Auction")
    print("="*60)
    
    # 1. Setup DSPs
    # DSP-A: Conservative, Fast
    dsp_a = DSP("DSP-A", bid_strategy={'ctr': 0.005, 'price': 0.35}, latency_range=(20, 50))
    
    # DSP-B: Swiggy's DSP, Highly Aggressive, Average Speed
    dsp_b = DSP("DSP-B", bid_strategy={'ctr': 0.009, 'price': 0.55}, latency_range=(40, 80))
    
    # DSP-C: Slow Infrastructure, Times out
    dsp_c = DSP("DSP-C", bid_strategy={'ctr': 0.008, 'price': 0.60}, latency_range=(150, 200))
    
    # 2. Setup Exchange
    exchange = AdExchange(dsps=[dsp_a, dsp_b, dsp_c], timeout_ms=100)
    
    # 3. Setup SSP
    ssp = SSP(exchange)
    
    # 4. Run Flow
    await ssp.create_ad_request()

if __name__ == "__main__":
    asyncio.run(main())
