
import asyncio
import subprocess
import time
import requests
import sys
from ssp import SSP
from ad_exchange import AdExchange

DSP_PORT = 8000
DSP_URL = f"http://localhost:{DSP_PORT}/bid"
HEALTH_URL = f"http://localhost:{DSP_PORT}/health"

async def wait_for_server():
    """Waits for DSP server to be ready."""
    print("Waiting for DSP server...")
    for _ in range(20):
        try:
            resp = requests.get(HEALTH_URL)
            if resp.status_code == 200:
                print("DSP Server is ready!")
                return True
        except requests.exceptions.ConnectionError:
            pass
        time.sleep(1)
    return False

async def main():
    print("🚀 Starting Mini AdTech Ecosystem Simulation")
    
    # 1. Start DSP Server
    print(f"Starting DSP Server on port {DSP_PORT}...")
    # Using sys.executable to ensure we use the same python environment
    dsp_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "dsp_server:app", "--port", str(DSP_PORT), "--log-level", "error"]
    )
    
    try:
        if not await wait_for_server():
            print("❌ DSP Server failed to start.")
            return

        # 2. Setup Exchange
        exchange = AdExchange(dsp_endpoints=[DSP_URL])
        await exchange.start()
        
        # 3. Setup SSP
        ssp = SSP(exchange, name="NewsAppSSP")
        
        # 4. Run Simulation
        print("\n--- 🏁 Simulation Start ---")
        results = await ssp.simulate_traffic(num_requests=20, interval=0.05)
        print("--- 🛑 Simulation End ---\n")
        
        # 5. Summary
        print("📊 Final Results:")
        print(f"  Requests sent: {results['requests']}")
        print(f"  Filled:        {results['filled']}")
        print(f"  Fill Rate:     {(results['filled']/results['requests'])*100:.1f}%")
        print(f"  Total Spend:   ${results['total_revenue']:.2f}")

    finally:
        # Cleanup
        if 'exchange' in locals():
            await exchange.stop()
        
        print("\nStopping DSP Server...")
        dsp_process.terminate()
        dsp_process.wait()
        print("Done.")

if __name__ == "__main__":
    asyncio.run(main())
