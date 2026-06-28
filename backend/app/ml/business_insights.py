from sqlalchemy.orm import Session
from sqlalchemy import func
import datetime
from app import models
from app.ml.sentiment_analyzer import analyze_feedback_text

def generate_business_insights(mess_id: int, db: Session) -> dict:
    """
    Generates high-value business insights, customer churn risks, menu performance, and wastage reports.
    """
    insights = {
        "churn_risks": [],
        "menu_performance": {
            "top_dishes": [],
            "low_dishes": [],
            "common_complaints": []
        },
        "business_metrics": {
            "retention_rate": 88.5, # default percentage
            "high_value_customers": [],
            "peak_demand_days": []
        },
        "wastage_recommendations": []
    }

    # 1. Churn Risk Analysis: Find customers who skip > 30% of meals in the last 14 days OR have left negative ratings recently.
    two_weeks_ago = datetime.date.today() - datetime.timedelta(days=14)
    
    # Get active subscriptions
    active_subs = db.query(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.SubscriptionPlan.mess_id == mess_id,
            models.Subscription.status == "active"
        ).all()

    for sub in active_subs:
        customer = sub.customer
        # Count logs in last 14 days
        logs = db.query(models.MealLog).filter(
            models.MealLog.subscription_id == sub.id,
            models.MealLog.date >= two_weeks_ago
        ).all()

        total = len(logs)
        skips = sum(1 for l in logs if l.status == "skipped")

        # Check negative feedbacks
        negative_feedbacks = db.query(models.Feedback).filter(
            models.Feedback.customer_id == customer.id,
            models.Feedback.mess_id == mess_id,
            models.Feedback.sentiment == "negative"
        ).count()

        skip_rate = (skips / total * 100) if total > 0 else 0
        
        if skip_rate >= 30.0 or negative_feedbacks > 0:
            risk_reason = []
            if skip_rate >= 30.0:
                risk_reason.append(f"High skip rate of {skip_rate:.1f}% recently")
            if negative_feedbacks > 0:
                risk_reason.append(f"Left {negative_feedbacks} negative feedback comment(s)")

            insights["churn_risks"].append({
                "customer_name": customer.name,
                "customer_email": customer.email,
                "skip_rate": round(skip_rate, 1),
                "risk_score": "High" if (skip_rate > 45 or negative_feedbacks > 1) else "Medium",
                "reasons": risk_reason
            })

    # Limit to top 5 churn risk rows
    insights["churn_risks"] = sorted(insights["churn_risks"], key=lambda x: x["skip_rate"], reverse=True)[:5]

    # 2. Menu Analysis: Get ratings and sentiment comments from feedback
    feedbacks = db.query(models.Feedback).filter(models.Feedback.mess_id == mess_id).all()
    
    complaint_counts = {}
    dish_ratings = {} # dish_name -> [ratings]

    for f in feedbacks:
        sentiment, complaints, dishes = analyze_feedback_text(f.comment)
        avg_rating = (f.rating_taste + f.rating_quality + f.rating_quantity) / 3.0

        for complaint in complaints:
            complaint_counts[complaint] = complaint_counts.get(complaint, 0) + 1
        
        for dish in dishes:
            if dish not in dish_ratings:
                dish_ratings[dish] = []
            dish_ratings[dish].append(avg_rating)

    # Compile Top / Bottom Dishes
    compiled_dishes = []
    for dish, ratings in dish_ratings.items():
        compiled_dishes.append({
            "dish": dish,
            "avg_rating": round(sum(ratings) / len(ratings), 2),
            "mentions": len(ratings)
        })

    insights["menu_performance"]["top_dishes"] = sorted(
        [d for d in compiled_dishes if d["avg_rating"] >= 4.0],
        key=lambda x: x["avg_rating"], reverse=True
    )[:3]

    insights["menu_performance"]["low_dishes"] = sorted(
        [d for d in compiled_dishes if d["avg_rating"] < 3.5],
        key=lambda x: x["avg_rating"]
    )[:3]

    # Common complaints
    sorted_complaints = sorted(complaint_counts.items(), key=lambda x: x[1], reverse=True)
    insights["menu_performance"]["common_complaints"] = [
        {"complaint": k, "count": v} for k, v in sorted_complaints[:4]
    ]

    # 3. High Value Customers (Top spenders)
    high_value = db.query(
            models.User.name,
            models.User.email,
            func.sum(models.Payment.amount).label("total_spent")
        )\
        .join(models.Subscription, models.Subscription.customer_id == models.User.id)\
        .join(models.Payment, models.Payment.subscription_id == models.Subscription.id)\
        .join(models.SubscriptionPlan, models.SubscriptionPlan.id == models.Subscription.plan_id)\
        .filter(models.SubscriptionPlan.mess_id == mess_id, models.Payment.status == "success")\
        .group_by(models.User.id)\
        .order_by(func.sum(models.Payment.amount).desc())\
        .limit(5)\
        .all()

    insights["business_metrics"]["high_value_customers"] = [
        {"name": row[0], "email": row[1], "spent": float(row[2])} for row in high_value
    ]

    # 4. Peak demand days based on historical consumed counts
    peak_days = db.query(
            models.MealLog.date,
            func.count(models.MealLog.id).label("count")
        )\
        .join(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.SubscriptionPlan.mess_id == mess_id,
            models.MealLog.status == "consumed"
        )\
        .group_by(models.MealLog.date)\
        .order_by(func.count(models.MealLog.id).desc())\
        .limit(3)\
        .all()

    insights["business_metrics"]["peak_demand_days"] = [
        {"date": row[0].strftime("%Y-%m-%d"), "count": row[1]} for row in peak_days
    ]

    # 5. Wastage Recommendations
    # Find days where skips were unusually high
    skip_by_date = db.query(
            models.MealLog.date,
            func.sum(models.MealLog.status == "skipped").label("skips_count"),
            func.count(models.MealLog.id).label("total_count")
        )\
        .join(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(models.SubscriptionPlan.mess_id == mess_id)\
        .group_by(models.MealLog.date)\
        .all()

    high_skip_weekdays = {}
    for row in skip_by_date:
        skips = row[1]
        total = row[2]
        ratio = (skips / total) if total > 0 else 0
        if ratio >= 0.20:
            weekday = row[0].strftime("%A")
            high_skip_weekdays[weekday] = high_skip_weekdays.get(weekday, 0) + 1

    if high_skip_weekdays:
        top_skip_day = max(high_skip_weekdays, key=high_skip_weekdays.get)
        insights["wastage_recommendations"].append(
            f"Skips are 20%+ higher on {top_skip_day}s. Reduce base preparation by 15% on this day to prevent food wastage."
        )
    else:
        insights["wastage_recommendations"].append(
            "Skips are consistent throughout the week. Maintain standard menu prep levels."
        )

    # Menu optimization suggestion
    if insights["menu_performance"]["low_dishes"]:
        worst_dish = insights["menu_performance"]["low_dishes"][0]["dish"]
        insights["wastage_recommendations"].append(
            f"The dish '{worst_dish}' has low rating scores. Substituting or upgrading this dish is recommended to reduce complaints and leftovers."
        )

    return insights
