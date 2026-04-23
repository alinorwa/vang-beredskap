# 🏔️ Vang Beredskap - Skutshorn Early Warning System

![Django](https://img.shields.io/badge/Django-6.0_Async-092E20?style=for-the-badge&logo=django&logoColor=white)
![HTMX](https://img.shields.io/badge/HTMX-1.9-336699?style=for-the-badge&logo=htmx&logoColor=white)
![PostGIS](https://img.shields.io/badge/PostGIS-Spatial_DB-336791?style=for-the-badge&logo=postgresql&logoColor=white)
![Celery](https://img.shields.io/badge/Celery_&_Redis-Background_Tasks-DC382D?style=for-the-badge&logo=redis&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-Offline_Ready-5A0FC8?style=for-the-badge&logo=pwa&logoColor=white)

An enterprise-grade, real-time crisis management and early warning platform built for **Vang Kommune, Norway**. Designed to monitor the unstable Skutshorn mountain and automate life-saving evacuation protocols before a potential tsunami strikes Grindaheim.

## 🚨 The Problem: A Race Against Time
Skutshorn contains 10 million cubic meters of unstable rock. If it collapses into lake Vangsmjøsa, it will create a **37-meter high tsunami** that will hit the village of Grindaheim in exactly **2.5 minutes**. 
Current manual evacuation plans and fragmented IT systems (silos) are insufficient for such a rapid crisis.

## 💡 The Solution
Vang Beredskap is a centralized, AI-assisted Command & Control (C2) dashboard. It bridges live geological telemetry, weather context, and human resources into a single, high-speed interface that makes tactical decisions in milliseconds.

### ✨ Key Features

* 📡 **Live Telemetry & Context-Aware Logic:** Integrates geological data (NVE) and live weather data (Yr.no). If a snowstorm hits, the system automatically increases required evacuation times and adjusts safety margins dynamically.
* 🏃‍♂️ **"I Am Safe" (Trygg-bekreftelse) via SMS/Telegram:** Citizens receive a secure UUID link. With one tap, their house turns **Green** on the command center's tactical map, directing ambulances only to **Red** (unevacuated) zones.
* 🤖 **AI Digital Neighbor (Digital Nabo):** A geospatial algorithm that finds the nearest "Ready" volunteer and dispatches them to rescue the closest unevacuated building.
* 🚧 **Cascade Effect Analysis:** Automatically detects infrastructure collapse. If the E16 highway is cut, the system visually blocks the road on the map and reroutes volunteers based on East/West zones.
* 🔊 **Hardware-Level Alarms & Robocalls:** Overrides browser autoplay policies to sound the official Norwegian Civil Defense siren. Uses Twilio Voice API to dial citizens with automated Norwegian Text-to-Speech warnings.
* 📜 **Immutable Audit Log:** Every system and human action is logged down to the second. Generates an official, 1-click A4 PDF Report (ROS-analyse) for the County Governor (Statsforvalteren).
* 📱 **Progressive Web App (PWA):** Command center UI functions as a standalone desktop app with offline fallback instructions if internet connectivity fails.

## 🏗️ System Architecture

* **Backend:** Django 6.0 (Fully Asynchronous Views & ORM).
* **Frontend:** HTMX (for instant DOM swapping without heavy JS frameworks), Tailwind CSS, Vanilla JS.
* **Database:** PostgreSQL + PostGIS (for geospatial queries and polygons).
* **Workers:** Celery + Redis for async tasks (fetching weather, sending SMS/Telegram) to ensure the main server never blocks.
* **Mapping:** Leaflet.js rendering Esri World Street Maps and interactive GeoJSON layers.
* **Infrastructure:** Dockerized with isolated networks and secure environment variables.

## 🚀 Local Setup & Installation (Docker)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/vang_beredskap.git
   cd vang_beredskap

1 . Configure Environment Variables:
Create a .env file in the root directory and add your credentials:  
    DB_NAME=vang_db
    DB_USER=vang_user
    DB_PASS=vang_password
    DB_HOST=db
    DB_PORT=5432

    DJANGO_SECRET_KEY=your_secret_key_here
    CELERY_BROKER_URL=redis://redis:6379/0

    # Twilio (For Automated Voice Calls)
    TWILIO_ACCOUNT_SID=your_sid
    TWILIO_AUTH_TOKEN=your_token
    TWILIO_PHONE_NUMBER=+123456789

    # Telegram (For Volunteer/SMS Mocking)
    TELEGRAM_BOT_TOKEN=your_bot_token 

2 . Build and Run the Containers:   
     docker-compose up -d --build 

3 . Apply Migrations & Load Mock Data:
    docker-compose exec web python manage.py migrate
    docker-compose exec web python manage.py seed_data

4 . Access the System:
    🖥️ Command Center (Dashboard): http://localhost:8060/
    ⚙️ Admin Panel: http://localhost:8060/admin/

👨‍💻 Author
    Built with passion for the safety of Grindaheim by Ali .
    For inquiries regarding deployment or Fase 2 off-grid hardware integration, please contact me.    