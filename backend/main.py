import io
import os
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse

from . import analytics
from . import gemini_service

app = FastAPI(title="AI Product Analytics Assistant")

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global store for caching calculations (single-session in-memory store)
cached_data = {}

@app.post("/api/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """
    Receives CSV, validates, parses, computes metrics, and caches results.
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")
        
    try:
        content = await file.read()
        # Decode contents to string
        try:
            csv_str = content.decode('utf-8')
        except UnicodeDecodeError:
            csv_str = content.decode('latin1') # fallback
            
        df = pd.read_csv(io.StringIO(csv_str))
        
        # Calculate product metrics
        metrics = analytics.calculate_metrics(df)
        
        # Store in cache
        cached_data["metrics"] = metrics
        
        return {
            "status": "success",
            "message": "Dataset successfully processed.",
            "summary": metrics["summary"]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error parsing CSV: {str(e)}")

@app.get("/api/metrics")
async def get_metrics():
    """
    Returns calculated dashboard metrics.
    """
    if "metrics" not in cached_data:
        raise HTTPException(status_code=400, detail="No dataset has been uploaded yet.")
    return cached_data["metrics"]

@app.get("/api/insights")
async def get_insights(x_gemini_key: str = Header(None)):
    """
    Triggers Gemini service to generate PM insights.
    Accepts API key via X-Gemini-Key header, or falls back to server env variable.
    """
    if "metrics" not in cached_data:
        raise HTTPException(status_code=400, detail="No dataset has been uploaded yet.")
        
    metrics = cached_data["metrics"]
    insights = gemini_service.get_insights(metrics, api_key_override=x_gemini_key)
    return insights

@app.get("/api/sample-csv")
async def get_sample_csv():
    """
    Generates and downloads a realistic product metrics sample CSV.
    """
    import random
    from datetime import datetime, timedelta
    
    random.seed(42)
    
    # Generate ~30 days of events for 500 users
    start_date = datetime.now() - timedelta(days=30)
    user_ids = [f"USR-{1000 + i}" for i in range(500)]
    
    # Cohorts: group users by their starting day
    cohort_assignment = {}
    for user in user_ids:
        # standard onboarding distribution (more users at start)
        start_day_offset = random.randint(0, 20)
        cohort_assignment[user] = start_date + timedelta(days=start_day_offset)
        
    rows = []
    
    # Generate events
    for day_offset in range(31):
        current_day = start_date + timedelta(days=day_offset)
        
        # Determine active users on this day based on retention decay
        for user, user_start_day in cohort_assignment.items():
            if current_day < user_start_day:
                continue
                
            days_since_start = (current_day - user_start_day).days
            
            # Retention decay function
            # Day 0: 100% active
            # Day 1: 45% active
            # Day 7: 25% active
            # Day 30: 10% active
            if days_since_start == 0:
                prob = 1.0
            elif days_since_start <= 3:
                prob = 0.45
            elif days_since_start <= 7:
                prob = 0.25
            else:
                prob = 0.12
                
            if random.random() <= prob:
                # User is active today!
                # Create login event
                rows.append({
                    "timestamp": current_day.strftime("%Y-%m-%d %H:%M:%S"),
                    "user_id": user,
                    "event_type": "login",
                    "revenue": 0.0
                })
                
                # Sometime buy things
                if random.random() <= 0.08:
                    # purchase event
                    revenue = round(random.uniform(9.99, 49.99), 2)
                    rows.append({
                        "timestamp": (current_day + timedelta(minutes=random.randint(5, 60))).strftime("%Y-%m-%d %H:%M:%S"),
                        "user_id": user,
                        "event_type": "purchase",
                        "revenue": revenue
                    })
                    
                # Sometime browse pages
                if random.random() <= 0.4:
                    rows.append({
                        "timestamp": (current_day + timedelta(minutes=random.randint(1, 120))).strftime("%Y-%m-%d %H:%M:%S"),
                        "user_id": user,
                        "event_type": "view_dashboard",
                        "revenue": 0.0
                    })
                    
    df_sample = pd.DataFrame(rows)
    # Sort chronologically
    df_sample = df_sample.sort_values(by="timestamp")
    
    # Export to CSV memory string
    stream = io.StringIO()
    df_sample.to_csv(stream, index=False)
    
    response = StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sample_product_metrics.csv"}
    )
    return response

# Mount frontend static files
# Search for frontend directory in standard path
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
else:
    print(f"Warning: Frontend folder not found at {frontend_dir}. Static web files will not be served.")
