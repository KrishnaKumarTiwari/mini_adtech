import pandas as pd
import numpy as np
import json
import os

def calculate_psi(expected, actual, buckets=10):
    """
    Calculates the Population Stability Index (PSI).
    PSI = sum((Actual % - Expected %) * ln(Actual % / Expected %))
    """
    def scale_range(data, bins):
        counts, _ = np.histogram(data, bins=bins, range=(0, 1))
        return counts / len(data)

    # For categorical features, we use value counts
    if expected.dtype == 'object' or len(np.unique(expected)) < buckets:
        # Get unique values from both or use a predefined set
        all_vals = np.unique(np.concatenate([expected, actual]))
        expected_percents = expected.value_counts(normalize=True).reindex(all_vals, fill_value=0.0001).values
        actual_percents = actual.value_counts(normalize=True).reindex(all_vals, fill_value=0.0001).values
    else:
        # For numerical features, we use histograms
        # Here we assume it's things like hour_of_day (0-23)
        bins = np.linspace(min(expected.min(), actual.min()), max(expected.max(), actual.max()), buckets + 1)
        expected_percents = np.histogram(expected, bins=bins)[0] / len(expected)
        actual_percents = np.histogram(actual, bins=bins)[0] / len(actual)
        # Avoid division by zero
        expected_percents = np.where(expected_percents == 0, 0.0001, expected_percents)
        actual_percents = np.where(actual_percents == 0, 0.0001, actual_percents)

    psi_value = np.sum((actual_percents - expected_percents) * np.log(actual_percents / expected_percents))
    return psi_value

def check_drift():
    print("--- AdTech Model Monitoring: Drift Detection ---")
    
    # 1. Load Reference Data (Training Data)
    if not os.path.exists('bid_requests.csv'):
        print("Error: bid_requests.csv not found. Please run data_generator.py first.")
        return
    
    df_ref = pd.read_csv('bid_requests.csv')
    print(f"Loaded reference data: {len(df_ref)} samples.")

    # 2. Simulate Production Data (with intentional drift)
    # Let's say we have a sudden surge in traffic from 'IN' and 'Android'
    num_prod = 5000
    df_prod = df_ref.sample(num_prod).copy()
    
    # Intentional Drift: Shift Geo distribution
    # Change some US/UK to JP/IN
    df_prod.loc[df_prod.sample(frac=0.4).index, 'geo'] = 'JP' 
    df_prod.loc[df_prod.sample(frac=0.2).index, 'device_os'] = 'Android'

    # 3. Calculate PSI for key features
    features_to_monitor = ['geo', 'device_os', 'hour_of_day']
    
    for feat in features_to_monitor:
        psi = calculate_psi(df_ref[feat], df_prod[feat])
        status = "OK"
        if psi > 0.1 and psi <= 0.2:
            status = "WARNING (Slight Drift)"
        elif psi > 0.2:
            status = "CRITICAL (Significant Drift)"
        
        print(f"Feature: {feat:<12} | PSI: {psi:.4f} | Status: {status}")

    # 4. Check Prediction Drift (if we had predictions)
    # For simulation, let's just compare mean clicks (CTR)
    ref_ctr = df_ref['click'].mean()
    prod_ctr = df_prod['click'].mean() # This will likely change due to shifted features
    
    print("\n--- Calibration / Prediction Health ---")
    print(f"Reference CTR: {ref_ctr:.4f}")
    print(f"Production CTR: {prod_ctr:.4f}")
    
    drift_pct = abs(prod_ctr - ref_ctr) / ref_ctr
    if drift_pct > 0.2:
        print(f"ALERT: CTR has drifted by {drift_pct:.1%}! Model may need retraining.")

if __name__ == "__main__":
    check_drift()
