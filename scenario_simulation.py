import requests
import json
import time

# Simulation Configuration
DSP_URL = "http://localhost:8000"

def simulate_flow():
    print("="*60)
    print("🎬 SCENARIO: Swiggy Ad on Candy Crush")
    print("="*60)

    # Step 1: User Action
    print("\n[Step 1] User opens 'Candy Crush' (Mobile Game)...")
    time.sleep(1)

    # Step 2: SSP Ad Request
    # Constructing a request that matches our "High Probability" logic
    # app_id='candy_crush' (Good for Swiggy)
    # geo='IN' (Swiggy is Indian)
    # device_os='Android' (Common in IN)
    # hour=19 (Dinner time! High conversion chance)
    
    ad_request = {
        "id": "req_candy_12345",
        "app_id": "candy_crush",
        "publisher_id": "pub_0", # Arbitrary pub ID
        "device_os": "Android",
        "geo": "IN",
        "hour_of_day": 19
    }
    
    print("\n[Step 2] SSP creates Ad Request:")
    print(json.dumps(ad_request, indent=2))
    time.sleep(1)
    
    # Step 3: DSP Bidding
    print("\n[Step 3] Broadcasting to DSPs...")
    
    try:
        # We query the "Deep Learning" endpoint as it's the smart one
        response = requests.post(f"{DSP_URL}/bid/deep", json=ad_request)
        bid = response.json()
        
        print(f" -> Sending to Swiggy DSP ({DSP_URL}/bid/deep)...")
        time.sleep(0.5)
        
        # Step 4: Decision
        print("\n[Step 4] Swiggy DSP Response:")
        print(json.dumps(bid, indent=2))
        
        if bid['price'] > 1.0: # Arbitrary "Win" threshold (Lowered for demo)
            print("\n✅ WINNER! Swiggy bids high ($" + str(round(bid['price'], 2)) + ") due to high conversion probability.")
            
            # Step 5: Impression & Conversion
            print("\n[Step 5] Ad Rendered: 'Hungry? Order from Swiggy!'")
            time.sleep(1)
            print("[Step 6] User Clicks! (Conversion tracked)")
            
        else:
            print("\n❌ LOST. Bid too low.")

    except Exception as e:
        print(f"\n❌ ERROR: DSP not reachable. Is the server running? ({e})")

if __name__ == "__main__":
    simulate_flow()
