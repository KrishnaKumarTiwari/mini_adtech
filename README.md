# Mini AdTech Ecosystem

A simplified **Programmatic Advertising Ecosystem** demonstrating the interaction between SSPs, Ad Exchanges, and DSPs, with a focus on **Multi-Algorithm Bidding** (Logistic Regression vs. Deep Learning) in a high-scale simulation.

## Project Overview
This project simulates a high-scale bidding environment to showcase:
1.  **Feature Interaction Learning**: How Deep Learning (DNNs) automatically captures complex user-context interactions (e.g., "User in US on iOS at night") better than linear models.
2.  **Production-Grade Serving**: Using **ONNX Runtime** for high-performance inference, mimicking real-world low-latency systems.

## 🏗 Architectural Insights: Scale Without Kubernetes
A key learning from ultra-high-scale DSPs is that **standard "modern" tools (Kubernetes, Public Cloud) are often too slow for real-time bidding.**

This project mimics the code architecture that enables this scale. In a real production environment, this code runs on a specialized infrastructure:

### 1. Bare Metal & Colocation (No Cloud)
- **Why**: "The speed of light matters." DSPs place physical servers in data centers directly next to Ad Exchanges (e.g., Ashburn, Amsterdam) to shave off milliseconds of network latency.

- **Performance**: Bare metal avoids the "noisy neighbor" problem of virtual machines, ensuring consistent CPU performance for nanosecond-critical bidding.

### 2. "Provision for Peak" (No Auto-Scaling)
- **Why**: Auto-scaling is too reactive. If traffic spikes in 10ms, a new K8s pod takes seconds to start—by then, the auction is over.
- **Strategy**: DSPs calculate the maximum expected traffic (Peak QPS) and provision enough hardware to handle that load 24/7. It trades operational flexibility for raw reliability.

### 3. In-Process Inference (No Microservices)
- **Why**: Network calls are expensive (1-5ms). Calling a separate "TensorFlow Serving" service for every bid is too slow when the total budget is 20ms.
- **Solution**: The model is embedded **inside the application logic**.
    - We demonstrate this in `dsp_server.py`: The **ONNX** model is loaded directly into the process memory using `onnxruntime`. Inference happens as a function call, not a network request.

## Project Structure
- `data_generator.py`: Generates "billion-row scale" (simulated) training data with non-linear feature interactions.
- `train_models.py`: 
    - Trains a **Logistic Regression** baseline (sklearn).
    - Trains a **Deep Neural Network** (PyTorch) with Embeddings.
    - Exports the DNN to **ONNX** for production serving.
- `dsp_server.py`: A lightweight **FastAPI** server that acts as the Bidder, using ONNX Runtime for sub-millisecond inference.
- `benchmark.py`: A **Locust** script to flood the server with requests and measure latency/throughput.

## How to Run

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Generate Synthetic Data**
   ```bash
   python data_generator.py
   ```
   *Creates `bid_requests.csv` with 100k samples.*

3. **Train & Export Models**
   ```bash
   python train_models.py
   ```
   *Trains models and saves `dnn_model.onnx` and `lr_model.joblib`.*

4. **Start the Bidding Server**
   ```bash
   uvicorn dsp_server:app --reload --port 8000
   ```

5. **Run Load Test**
   ```bash
   locust -f benchmark.py
   ```
