# WebCrawler Security & IoT Pipeline

A robust, multi-component Python system designed to crawl web pages, analyze them for potential webshells or malicious content, simulate IoT device data, and provide a unified frontend dashboard for observing the results in real time.

## 🚀 Features

- **Automated Web Crawler** (`main.py`): Crawls specified website addresses and systematically downloads their contents.
- **Advanced Threat Analysis** (`log_analyser.py` & `web_shell.py`): Scans downloaded web data for suspicious keywords, high-entropy obfuscated scripts, and common webshell signatures. Categorizes findings into criticality levels (Clean, Low, Medium, High).
- **IoT Data Generator** (`iot_data_generator.py`): Simulates streams of continuous IoT device data into the system, showcasing capability to act as an ingestion endpoint.
- **REST API Gateway** (`api_gateway.py`): A fast, lightweight backend built with FastAPI, exposing the crawler metadata and health metrics. 
- **Premium Real-time Dashboard** (`frontend/`): A visually stunning, dark-mode focused vanilla HTML/JS application displaying statistics and data anomalies interactively.
- **Unified Runner** (`run.py`): Automatically installs dependencies and boots all 5 independent microservices simultaneously via Python Multiprocessing.

---

## 🛠️ Architecture

1. **Crawler Engine**: Reads seed URLs from `seed.json`, explores web pages using `BeautifulSoup`, and deposits the raw data into `data/web_data/`.
2. **Watchdog Analyser**: The `log_analyser.py` constantly watches `data/web_data/` for new files. When a file drops, it parses the content and uses `web_shell.py` heuristics to update `metadata/data.json` with a threat criticality score.
3. **Data Layer**: JSON stores and textual log files hold the data outputs sequentially mapped by the analyser. 
4. **API Gateway**: Serves `metadata/data.json` over `HTTP 8000` safely with CORS enabled to frontend origins. 
5. **Dashboard**: Evaluates the JSON structure and mounts beautifully animated dashboard statistic cards and tables directly to the user (via port `3000`).

---

## ⚙️ Installation & Setup

1. **Prerequisites**
   Ensure you have Python 3.10+ installed and preferably a running virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Run The System**
   Because the system manages 5 separate threads of execution, all it takes to boot the software is executing `run.py`. It will perform an automatic pip install of `requirements.txt` and launch all servers:
   ```bash
   python3 run.py
   ```

---

## 🖥️ Viewing the Dashboard

Once `run.py` executes successfully, the frontend server is automatically hosted.

Navigate to **[http://localhost:3000](http://localhost:3000)** in your browser safely to monitor what the crawler is ingesting, analyzing, and detecting!

## 🛑 Troubleshooting

- **Port in Use**: If port `8000` (FastAPI) or `3000` (Frontend) is currently in use by another process, `run.py` will throw a port collision error. Ensure no dangling Python/uvicorn streams are open.
- **Stalled Connections**: If `main.py` hits a very large or unresponsive payload, crawler speeds may suffer. You can manipulate `seed.json` to alter where the crawler begins.
