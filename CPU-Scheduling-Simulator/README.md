# CPU Scheduling Simulator (Web-Based OS Project)

## 🚀 Overview
This project is a full-stack web-based CPU Scheduling Simulator
that implements core Operating System scheduling algorithms.

## ✅ Algorithms Implemented
- FCFS
- Shortest Job First (SJF)
- Priority Scheduling
- Round Robin

## 📊 Features
- Gantt Chart Visualization
- CPU Utilization Calculation
- Average Waiting Time & Turnaround Time
- Algorithm Comparison Graph
- SQLite Database for History Tracking
- FastAPI Backend
- Modern Responsive UI

## 🛠 Technologies Used
- Python (FastAPI)
- JavaScript
- HTML & CSS
- Chart.js
- SQLite

## ▶ How to Run

### 1️⃣ Create Virtual Environment
python -m venv venv
venv\Scripts\activate

### 2️⃣ Install Dependencies
cd backend
pip install -r requirements.txt

### 3️⃣ Start Backend
uvicorn main:app --reload

### 4️⃣ Start Frontend
cd frontend
python -m http.server 5500

Open:
http://127.0.0.1:5500