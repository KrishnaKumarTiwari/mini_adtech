
import asyncio
import json
import logging
from typing import List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from ssp import SSP
from ad_exchange import AdExchange

# logging.basicConfig(level=logging.INFO)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global State
class SimulationManager:
    def __init__(self):
        self.active_websockets: List[WebSocket] = []
        self.is_running = False
        self.simulation_task = None
        self.exchange = None
        self.ssp = None
        
        # DSP Config: Simulate 3 DSPs participating in the auction
        self.dsp_endpoints = [
            "http://localhost:8000/bid", # DSP-A
            "http://localhost:8000/bid", # DSP-B
            "http://localhost:8000/bid"  # DSP-C
        ]

    async def connect(self, websocket: WebSocket):

        await websocket.accept()
        self.active_websockets.append(websocket)
        print(f"Client connected. Total: {len(self.active_websockets)}")

    def disconnect(self, websocket: WebSocket):
        self.active_websockets.remove(websocket)
        print(f"Client disconnected. Total: {len(self.active_websockets)}")

    async def broadcast(self, message: dict):
        for connection in self.active_websockets:
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"Error broadcasting: {e}")

    async def _on_simulation_event(self, event_type: str, data: dict):
        payload = {
            "type": event_type,
            "data": data
        }
        await self.broadcast(payload)

    async def start_simulation(self):
        if self.is_running:
            return
        
        self.is_running = True
        self.exchange = AdExchange(dsp_endpoints=self.dsp_endpoints)
        await self.exchange.start()
        self.ssp = SSP(self.exchange, name="LiveSSP")

        
        # Run simulation in a loop until stopped
        while self.is_running:
            # Run a small batch
            await self.ssp.simulate_traffic(num_requests=5, interval=0.5, on_event=self._on_simulation_event)
            await asyncio.sleep(1) # Pause between batches

    async def stop_simulation(self):
        self.is_running = False
        if self.exchange:
            await self.exchange.stop()
        
        if self.simulation_task:
            self.simulation_task.cancel()
            try:
                await self.simulation_task
            except asyncio.CancelledError:
                pass
            self.simulation_task = None

manager = SimulationManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive, maybe listen for client commands later
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.post("/simulation/start")
async def start_simulation():
    if not manager.is_running:
        manager.simulation_task = asyncio.create_task(manager.start_simulation())
        return {"status": "started"}
    return {"status": "already_running"}

@app.post("/simulation/stop")
async def stop_simulation():
    await manager.stop_simulation()
    return {"status": "stopped"}

# Proxy Config to DSP
@app.get("/dsp/config")
async def get_dsp_config():
    async with manager.exchange.session.get("http://localhost:8000/config") as resp:
        return await resp.json()

@app.post("/dsp/config")
async def post_dsp_config(request: Request):
    data = await request.json()
    async with manager.exchange.session.post("http://localhost:8000/config", json=data) as resp:
        return await resp.json()

@app.post("/dsp/reset")
async def reset_dsp_budgets():
    async with manager.exchange.session.post("http://localhost:8000/reset") as resp:
        return await resp.json()
