from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import datetime
import uuid
from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/api/subscriptions", tags=["Subscriptions"])

@router.post("/subscribe", response_model=schemas.SubscriptionResponse)
def subscribe(
    sub_in: schemas.SubscriptionCreate,
    current_user: models.User = Depends(auth.require_role(["customer"])),
    db: Session = Depends(get_db)
):
    plan = db.query(models.SubscriptionPlan).filter(models.SubscriptionPlan.id == sub_in.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Subscription plan not found")
        
    # Check if user already has an active subscription for this plan/mess
    existing_sub = db.query(models.Subscription).filter(
        models.Subscription.customer_id == current_user.id,
        models.Subscription.plan_id == plan.id,
        models.Subscription.status == "active"
    ).first()
    
    if existing_sub:
        raise HTTPException(
            status_code=400,
            detail="You already have an active subscription for this plan"
        )
        
    # Create subscription
    sub = models.Subscription(
        customer_id=current_user.id,
        plan_id=plan.id,
        start_date=sub_in.start_date,
        end_date=sub_in.end_date,
        status="active",
        dues=0.0,
        remaining_meals=plan.max_meals
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    
    # Create payment record
    payment = models.Payment(
        subscription_id=sub.id,
        amount=plan.price,
        payment_method=sub_in.payment_method,
        status="success",
        transaction_id=f"TXN_{uuid.uuid4().hex[:12].upper()}"
    )
    db.add(payment)
    db.commit()
    db.refresh(sub)
    
    # Pre-generate meal logs for the subscription duration (excluding skips by default, which can be modified later)
    # Generate placeholders for lunch/dinner logs based on plan configuration
    curr_date = sub.start_date
    delta = datetime.timedelta(days=1)
    while curr_date <= sub.end_date:
        if plan.meal_type == "both":
            log_l = models.MealLog(subscription_id=sub.id, date=curr_date, meal_type="lunch", status="consumed")
            log_d = models.MealLog(subscription_id=sub.id, date=curr_date, meal_type="dinner", status="consumed")
            db.add(log_l)
            db.add(log_d)
        elif plan.meal_type == "lunch":
            log_l = models.MealLog(subscription_id=sub.id, date=curr_date, meal_type="lunch", status="consumed")
            db.add(log_l)
        elif plan.meal_type == "dinner":
            log_d = models.MealLog(subscription_id=sub.id, date=curr_date, meal_type="dinner", status="consumed")
            db.add(log_d)
        curr_date += delta
    db.commit()
    
    db.refresh(sub)
    return sub

@router.get("/my-subscriptions", response_model=List[schemas.SubscriptionResponse])
def get_my_subscriptions(
    current_user: models.User = Depends(auth.require_role(["customer"])),
    db: Session = Depends(get_db)
):
    return db.query(models.Subscription).filter(
        models.Subscription.customer_id == current_user.id
    ).order_by(models.Subscription.created_at.desc()).all()

@router.get("/owner-subscriptions")
def get_owner_subscriptions(
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    # Find owner's mess
    mess = db.query(models.Mess).filter(models.Mess.owner_id == current_user.id).first()
    if not mess:
        raise HTTPException(status_code=404, detail="Mess profile not found")
        
    subs = db.query(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(models.SubscriptionPlan.mess_id == mess.id)\
        .order_by(models.Subscription.created_at.desc())\
        .all()
        
    result = []
    for sub in subs:
        result.append({
            "id": sub.id,
            "customer_name": sub.customer.name,
            "customer_email": sub.customer.email,
            "customer_phone": sub.customer.phone,
            "plan_name": sub.plan.name,
            "meal_type": sub.plan.meal_type,
            "start_date": sub.start_date,
            "end_date": sub.end_date,
            "status": sub.status,
            "dues": sub.dues,
            "remaining_meals": sub.remaining_meals
        })
    return result

@router.post("/plans", response_model=schemas.SubscriptionPlanResponse)
def create_plan(
    plan_in: schemas.SubscriptionPlanCreate,
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    mess = db.query(models.Mess).filter(models.Mess.owner_id == current_user.id).first()
    if not mess:
        raise HTTPException(status_code=404, detail="Mess profile not found")
        
    plan = models.SubscriptionPlan(
        mess_id=mess.id,
        name=plan_in.name,
        type=plan_in.type,
        price=plan_in.price,
        meal_type=plan_in.meal_type,
        description=plan_in.description,
        max_meals=plan_in.max_meals
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan

@router.get("/plans/{mess_id}", response_model=List[schemas.SubscriptionPlanResponse])
def get_plans_by_mess(mess_id: int, db: Session = Depends(get_db)):
    return db.query(models.SubscriptionPlan).filter(models.SubscriptionPlan.mess_id == mess_id).all()
