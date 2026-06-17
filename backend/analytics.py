import pandas as pd
import numpy as np

def resolve_columns(df):
    """
    Scans the dataframe columns and attempts to match them to expected metrics schema.
    Returns: (user_col, date_col, event_col, rev_col)
    """
    cols = {c.lower().strip(): c for c in df.columns}
    
    # 1. Resolve User ID Column
    user_col = None
    for k in ['user_id', 'userid', 'user', 'customer_id', 'customer', 'uid', 'id']:
        if k in cols:
            user_col = cols[k]
            break
    if not user_col:
        # Default to first column
        user_col = df.columns[0]
        
    # 2. Resolve Date/Timestamp Column
    date_col = None
    for k in ['timestamp', 'date', 'time', 'created_at', 'datetime', 'day', 'event_time']:
        if k in cols:
            date_col = cols[k]
            break
    if not date_col:
        # Try to find a column containing 'date' or 'time'
        for col in df.columns:
            if 'date' in col.lower() or 'time' in col.lower():
                date_col = col
                break
        if not date_col:
            date_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
            
    # 3. Resolve Event Type Column
    event_col = None
    for k in ['event_type', 'event', 'action', 'activity', 'type', 'event_name']:
        if k in cols:
            event_col = cols[k]
            break
            
    # 4. Resolve Revenue Column
    rev_col = None
    for k in ['revenue', 'amount', 'value', 'price', 'sales', 'cost', 'spend']:
        if k in cols:
            rev_col = cols[k]
            break
            
    return user_col, date_col, event_col, rev_col

def calculate_metrics(df):
    """
    Processes the dataframe and calculates DAU, WAU, MAU, retention, and revenue metrics.
    Returns a dictionary of dashboard data.
    """
    # Create a copy to prevent modifying original dataframe
    df = df.copy()
    
    user_col, date_col, event_col, rev_col = resolve_columns(df)
    
    # Preprocess date
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col])
    
    # Sort dataset chronologically
    df = df.sort_values(by=date_col)
    
    # Preprocess user ID
    df[user_col] = df[user_col].astype(str)
    
    # Preprocess revenue if present
    if rev_col:
        df['revenue_clean'] = pd.to_numeric(df[rev_col], errors='coerce').fillna(0.0)
    else:
        df['revenue_clean'] = 0.0
        
    # Standardise column mappings in the df copy
    df['clean_user'] = df[user_col]
    df['clean_date'] = df[date_col]
    
    # Calculate daily events check
    daily_active = df.groupby([df['clean_date'].dt.normalize(), 'clean_user']).agg({
        'revenue_clean': 'sum'
    }).reset_index()
    daily_active.columns = ['date', 'user_id', 'revenue']
    
    if daily_active.empty:
        raise ValueError("No valid records found in the uploaded file.")
        
    min_date = daily_active['date'].min()
    max_date = daily_active['date'].max()
    all_dates = pd.date_range(start=min_date, end=max_date)
    
    # 1. Calculate DAU, WAU, MAU Trends
    dau_list = []
    wau_list = []
    mau_list = []
    revenue_trend_list = []
    
    for d in all_dates:
        # DAU: Unique users active on date d
        day_users = daily_active[daily_active['date'] == d]
        dau_list.append(day_users['user_id'].nunique())
        
        # WAU: Unique users active in the trailing 7 days
        w_start = d - pd.Timedelta(days=6)
        week_users = daily_active[(daily_active['date'] >= w_start) & (daily_active['date'] <= d)]
        wau_list.append(week_users['user_id'].nunique())
        
        # MAU: Unique users active in the trailing 30 days
        m_start = d - pd.Timedelta(days=29)
        month_users = daily_active[(daily_active['date'] >= m_start) & (daily_active['date'] <= d)]
        mau_list.append(month_users['user_id'].nunique())
        
        # Revenue trend (daily)
        revenue_trend_list.append(day_users['revenue'].sum())
        
    # Get latest/current metrics
    current_dau = dau_list[-1] if dau_list else 0
    current_wau = wau_list[-1] if wau_list else 0
    current_mau = mau_list[-1] if mau_list else 0
    
    # 2. Calculate Cohort Retention
    # Find cohort start date for each user
    cohort_start = df.groupby('clean_user')['clean_date'].min().dt.normalize()
    df['cohort_start'] = df['clean_user'].map(cohort_start)
    df['days_since_start'] = (df['clean_date'].dt.normalize() - df['cohort_start']).dt.days
    
    cohort_sizes = df.groupby('cohort_start')['clean_user'].nunique().to_dict()
    ret_counts = df.groupby(['cohort_start', 'days_since_start'])['clean_user'].nunique().reset_index()
    ret_counts.columns = ['cohort_start', 'days_active', 'users_active']
    ret_counts['cohort_size'] = ret_counts['cohort_start'].map(cohort_sizes)
    
    def get_overall_retention_rate(day):
        eligible_cohorts = [c for c, size in cohort_sizes.items() if (max_date - c).days >= day]
        if not eligible_cohorts:
            return 0.0
        active_sum = ret_counts[(ret_counts['cohort_start'].isin(eligible_cohorts)) & (ret_counts['days_active'] == day)]['users_active'].sum()
        total_size = sum(cohort_sizes[c] for c in eligible_cohorts)
        return (active_sum / total_size) * 100 if total_size > 0 else 0.0
        
    retention_rate = get_overall_retention_rate(7)  # standard D7 retention
    day_1_ret = get_overall_retention_rate(1)
    day_7_ret = retention_rate
    day_30_ret = get_overall_retention_rate(30)
    
    # 3. Calculate Revenue growth
    total_rev = df['revenue_clean'].sum()
    
    # Weekly revenue comparison
    df['week_period'] = df['clean_date'].dt.to_period('W')
    weekly_rev = df.groupby('week_period')['revenue_clean'].sum()
    if len(weekly_rev) >= 2:
        prev_week_rev = weekly_rev.iloc[-2]
        curr_week_rev = weekly_rev.iloc[-1]
        rev_growth = ((curr_week_rev - prev_week_rev) / prev_week_rev * 100) if prev_week_rev > 0 else 0.0
    else:
        rev_growth = 0.0
        
    # Prepare trends for charts
    chart_dates = [d.strftime('%Y-%m-%d') for d in all_dates]
    
    # Retention vs Churn percentages (for pie chart - using D7 retention)
    ret_percentage = round(retention_rate, 1)
    churn_percentage = round(100.0 - ret_percentage, 1)
    
    # Check metric trend status (improving/declining/neutral) compared to previous periods
    # For DAU: compare average of last 3 days vs average of preceding 3 days
    dau_status = "stable"
    if len(dau_list) >= 6:
        last_3 = np.mean(dau_list[-3:])
        prev_3 = np.mean(dau_list[-6:-3])
        if last_3 > prev_3 * 1.05:
            dau_status = "improving"
        elif last_3 < prev_3 * 0.95:
            dau_status = "declining"
            
    # For WAU: compare latest WAU with WAU 7 days ago
    wau_status = "stable"
    if len(wau_list) >= 8:
        curr = wau_list[-1]
        prev = wau_list[-8]
        if curr > prev * 1.05:
            wau_status = "improving"
        elif curr < prev * 0.95:
            wau_status = "declining"
            
    # For MAU: compare latest MAU with MAU 15 days ago
    mau_status = "stable"
    if len(mau_list) >= 16:
        curr = mau_list[-1]
        prev = mau_list[-16]
        if curr > prev * 1.03:
            mau_status = "improving"
        elif curr < prev * 0.97:
            mau_status = "declining"
            
    # For Retention: compared to D1 vs D7 slope or benchmark (e.g. D7 < 15% is declining, > 30% is improving)
    ret_status = "stable"
    if retention_rate < 15.0:
        ret_status = "declining"
    elif retention_rate > 35.0:
        ret_status = "improving"
        
    # For Revenue Growth
    rev_status = "stable"
    if rev_growth > 5.0:
        rev_status = "improving"
    elif rev_growth < -2.0:
        rev_status = "declining"
        
    return {
        "kpis": {
            "dau": {"value": int(current_dau), "status": dau_status, "label": "Daily Active Users"},
            "wau": {"value": int(current_wau), "status": wau_status, "label": "Weekly Active Users"},
            "mau": {"value": int(current_mau), "status": mau_status, "label": "Monthly Active Users"},
            "retention": {"value": round(retention_rate, 1), "status": ret_status, "label": "Day 7 Retention Rate (%)"},
            "revenue_growth": {"value": round(rev_growth, 1), "status": rev_status, "label": "Weekly Revenue Growth (%)", "has_revenue": bool(rev_col)}
        },
        "trends": {
            "dates": chart_dates,
            "dau": dau_list,
            "wau": wau_list,
            "mau": mau_list,
            "revenue": revenue_trend_list
        },
        "retention_donut": {
            "retention": ret_percentage,
            "churn": churn_percentage
        },
        "cohorts": {
            "day_1": round(day_1_ret, 1),
            "day_7": round(day_7_ret, 1),
            "day_30": round(day_30_ret, 1)
        },
        "summary": {
            "total_records": len(df),
            "unique_users": df['clean_user'].nunique(),
            "total_revenue": round(total_rev, 2),
            "start_date": min_date.strftime('%Y-%m-%d'),
            "end_date": max_date.strftime('%Y-%m-%d')
        }
    }
