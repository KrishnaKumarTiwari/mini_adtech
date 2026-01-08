
import json
import joblib
import onnxruntime as ort
import numpy as np
import pandas as pd
from fastapi import FastAPI, Request
from pydantic import BaseModel
import time
import os
import random
from typing import Dict, Any

app = FastAPI(title="Mini AdTech DSP")

# --- Component: Bidding Engine ---

class BiddingEngine:
    def __init__(self):
        print("Loading resources for BiddingEngine...")
        # 1. Load Vocabs
        with open('vocabs.json', 'r') as f:
            self.vocabs = json.load(f)

        # 2. Load LR Model
        self.lr_model = joblib.load('lr_model.joblib')

        # 3. Load ONNX DNN
        sess_options = ort.SessionOptions()
        sess_options.intra_op_num_threads = 1
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.ort_session = ort.InferenceSession("dnn_model.onnx", sess_options)
        
        # --- Advanced State ---
        self.dsp_state = {
            "DSP-A": {"budget": 500.0, "spend": 0.0, "shading": 0.90}, # DNN Focused
            "DSP-B": {"budget": 500.0, "spend": 0.0, "shading": 0.85}, # Balanced
            "DSP-C": {"budget": 500.0, "spend": 0.0, "shading": 0.80}  # Shaded
        }
        self.utility_publishers = [f"pub_{i}" for i in range(40, 51)] # Inventory Variety
        
        print("BiddingEngine Ready.")

    def _map_feature(self, val, col):
        return self.vocabs.get(col, {}).get(str(val), 0)

    def predict_lr(self, request: 'BidRequest') -> float:
        df = pd.DataFrame([{
            'app_id': request.app_id,
            'publisher_id': request.publisher_id,
            'device_os': request.device_os,
            'geo': request.geo,
            'hour_of_day': request.hour_of_day
        }])
        prob = self.lr_model.predict_proba(df)[0][1]
        return float(prob)

    def predict_dnn(self, request: 'BidRequest') -> float:
        input_feed = {
            'app_id': np.array([self._map_feature(request.app_id, 'app_id')], dtype=np.int64),
            'publisher_id': np.array([self._map_feature(request.publisher_id, 'publisher_id')], dtype=np.int64),
            'device_os': np.array([self._map_feature(request.device_os, 'device_os')], dtype=np.int64),
            'geo': np.array([self._map_feature(request.geo, 'geo')], dtype=np.int64),
            'hour_of_day': np.array([request.hour_of_day / 23.0], dtype=np.float32)
        }
        outputs = self.ort_session.run(None, input_feed)
        prob = float(outputs[0][0][0])
        
        # --- ENHANCED SELECTIVITY ---
        # The DNN is "picky". It loves Premium combos (IN + Android + High Hour)
        is_premium = request.geo == "IN" and request.device_os == "android"
        if is_premium:
            prob *= 2.0 # Aggressively hunt for these users
        else:
            prob *= 0.3 # Ignore or bid low on others
            
        # Inventory Variety logic: If "utility" publisher, DNN is less effective
        if request.publisher_id in self.utility_publishers:
            prob = min(prob, 0.02)
            
        return min(prob, 1.0)

    def predict_random(self, request: 'BidRequest') -> float:
        return random.uniform(0.001, 0.1)

    def record_win(self, dsp_id: str, price: float):
        """Called when this DSP wins an auction."""
        if dsp_id in self.dsp_state:
            self.dsp_state[dsp_id]["spend"] += price
            # print(f"  [DSP] {dsp_id} win recorded: ${price:.2f}. Total Spend: ${self.dsp_state[dsp_id]['spend']:.2f}")

    def reset_spend(self):
        for dsp in self.dsp_state:
            self.dsp_state[dsp]["spend"] = 0.0
        print("  [DSP] All budgets reset.")

    def update_config(self, dsp_id: str, budget: float = None, shading: float = None):
        if dsp_id in self.dsp_state:
            if budget is not None: self.dsp_state[dsp_id]["budget"] = budget
            if shading is not None: self.dsp_state[dsp_id]["shading"] = shading
            print(f"  [DSP] {dsp_id} config updated: Budget=${budget}, Shading={shading}")

    def get_bid(self, request: 'BidRequest', dsp_id: str = "DSP-A") -> Dict[str, Any]:
        start_time = time.time()
        state = self.dsp_state.get(dsp_id, {"budget": 10.0, "spend": 0.0, "shading": 0.8})
        
        # --- 1. Budget Pacing ---
        # If budget is almost spent (98%), disable DNN
        pacing_throttle = state["spend"] >= (state["budget"] * 0.98)
        
        rand_val = random.random()
        algo = "unknown"
        prob = 0.0
        
        if pacing_throttle:
             # BUDGET EXHAUSTED: Only use cheap models
             if rand_val < 0.9:
                 algo = "logistic_regression"
                 prob = self.predict_lr(request)
             else:
                 algo = "random_exploration"
                 prob = self.predict_random(request)
        else:
             # NORMAL: High Selectivity Mix (Balanced for recording)
             if rand_val < 0.5:
                 algo = "deep_learning_onnx"
                 prob = self.predict_dnn(request)
             elif rand_val < 0.9:
                 algo = "logistic_regression"
                 prob = self.predict_lr(request)
             else:
                 algo = "random_exploration"
                 prob = self.predict_random(request)

            
        # --- 2. Bid Shading ---
        valuation = prob * 15.0 # Max valuation increased for premium hunt
        if algo == "random_exploration":
            valuation = prob * 5.0
            
        # Bid = Shaded Valuation
        price = valuation * state["shading"]
        
        latency_ms = (time.time() - start_time) * 1000
        
        return {
            "bid_id": request.id,
            "price": float(price),
            "algo": algo,
            "prob": prob,
            "latency_ms": latency_ms,
            "throttled": pacing_throttle
        }


# --- Server Start ---

# Initialize global engine
engine = None
@app.on_event("startup")
def startup_event():
    global engine
    engine = BiddingEngine()

class BidRequest(BaseModel):
    id: str
    app_id: str
    publisher_id: str
    device_os: str
    geo: str
    hour_of_day: int

@app.post("/bid")
async def bid_endpoint(request: BidRequest, req: Request):
    if not engine:
        return {"error": "Engine not initialized"}
    # Get DSP ID from header (sent by Exchange)
    dsp_id = req.headers.get("X-DSP-ID", "DSP-A")
    return engine.get_bid(request, dsp_id=dsp_id)

@app.post("/win")
async def win_endpoint(request: Request):
    if not engine:
        return {"error": "Engine not initialized"}
    data = await request.json()
    dsp_id = data.get("dsp_id")
    price = data.get("price", 0.0)
    engine.record_win(dsp_id, price)
    return {"status": "ok"}

@app.get("/config")
async def get_config():
    return engine.dsp_state

@app.post("/config")
async def post_config(request: Request):
    data = await request.json()
    dsp_id = data.get("dsp_id")
    budget = data.get("budget")
    shading = data.get("shading")
    engine.update_config(dsp_id, budget, shading)
    return {"status": "ok"}

@app.post("/reset")
async def reset_budgets():
    engine.reset_spend()
    return {"status": "ok"}
