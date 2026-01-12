
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def simulate_ctr_scenarios():
    print("--- DSP Scenario Simulation: Optimizing CTR ---")
    
    # 1. Scenario: Frequency Capping (Fatigue)
    # As views increase, probability of click decreases exponentially
    views = np.arange(1, 15)
    base_ctr = 0.05
    fatigue_ctr = base_ctr * np.exp(-0.3 * (views - 1))
    
    print("\nScenario: User Fatigue (Frequency Capping)")
    for v, c in zip(views[:5], fatigue_ctr[:5]):
        print(f"  View {v}: Estimated CTR = {c:.4f}")
    
    # 2. Scenario: Contextual Relevance (Lunch Time Spike)
    # Food ads perform better between 11:00 and 13:00
    hours = np.arange(0, 24)
    generic_ctr = 0.01 + 0.005 * np.sin(hours * (2 * np.pi / 24)) # Slight daily wave
    food_ad_ctr = generic_ctr.copy()
    food_ad_ctr[11:14] *= 4.0 # 4x spike during lunch
    
    print("\nScenario: Contextual Relevance (Food Ads at Lunch)")
    print(f"  10:00 AM CTR: {food_ad_ctr[10]:.4f}")
    print(f"  12:00 PM CTR: {food_ad_ctr[12]:.4f} (LUNCH SPIKE)")
    print(f"  15:00 PM CTR: {food_ad_ctr[15]:.4f}")

    # 3. Recommendations for DSPs
    print("\n--- Summary: How to make CTR better? ---")
    print("1. Implement Real-time Frequency Counters in the Bidder.")
    print("2. Layer 'Contextual Multipliers' on top of your DNN scores.")
    print("3. Use 'Wide & Deep' models to capture both general trends and specific user-ad 'memorized' successes.")

if __name__ == "__main__":
    simulate_ctr_scenarios()
