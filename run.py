import os
import sys
import time
import random
import threading
import webbrowser
import subprocess

def generate_local_sample_csv(filename="sample_data.csv"):
    """
    Generates a realistic mock dataset CSV for quick local testing.
    """
    if os.path.exists(filename):
        print(f"[{filename}] already exists. Skipping creation.")
        return

    print(f"Generating sample dataset at [{filename}]...")
    from datetime import datetime, timedelta
    
    random.seed(101)
    start_date = datetime.now() - timedelta(days=30)
    user_ids = [f"USR-{2000 + i}" for i in range(300)]
    
    # Assign start cohorts
    cohort_assignment = {}
    for user in user_ids:
        start_day_offset = random.randint(0, 20)
        cohort_assignment[user] = start_date + timedelta(days=start_day_offset)
        
    rows = []
    
    for day_offset in range(31):
        current_day = start_date + timedelta(days=day_offset)
        
        for user, user_start_day in cohort_assignment.items():
            if current_day < user_start_day:
                continue
                
            days_since_start = (current_day - user_start_day).days
            
            # Decay probability:
            # Day 0: 100%, Day 1: 50%, Day 7: 22%, Day 30: 8%
            if days_since_start == 0:
                prob = 1.0
            elif days_since_start <= 3:
                prob = 0.50
            elif days_since_start <= 7:
                prob = 0.22
            else:
                prob = 0.08
                
            if random.random() <= prob:
                rows.append({
                    "timestamp": current_day.strftime("%Y-%m-%d %H:%M:%S"),
                    "user_id": user,
                    "event_type": "login",
                    "revenue": 0.0
                })
                
                # Sometime buy things
                if random.random() <= 0.06:
                    revenue = round(random.uniform(14.99, 59.99), 2)
                    rows.append({
                        "timestamp": (current_day + timedelta(minutes=random.randint(5, 45))).strftime("%Y-%m-%d %H:%M:%S"),
                        "user_id": user,
                        "event_type": "purchase",
                        "revenue": revenue
                    })
                    
    import csv
    with open(filename, mode='w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["timestamp", "user_id", "event_type", "revenue"])
        writer.writeheader()
        for row in sorted(rows, key=lambda x: x["timestamp"]):
            writer.writerow(row)
            
    print(f"Successfully created sample dataset with {len(rows)} events.")

def open_browser():
    """
    Waits for the server to start, then opens the app in the default browser.
    """
    time.sleep(1.5)
    url = "http://127.0.0.1:8000"
    print(f"Opening browser to {url}...")
    webbrowser.open(url)

if __name__ == "__main__":
    # Ensure current directory is the script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    # 1. Generate sample data if needed
    generate_local_sample_csv()
    
    # 2. Start browser opener thread
    threading.Thread(target=open_browser, daemon=True).start()
    
    # 3. Start server
    print("Starting FastAPI Uvicorn Server...")
    try:
        subprocess.run([sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"], check=True)
    except KeyboardInterrupt:
        print("\nStopping application server. Goodbye!")
    except Exception as e:
        print(f"Error launching server: {e}")
        print("\nPlease ensure dependencies are installed via: pip install -r backend/requirements.txt")
