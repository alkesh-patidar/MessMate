import datetime
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from app import models

def predict_meal_demand(mess_id: int, target_date: datetime.date, meal_type: str, db: Session) -> int:
    """
    Predict the meal demand (number of meals) for a given mess, date, and meal type.
    Uses historical meal logs to train a Ridge regression model if sufficient data exists,
    otherwise falls back to a rolling average calculation with noise.
    """
    # 1. Fetch active subscriptions for this mess to find maximum potential headcount
    active_subscriptions = db.query(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.SubscriptionPlan.mess_id == mess_id,
            models.Subscription.status == "active",
            models.Subscription.start_date <= target_date,
            models.Subscription.end_date >= target_date
        ).all()
    
    total_active_subscribers = len(active_subscriptions)
    if total_active_subscribers == 0:
        return 0

    # Filter plans by meal type support
    subscribers_with_meal_type = 0
    for sub in active_subscriptions:
        plan_meal_type = sub.plan.meal_type
        if plan_meal_type == "both" or plan_meal_type == meal_type:
            subscribers_with_meal_type += 1

    if subscribers_with_meal_type == 0:
        return 0

    # 2. Get today's/tomorrow's future requests already logged in DB
    # (Skip requests & Extra requests)
    skip_requests = db.query(models.MealLog)\
        .join(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.SubscriptionPlan.mess_id == mess_id,
            models.MealLog.date == target_date,
            models.MealLog.meal_type == meal_type,
            models.MealLog.status == "skipped"
        ).count()

    extra_requests = db.query(models.MealLog)\
        .join(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.SubscriptionPlan.mess_id == mess_id,
            models.MealLog.date == target_date,
            models.MealLog.meal_type == meal_type,
            models.MealLog.status == "extra"
        ).count()

    # 3. Fetch past 60 days of meal logs for this mess to build historical dataset
    past_logs = db.query(
            models.MealLog.date,
            models.MealLog.status
        )\
        .join(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.SubscriptionPlan.mess_id == mess_id,
            models.MealLog.meal_type == meal_type,
            models.MealLog.date < target_date
        ).all()

    if len(past_logs) < 15:
        # Fallback to simple calculation if historical data is thin
        base_demand = subscribers_with_meal_type - skip_requests + extra_requests
        predicted = max(1, int(round(base_demand * 0.95)))
        return min(subscribers_with_meal_type + extra_requests, predicted)

    # 4. Process historical data into daily counts
    df = pd.DataFrame(past_logs, columns=["date", "status"])
    # Pivot to get daily count of consumed, skipped, extra
    daily_stats = df.groupby(["date", "status"]).size().unstack(fill_value=0)
    
    # Ensure columns exist
    for col in ["consumed", "skipped", "extra"]:
        if col not in daily_stats.columns:
            daily_stats[col] = 0

    daily_stats = daily_stats.reset_index()
    daily_stats["date"] = pd.to_datetime(daily_stats["date"])
    daily_stats = daily_stats.sort_values("date")

    # Add features: day_of_week, is_weekend, rolling averages
    daily_stats["day_of_week"] = daily_stats["date"].dt.dayofweek
    daily_stats["is_weekend"] = daily_stats["day_of_week"].isin([5, 6]).astype(int)
    daily_stats["total_demand"] = daily_stats["consumed"] # Actual meals served
    
    # Rolling averages (past 3 days, past 7 days)
    daily_stats["rolling_3"] = daily_stats["total_demand"].rolling(window=3, min_periods=1).mean()
    daily_stats["rolling_7"] = daily_stats["total_demand"].rolling(window=7, min_periods=1).mean()

    # Prepare features and targets
    X = daily_stats[["day_of_week", "is_weekend", "rolling_3", "rolling_7"]].values
    y = daily_stats["total_demand"].values

    # Train a simple linear/ridge regression
    from sklearn.linear_model import Ridge
    model = Ridge(alpha=1.0)
    model.fit(X, y)

    # Predict for target date
    target_dt = pd.to_datetime(target_date)
    target_day = target_dt.dayofweek
    target_weekend = 1 if target_day in [5, 6] else 0
    
    # Recent rolling stats
    last_3 = daily_stats["total_demand"].tail(3).mean() if len(daily_stats) >= 3 else daily_stats["total_demand"].mean()
    last_7 = daily_stats["total_demand"].tail(7).mean() if len(daily_stats) >= 7 else daily_stats["total_demand"].mean()

    feature_vector = np.array([[target_day, target_weekend, last_3, last_7]])
    
    # Predict and apply correction for tomorrow's known skips and extras
    predicted_base = model.predict(feature_vector)[0]
    
    # Adjust prediction based on known variables for the specific target date
    final_prediction = int(round(predicted_base - skip_requests + extra_requests))
    
    # Bounds checking
    max_possible = subscribers_with_meal_type + extra_requests
    final_prediction = max(0, min(max_possible, final_prediction))
    
    return final_prediction
