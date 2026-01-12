
import requests
import time
import os

def test_hot_swap():
    print("--- Testing Model Hot-Swapping ---")
    
    # 1. Trigger reload via endpoint
    print("Triggering reload via /reload endpoint...")
    try:
        resp = requests.post("http://localhost:8000/reload")
        print(f"Endpoint Response: {resp.json()}")
    except Exception as e:
        print(f"Error calling /reload: {e} (Is the server running?)")

    # 2. Trigger reload via flag file
    print("\nTriggering reload via 'model_reload.flag' file...")
    with open('model_reload.flag', 'w') as f:
        f.write('reload')
    
    print("Flag file created. Waiting 7 seconds for background thread to detect and process...")
    time.sleep(7)
    
    if not os.path.exists('model_reload.flag'):
        print("Success: Flag file was detected and removed by the server.")
    else:
        print("Failure: Flag file still exists. Background thread might not be running.")

if __name__ == "__main__":
    test_hot_swap()
