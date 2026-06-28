from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import datetime
from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/api/meals", tags=["Meal Management"])

class MealRequest(BaseModel):
    date: datetime.date
    meal_type: str # "lunch", "dinner"

@router.post("/skip")
def skip_meal(
    req: MealRequest,
    current_user: models.User = Depends(auth.require_role(["customer"])),
    db: Session = Depends(get_db)
):
    # Find active subscription
    sub = db.query(models.Subscription).filter(
        models.Subscription.customer_id == current_user.id,
        models.Subscription.status == "active",
        models.Subscription.start_date <= req.date,
        models.Subscription.end_date >= req.date
    ).first()
    
    if not sub:
        raise HTTPException(
            status_code=400,
            detail="No active subscription found covering this date."
        )
        
    # Check if a log already exists for this date and meal_type
    log = db.query(models.MealLog).filter(
        models.MealLog.subscription_id == sub.id,
        models.MealLog.date == req.date,
        models.MealLog.meal_type == req.req.meal_type if hasattr(req, 'req') else models.MealLog.meal_type == req.meal_type
    ).first()
    
    if log:
        if log.status == "skipped":
            return {"message": "Meal already marked as skipped."}
        elif log.status == "consumed":
            # If changed from consumed to skipped, restore remaining meal count
            log.status = "skipped"
            sub.remaining_meals += 1
        elif log.status == "extra":
            # If they had requested an extra meal but now want to skip it, delete/cancel the extra meal
            log.status = "skipped"
            sub.remaining_meals += 1
    else:
        # Create a new skip log
        log = models.MealLog(
            subscription_id=sub.id,
            date=req.date,
            meal_type=req.meal_type,
            status="skipped"
        )
        db.add(log)
        sub.remaining_meals += 1
        
    db.commit()
    return {"message": f"Successfully skipped {req.meal_type} on {req.date}."}

@router.post("/extra")
def request_extra_meal(
    req: MealRequest,
    current_user: models.User = Depends(auth.require_role(["customer"])),
    db: Session = Depends(get_db)
):
    # Find active subscription
    sub = db.query(models.Subscription).filter(
        models.Subscription.customer_id == current_user.id,
        models.Subscription.status == "active",
        models.Subscription.start_date <= req.date,
        models.Subscription.end_date >= req.date
    ).first()
    
    if not sub:
        raise HTTPException(
            status_code=400,
            detail="No active subscription found covering this date."
        )
        
    # Create an extra meal log
    log = models.MealLog(
        subscription_id=sub.id,
        date=req.date,
        meal_type=req.meal_type,
        status="extra"
    )
    db.add(log)
    
    # Deduct from remaining meals, or charge extra if remaining meals is 0
    if sub.remaining_meals > 0:
        sub.remaining_meals -= 1
    else:
        # Add dues (prorated extra meal charge, let's say 70 Rupees per extra meal)
        sub.dues += 70.00
        
    db.commit()
    
    # Generate delivery log for extra meal
    db.refresh(log)
    # Find mess owner id to see who handles delivery
    mess = sub.plan.mess
    # Assign delivery (unassigned initially)
    delivery = models.Delivery(
        meal_log_id=log.id,
        status="pending",
        collected_tiffins=False
    )
    db.add(delivery)
    db.commit()
    
    return {"message": f"Extra {req.meal_type} requested for {req.date}.", "remaining_meals": sub.remaining_meals, "dues": sub.dues}

@router.get("/my-logs")
def get_my_meal_logs(
    current_user: models.User = Depends(auth.require_role(["customer"])),
    db: Session = Depends(get_db)
):
    sub = db.query(models.Subscription).filter(
        models.Subscription.customer_id == current_user.id,
        models.Subscription.status == "active"
    ).first()
    
    if not sub:
        return {
            "stats": {"total": 0, "consumed": 0, "skipped": 0, "extra": 0, "remaining": 0},
            "logs": []
        }
        
    logs = db.query(models.MealLog).filter(
        models.MealLog.subscription_id == sub.id
    ).order_by(models.MealLog.date.desc(), models.MealLog.meal_type.desc()).all()
    
    stats = {
        "total": len(logs),
        "consumed": sum(1 for l in logs if l.status == "consumed"),
        "skipped": sum(1 for l in logs if l.status == "skipped"),
        "extra": sum(1 for l in logs if l.status == "extra"),
        "remaining": sub.remaining_meals,
        "dues": sub.dues
    }
    
    return {
        "stats": stats,
        "logs": [
            {
                "id": l.id,
                "date": l.date,
                "meal_type": l.meal_type,
                "status": l.status,
                "feedback_id": l.feedback_id
            } for l in logs
        ]
    }

@router.get("/today-counts")
def get_today_meal_counts(
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    mess = db.query(models.Mess).filter(models.Mess.owner_id == current_user.id).first()
    if not mess:
        raise HTTPException(status_code=404, detail="Mess not found")
        
    today = datetime.date.today()
    
    # Fetch all logs for today associated with subscriptions of this mess
    logs = db.query(models.MealLog)\
        .join(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.SubscriptionPlan.mess_id == mess.id,
            models.MealLog.date == today
        ).all()
        
    counts = {
        "lunch": {"total": 0, "consumed": 0, "skipped": 0, "extra": 0},
        "dinner": {"total": 0, "consumed": 0, "skipped": 0, "extra": 0}
    }
    
    for l in logs:
        mt = l.meal_type
        status = l.status
        if mt in counts:
            counts[mt]["total"] += 1
            counts[mt][status] += 1
            
    # Final counts represents what actually needs to be cooked: consumed + extra
    counts["lunch"]["final_count"] = counts["lunch"]["consumed"] + counts["lunch"]["extra"]
    counts["dinner"]["final_count"] = counts["dinner"]["consumed"] + counts["dinner"]["extra"]
    
    # Active customer list count
    active_customers = db.query(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.SubscriptionPlan.mess_id == mess.id,
            models.Subscription.status == "active"
        ).count()
        
    return {
        "date": today,
        "active_subscribers": active_customers,
        "counts": counts
    }
