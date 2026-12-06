# SolarGuard – AI-Powered DDoS Detection and Mitigation System for Solar Inverter Communication Networks

## Overview

SolarGuard is an AI-powered cybersecurity project designed to detect and respond to Distributed Denial-of-Service (DDoS) attacks targeting solar inverter communication networks.

The system combines machine learning-based network traffic detection with physical sensor anomaly detection to assess potential cyber and physical risks to solar inverter systems.

It provides a monitoring dashboard, real-time risk assessment, telemetry collection, and simulated IP blocking.

## Key Features

- **AI-Based DDoS Detection:** Uses XGBoost to classify network traffic as normal or attack traffic.
- **Sensor Anomaly Detection:** Uses Isolation Forest to identify unusual solar inverter sensor readings.
- **Cyber-Physical Risk Assessment:** Combines network and sensor risk scores.
- **Real-Time Monitoring:** Collects network traffic metrics and inverter telemetry.
- **IP Blocking:** Implements application-level simulated IP blocking for high-risk traffic sources.
- **Monitoring Dashboard:** Provides a web interface to monitor system activity and security events.
- **REST API:** Uses FastAPI to provide backend services and telemetry endpoints.

## System Architecture

The project consists of three main components:

1. **Backend:** Processes telemetry, performs ML-based risk assessment, manages IP blocking, and provides REST APIs.
2. **Frontend:** Displays monitoring information and security events through a React dashboard.
3. **Attacker Simulation:** Generates simulated normal and attack-like traffic for testing the detection system.

### Detection Workflow

```text
Network Traffic       Inverter Sensor Data
      |                       |
      v                       v
Network Feature        Sensor Feature
Extraction             Collection
      |                       |
      v                       v
XGBoost Model          Isolation Forest
      |                       |
      v                       v
Network Risk           Sensor Risk
      |                       |
      +-----------+-----------+
                  |
                  v
          Risk Score Fusion
                  |
                  v
          Risk Classification
                  |
          +-------+-------+
          |       |       |
          v       v       v
         LOW    MEDIUM   HIGH
                          |
                          v
                  IP Blocking Action
```

## Machine Learning Models

### 1. XGBoost – Network Attack Detection

XGBoost is used to classify network traffic and estimate the probability of an attack.

The network model uses the following features:

| Feature | Description |
|---|---|
| `pps` | Packets per second |
| `bps` | Bytes per second |
| `avg_packet_size` | Average packet size |
| `unique_ips` | Number of unique source IPs |
| `max_requests_per_ip` | Maximum requests from a single IP |
| `ip_entropy` | Source IP distribution entropy |

The output is a network attack risk score between 0 and 1.

### 2. Isolation Forest – Sensor Anomaly Detection

Isolation Forest is used to identify abnormal inverter sensor readings.

The sensor model uses:

- Voltage
- Current
- Frequency
- Total Harmonic Distortion (THD)

The anomaly score is normalized into a sensor risk score between 0 and 1.

### 3. Cyber-Physical Risk Fusion

The network and sensor risk scores are combined using weighted risk fusion:

\[
R = 0.8R_n + 0.2R_s
\]

Where:

- \(R\) = Final risk score
- \(R_n\) = Network risk score
- \(R_s\) = Sensor risk score

Risk classification:

| Risk Score | Risk Level |
|---|---|
| Below 0.40 | LOW |
| 0.40 to below 0.70 | MEDIUM |
| 0.70 and above | HIGH |

## Technology Stack

| Component | Technologies |
|---|---|
| Programming Language | Python, JavaScript |
| Backend | FastAPI |
| Frontend | React, Vite |
| Machine Learning | XGBoost, Isolation Forest |
| Data Processing | Pandas, NumPy |
| ML Utilities | Scikit-learn, Joblib |
| Database | SQLite, SQLAlchemy |
| API Testing | Swagger UI |
| Version Control | Git, GitHub |

## Project Structure

```text
AI-DDoS-Solar-Inverter/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── database/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── index.html
│
├── attacker/
│   ├── traffic_generator.py
│   ├── metrics_collector.py
│   ├── telemetry_sender.py
│   ├── main.py
│   └── requirements.txt
│
├── .gitignore
└── README.md
```

*Note: The separately maintained ML project and its trained model files are not necessarily included in this repository.*

## Installation and Setup

### Prerequisites

Install the following:

- Python 3.10 or later
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/SAGARNC-26/AI-DDoS-Solar-Inverter.git
cd AI-DDoS-Solar-Inverter
```

### 2. Backend Setup

Open a terminal:

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Configure the external ML project path in the backend ML service before starting the application. The trained model files and required sensor dataset must be available at the configured location.

Start the backend:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend API:

http://127.0.0.1:8000

Swagger API documentation:

http://127.0.0.1:8000/docs

### 3. Frontend Setup

Open another terminal:

```powershell
cd frontend

npm install

npm run dev
```

Open the local frontend URL displayed in the terminal.

### 4. Attacker Simulation

The attacker simulation scripts are located in the `attacker/` directory.

Install their dependencies:

```powershell
cd attacker

pip install -r requirements.txt
```

Run the simulation using the project's configured entry point:

```powershell
python main.py
```

Ensure the backend is running before sending telemetry.

## API

The backend provides REST API endpoints for telemetry collection and IP blocking.

API documentation and available endpoints can be inspected through:

http://127.0.0.1:8000/docs

## Important Implementation Notes

- The attacker component generates simulated traffic; it does not perform actual raw packet-level DDoS attacks.
- Source IP addresses used by the simulator represent simulated traffic identities.
- IP blocking is implemented at the application level and does not configure the operating system firewall.
- Machine learning performance depends on the datasets used for training and evaluation.
- The external ML project and its trained models must be configured separately unless they are added to this repository.

## Future Enhancements

- Integration with real solar inverter communication protocols.
- Deployment on an edge computing device.
- Integration with operating-system firewall-based mitigation.
- Testing with real-world network traffic datasets.
- Improved model validation using real inverter communication data.
- Cloud-based monitoring and alert notifications.

## Contributors

Developed as an academic major project.

## License

This project is intended for academic and educational purposes. Add a license file if you intend to distribute it under a specific open-source license.
