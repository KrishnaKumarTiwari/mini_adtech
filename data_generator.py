import numpy as np
import pandas as pd
import random
import os

def generate_synthetic_data(num_samples=100000, output_file='bid_requests.csv'):
    """
    Generates synthetic bid request data.
    
    Features:
    - app_id: Categorical (High Cardinality)
    - publisher_id: Categorical (High Cardinality)
    - device_os: Categorical (Low Cardinality: Android, iOS)
    - geo: Categorical (Medium Cardinality)
    - hour_of_day: Numerical (0-23)
    
    Target:
    - click: Binary (0 or 1)
    """
    print(f"Generating {num_samples} samples...")
    
    # Random seeds for reproducibility
    np.random.seed(42)
    random.seed(42)

    # 1. Feature Generation
    app_ids = [f'app_{i}' for i in range(50)] + ['candy_crush'] # Added Candy Crush
    pub_ids = [f'pub_{i}' for i in range(100)] # 100 Publishers
    geos = ['US', 'UK', 'CA', 'IN', 'JP', 'DE', 'FR', 'BR', 'MX', 'AU']
    os_types = ['Android', 'iOS']
    
    # Generate random indices
    app_idx = np.random.randint(0, len(app_ids), num_samples)
    pub_idx = np.random.randint(0, len(pub_ids), num_samples)
    geo_idx = np.random.randint(0, len(geos), num_samples)
    os_idx = np.random.randint(0, len(os_types), num_samples)
    hours = np.random.randint(0, 24, num_samples)

    # DataFrame construction
    df = pd.DataFrame({
        'app_id': [app_ids[i] for i in app_idx],
        'publisher_id': [pub_ids[i] for i in pub_idx],
        'geo': [geos[i] for i in geo_idx],
        'device_os': [os_types[i] for i in os_idx],
        'hour_of_day': hours
    })

    # 2. Logic for "True" Clicks (The "Ground Truth")
    # We want to create non-linear interactions that Deep Learning models capture better.
    # Logic:
    # - US & iOS & Hour 18-22 -> High CTR
    # - IN & Android & Hour 8-10 -> Medium CTR
    # - candy_crush -> High CTR (Swiggy ads work well here!)
    # - Everything else -> Low CTR noise
    
    # Base probability (low noise)
    base_prob = 0.05 
    
    logits = np.ones(num_samples) * np.log(base_prob / (1 - base_prob))
    
    # Vectorized adjustments
    # Interaction 1: US + iOS + Evening
    mask1 = (df['geo'] == 'US') & (df['device_os'] == 'iOS') & (df['hour_of_day'] >= 18) & (df['hour_of_day'] <= 22)
    logits[mask1] += 2.0
    
    # Interaction 2: IN + Android + Morning
    mask2 = (df['geo'] == 'IN') & (df['device_os'] == 'Android') & (df['hour_of_day'] >= 8) & (df['hour_of_day'] <= 10)
    logits[mask2] += 1.5

    # Interaction 3: Candy Crush -> Swiggy Audience
    mask3 = (df['app_id'] == 'candy_crush')
    logits[mask3] += 2.5
    
    # Convert logits to probabilities (Sigmoid)
    probs = 1 / (1 + np.exp(-logits))
    
    # Sample outcomes
    clicks = np.random.rand(num_samples) < probs
    df['click'] = clicks.astype(int)
    
    print(f"Data generated. Average CTR: {df['click'].mean():.4f}")
    
    # Save
    df.to_csv(output_file, index=False)
    print(f"Saved to {output_file}")
    
if __name__ == "__main__":
    generate_synthetic_data()
