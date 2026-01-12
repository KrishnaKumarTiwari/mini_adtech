import hashlib
import random
import pandas as pd
import numpy as np

def get_experiment_group(user_id, salt="v1"):
    """
    Deterministically maps a user_id to a group using hashing.
    """
    hash_input = f"{user_id}:{salt}".encode()
    hash_val = int(hashlib.md5(hash_input).hexdigest(), 16)
    bucket = hash_val % 100
    
    if bucket < 50:
        return "CONTROL" # (Model A)
    else:
        return "TREATMENT" # (Model B)

def run_ab_test_simulation(num_requests=10000):
    print(f"--- Running A/B Test Simulation ({num_requests} requests) ---")
    
    results = {
        "CONTROL": {"wins": 0, "clicks": 0, "spend": 0.0},
        "TREATMENT": {"wins": 0, "clicks": 0, "spend": 0.0}
    }
    
    for i in range(num_requests):
        user_id = f"user_{random.randint(1, 100000)}"
        group = "CONTROL" if (int(hashlib.md5(f"{user_id}:v1".encode()).hexdigest(), 16) % 100) < 50 else "TREATMENT"
        
        # Simulate Win Rate (Treatment is slightly better)
        win_prob = 0.10 if group == "CONTROL" else 0.12
        won = random.random() < win_prob
        
        if won:
            results[group]["wins"] += 1
            # Simulate CTR (Treatment is significantly better)
            ctr_prob = 0.01 if group == "CONTROL" else 0.015
            clicked = random.random() < ctr_prob
            
            if clicked:
                results[group]["clicks"] += 1
            
            # Simulate Spend (Fixed bid for simplicity)
            results[group]["spend"] += 0.50
            
    # Calculate Metrics
    for group, data in results.items():
        data["ctr"] = (data["clicks"] / data["wins"]) if data["wins"] > 0 else 0
        data["ecpm"] = (data["clicks"] * 10.0 / data["wins"] * 1000) if data["wins"] > 0 else 0 # Dummy eCPM
        
    print("\nResults:")
    df_results = pd.DataFrame(results).T
    print(df_results[['wins', 'clicks', 'ctr']])
    
    # Significance Check (Simple heuristic)
    lift = (results["TREATMENT"]["ctr"] - results["CONTROL"]["ctr"]) / results["CONTROL"]["ctr"]
    print(f"\nObserved Lift in CTR: {lift:.1%}")
    
    if lift > 0.05:
        print("Conclusion: TREATMENT (Model B) shows significant improvement! Proceeding to rollout.")
    else:
        print("Conclusion: No significant lift observed. Stick with CONTROL.")

if __name__ == "__main__":
    run_ab_test_simulation()
