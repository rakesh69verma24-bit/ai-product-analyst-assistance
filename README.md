# AI Product Analytics Assistant

A visually stunning, glassmorphic web application built for Product Managers to upload user event datasets, compute core product metrics (DAU, WAU, MAU, retention, and revenue), and get AI-powered root-cause analysis and product recommendation experiments.

---

## Features

1. **Dataset Upload Screen**: Drag and drop any standard CSV tracking event log. Includes validation indicators, dynamic parser steps, and a built-in sample data generator.
2. **Interactive Analytics Dashboard**: Beautiful UI card grids detailing active users (DAU/WAU/MAU), Day 7 cohort retention rates, and WoW sales changes. Interactive data charts include:
   - **DAU Trends** (Line chart)
   - **Revenue Trends** (Line chart, auto-hidden if dataset contains no purchase transactions)
   - **DAU vs WAU vs MAU** (Multi-line comparison scale)
   - **D7 Retention Distribution** (Glassmorphic donut chart)
3. **AI Insights Portal**: Instantly evaluates metric performance. For declining trajectories, it provides diagnostic reasons and recommends feature experiments. For positive trends, it lists key growth drivers and next actions.
4. **Simulation Mode**: If no Gemini API Key is supplied, a smart heuristics-based mock engine populates the diagnostics based on your actual data trends, making the app immediately functional.

---

## Tech Stack & Architecture

- **Frontend**: Vanilla HTML5, CSS3 Custom Properties (neon glowing palettes and glassmorphism), JavaScript (state routing, AJAX controllers), Chart.js (data visualizations).
- **Backend**: Python, FastAPI, Pandas (analytical data manipulation).
- **AI Layer**: Google Gemini API (`gemini-1.5-flash` model).

---

## Quick Start (Local Setup)

### 1. Install Dependencies
You need Python 3.8+ installed on your system. Navigate to the project folder and run:
```bash
pip install -r backend/requirements.txt
```

### 2. Launch the Application
Simply run the root launch script:
```bash
python run.py
```
This script will:
- Check if a local `sample_data.csv` exists, and generate a new realistic 30-day cohort dataset if it is missing.
- Fire up the Uvicorn FastAPI backend on `http://127.0.0.1:8000`.
- Automatically open your default web browser to the application dashboard.

---

## Core Metric Calculations

- **DAU**: The count of unique active `user_id` values on a specific calendar day.
- **WAU**: The count of unique active `user_id` values in a rolling 7-day window.
- **MAU**: The count of unique active `user_id` values in a rolling 30-day window.
- **D7 Retention**: Calculated by tracking cohort user IDs. Users whose first record in the dataset is on Day $C$ are grouped. We calculate the percentage of those same user IDs that log another activity on day $C + 7$.
- **Revenue Growth**: The percentage growth comparison of the latest full week's total transaction value vs the preceding week's total transaction value.

---

## Configuration for Live Gemini Insights

You can configure the Gemini AI integration in two ways:
1. **System Environment Variable**: Export your key globally as `GEMINI_API_KEY`:
   - *Windows (PowerShell)*: `$env:GEMINI_API_KEY="your-api-key"`
   - *Linux/macOS*: `export GEMINI_API_KEY="your-api-key"`
2. **UI Settings Dialog**: Click the **Gemini Key** button in the top right of the application header, enter your key, and click **Save**. It is stored safely in your browser's local storage and used directly in session requests.

---

## Deployment Instructions

### Backend (Render Deployment)
1. Push your code repository to GitHub.
2. Sign up on [Render](https://render.com/) and click **New Web Service**.
3. Link your GitHub repository.
4. Set the following settings:
   - **Environment**: `Python`
   - **Build Command**: `pip install -r backend/requirements.txt`
   - **Start Command**: `python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
5. Under **Environment Variables**, add:
   - `GEMINI_API_KEY` = `[your-gemini-api-key]`

### Frontend (Vercel Deployment)
*Since FastAPI is configured to serve the static frontend from the `/` route automatically, you can host the entire system as a single service on Render.* 

However, if you want a decoupled static frontend on Vercel:
1. Update `app.js`'s `state.apiBase` variable to point to your live Render backend URL:
   `apiBase: 'https://your-backend.onrender.com'`
2. Deploy the `frontend/` folder to Vercel as a static website.
