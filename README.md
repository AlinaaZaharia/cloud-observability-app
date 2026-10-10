# Cloud Observability Anomaly Detection

This project provides a comprehensive observability and anomaly detection suite for cloud infrastructure. It combines a multimodal AI model (analyzing correlated metrics and logs) with a practical, operator-focused web application for real-time monitoring, incident timeline visualization, and AI-driven root cause analysis.

## Project Structure

The project is split into two main parts: the AI model training environment and the operational web application.

### 1. The AI Model (Kaggle)

The anomaly detection model was built, trained, and evaluated using Kaggle notebooks. It uses a transformer-based architecture to detect anomalies in multimodal cloud data. The original dataset used for training is also hosted there.

You can find the complete Python code for the model, along with the dataset, here:

[Cloud Observability Anomaly Detection - Kaggle Notebook](https://www.kaggle.com/code/alinaaazaharia/cloud-observability-anomaly-detection)

### 2. The Operator Application (This Repository)

This repository contains the interactive Streamlit application and the monitoring stack required to visualize the model's results in a simulated real-time environment. It is designed specifically for cloud operators to monitor pod health, investigate alerts, and troubleshoot incidents.

## Key Features

- **Global Dashboard (Home):** High-level view of monitored pods, total anomaly events, and recent critical alerts.
- **Incident Timeline:** Detailed telemetry graphs (CPU, Memory, Network I/O) overlaid with detected anomaly timestamps, MSE anomaly scores, and forecasting data.
- **Live Monitoring:** Embedded Grafana dashboard pulling data from a local Prometheus instance.
- **Root Cause Analysis:** An interactive chat interface that uses a Large Language Model (via Groq API) combined with a RAG approach to explain anomalies and provide actionable `kubectl` mitigation steps. Includes a rule-based fallback if the API is unavailable.
- **Data Replay System:** A Python script that streams historical inference data into Prometheus (via Pushgateway) to simulate live cluster monitoring.

## Prerequisites

To run the application and the monitoring stack, you need:

- Python 3.9+
- Docker and Docker Compose
- (Optional) A Groq API key for the LLM-powered Root Cause Analysis feature.

## Installation and Setup

1. **Clone the repository and navigate to the app directory:**

   ```bash
   git clone <repository-url>
   cd cloud-observability-app
   ```

2. **Set up a Python virtual environment:**

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

3. **Install dependencies:**

   Make sure you have a `requirements.txt` file with `streamlit`, `pandas`, `numpy`, `plotly`, `requests`, `python-dotenv`, and `prometheus_client`.

   ```bash
   pip install -r requirements.txt
   ```

4. **Prepare the Data:**

   Because `*.pkl` files are excluded via `.gitignore`, you must obtain the model outputs manually:

   - Go to the [Kaggle notebook](https://www.kaggle.com/code/alinaaazaharia/cloud-observability-anomaly-detection).
   - Run the notebook to train the model and generate the output data, or download the existing generated files.
   - Ensure the following files are placed in the `data/` directory at the root of the project:
     - `saved_vars_final_v2.pkl`
     - `transformer_results.pkl`
     - `forecast_results.pkl` (optional)

5. **Configure Environment Variables (Optional):**

   Because the `.env` file is also ignored by Git, you must create it manually in the root directory to enable the LLM assistant.

   Create a `.env` file with the following contents:

   ```ini
   GROQ_API_KEY=your_api_key_here
   GROQ_URL=https://api.groq.com/openai/v1/chat/completions
   GROQ_MODEL=llama3-70b-8192
   ```

## Running the Application

To fully experience the application, you need to run the infrastructure, the data replay script, and the Streamlit frontend.

**1. Start the Monitoring Infrastructure**

This will spin up Prometheus, Pushgateway, and Grafana using the provided configurations.

```bash
docker-compose up -d
```

*Note: Grafana is available at `http://localhost:3000` (admin/admin) and Prometheus at `http://localhost:9090`.*

**2. Start the Data Replay**

In a new terminal window, run the replay script. This simulates a live environment by pushing historical metric data and anomaly scores to the Pushgateway every 0.5 seconds.

```bash
python replay.py
```

**3. Launch the Streamlit App**

In another terminal window, start the frontend application.

```bash
streamlit run streamlit_app.py
```

The application should now be accessible in your web browser (usually at `http://localhost:8501`).