# Walkthrough: Mini AdTech Visual Dashboard

I have successfully implemented both a publisher-specific floor price system and a real-time visual dashboard for the Mini AdTech ecosystem.

## Key Accomplishments

### 1. Publisher-Specific Floor Prices
I updated the SSP (`ssp.py`) to support specific bid floors for different publishers. 
- **Premium Publishers**: higher floors (e.g., `pub_1`: $1.50).
- **Default Publishers**: lower floors ($0.10).

### 2. Real-Time Dashboard
I built a full-stack dashboard to monitor the simulation:
- **Backend**: A FastAPI server (`dashboard_server.py`) using WebSockets to stream auction events.
- **Frontend**: A modern React/Vite application with real-time charts and logs.

## Visual Verification

### DSP Strategy Control
You can now manage each DSP's bidding strategy in real-time:
1. **Dynamic Budgets**: Increase a DSP's budget to keep its DNN models active.
2. **Bid Shading**: Optimize 1st-price bids to maximize profit.
3. **Pacing Visualization**: Green spend bars show how close each DSP is to its throttle point.

![Final Dashboard View](media/final_dashboard_view.png)

### Selective Bidding (Intelligence)
The DNN model is now more **selective**:
- It identifies **Premium Users** (e.g., India + Android) and bids aggressively.
- It **throttles** automatically when the budget hits 98%, switching to the cheaper Logistic Regression model.

![Deep-Dive Auction Flow](media/auction_flow.png)

### LinkedIn / Social Media Reel
A high-quality 20-second capture showing a mix of DNN (`deep_learning_onnx`) and Logistic Regression wins across multiple DSPs.

![RTB Auction Flow Reel](media/rtb_reel.webp)

## How to Run
1. **Start DSP**: `python3 -m uvicorn dsp_server:app --port 8000`
2. **Start Dashboard Backend**: `python3 -m uvicorn dashboard_server:app --port 8001`
3. **Start Frontend**: `cd dashboard && npm run dev`
4. **Open Browser**: Go to `http://localhost:3000` and click **"Start Simulation"**.
