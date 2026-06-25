# 🏛️ VillageAPI — India Village Data SaaS Platform

VillageAPI is a production-grade, full-stack REST platform serving **564,398 Indian villages** from the Census 2011 directory. It features a modern, modular architecture, a premium glassmorphic dashboard, and real-time developer tools.

## ✨ Key Features

### 🖥️ Premium Frontend Dashboard
- **Glassmorphism Design**: High-end visual aesthetic with background blurs and smooth animations.
- **Geographic Data Explorer**: Interactive drill-down navigation (State → District → Sub-District) with dynamic breadcrumbs.
- **Real-Time Notifications**: Integrated **Server-Sent Events (SSE)** for instant quota warnings and admin broadcasts.
- **User Feedback System**: Built-in communication channel with star ratings and contextual logs.
- **Developer Tools**: API key rotation, CSV log exports, and live usage analytics.

### 🔌 Powerful REST API
- **Modular Backend**: Scalable architecture using **Flask Blueprints**.
- **Advanced Rate Limiting**: Token-bucket style middleware with `X-RateLimit` header support.
- **Full-Text Search**: Sub-100ms autocomplete and search across half a million records.
- **Deep Hierarchy**: Access granular data for 29 States, 530 Districts, and 5,355 Sub-districts.

### 👑 Administration Suite
- **System Broadcasts**: Push real-time announcements to all active clients.
- **Feedback Management**: Monitor and audit B2B client sentiment and feature requests.
- **User Auditing**: Manage plans, status, and usage for all B2B accounts.

---

## 📁 File Structure
```bash
village-api/
├── app.py              # Entry point & SSE logic
├── db.py               # Centralized Database management
├── routes/             # API Blueprints
│   ├── auth.py         # Login & Registration
│   ├── geo.py          # Geography & Explorer
│   └── user.py         # Profile & Admin tools
├── utils/              # Middleware & Helpers
│   ├── decorators.py   # Auth & Rate Limiting
│   └── notif_bus.py    # Notification Bus
├── static/             # Frontend Assets
│   ├── index.html      # Modular UI
│   ├── css/main.css    # Glassmorphism Styles
│   └── js/             # Modular JS (api.js, auth.js, app.js)
├── build_db2.py        # Database builder
└── villages.db         # 564k Village records
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Database Initialization
If you don't have `villages.db` yet, build it from the raw census data:
```bash
python parse_data.py    # Generates all_villages.csv
python build_db2.py     # Builds 564k record SQLite DB
```

### 3. Start the Platform
```bash
python app.py
```
Visit `http://localhost:5000/static/index.html` to access the dashboard.

---

## 🔑 Default Accounts

| Role    | Email                  | Password   | Plan      |
|---------|------------------------|------------|-----------|
| **Admin**   | `admin@villageapi.in`  | `admin123` | Unlimited |
| **Client**  | `demo@example.com`     | `demo123`  | Premium   |

---

## 📡 Core API Endpoints

### Geography
- `GET /api/v1/states` — All Indian states.
- `GET /api/v1/states/:id/districts` — Districts by state.
- `GET /api/v1/villages/autocomplete?q=` — Real-time village suggestions.
- `GET /api/v1/villages/advanced-search` — Multi-parameter filtering.

### User & Engagement
- `GET /api/v1/notifications/stream` — SSE Real-time push stream.
- `PATCH /api/v1/profile` — Update personalization & preferences.
- `POST /api/v1/feedback` — Submit rating and comments.
- `GET /api/v1/logs/export` — Download request history (CSV).

---

## 🛡️ Security & Performance
- **SLA**: All geo-queries guaranteed < 100ms.
- **Auth**: API Key-based authentication with rotation capability.
- **Rate Limits**:
  - **Free**: 100 requests/day
  - **Premium**: 10,000 requests/day
  - **Unlimited**: Uncapped usage for enterprise.

---

## 📊 Data Source
**Census of India 2011** — Standardized Rural Directory.
Format: `Village Name, Sub-District, District, State, India`.
