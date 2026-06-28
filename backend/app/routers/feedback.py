from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
import datetime
from app.database import get_db
from app import models, schemas, auth
from app.ml.sentiment_analyzer import analyze_feedback_text

router = APIRouter(prefix="/api/feedback", tags=["Feedback & Reviews"])

@router.post("", response_model=schemas.FeedbackResponse)
def submit_feedback(
    fb_in: schemas.FeedbackCreate,
    current_user: models.User = Depends(auth.require_role(["customer"])),
    db: Session = Depends(get_db)
):
    # Verify customer is subscribed to the mess
    sub = db.query(models.Subscription)\
        .join(models.SubscriptionPlan)\
        .filter(
            models.Subscription.customer_id == current_user.id,
            models.SubscriptionPlan.mess_id == fb_in.mess_id
        ).first()
        
    if not sub:
        raise HTTPException(
            status_code=400,
            detail="You can only leave feedback for messes you are subscribed to."
        )

    # Perform AI sentiment analysis on the text comment
    sentiment = "neutral"
    if fb_in.comment:
        sentiment, _, _ = analyze_feedback_text(fb_in.comment)
        
    # Create feedback
    fb = models.Feedback(
        customer_id=current_user.id,
        mess_id=fb_in.mess_id,
        date=fb_in.date,
        meal_type=fb_in.meal_type,
        rating_taste=fb_in.rating_taste,
        rating_quantity=fb_in.rating_quantity,
        rating_quality=fb_in.rating_quality,
        rating_packaging=fb_in.rating_packaging,
        rating_delivery=fb_in.rating_delivery,
        comment=fb_in.comment,
        sentiment=sentiment
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    
    # Update the corresponding MealLog feedback_id
    meal_log = db.query(models.MealLog).filter(
        models.MealLog.subscription_id == sub.id,
        models.MealLog.date == fb_in.date,
        models.MealLog.meal_type == fb_in.meal_type
    ).first()
    
    if meal_log:
        meal_log.feedback_id = fb.id
        db.commit()
        
    # Recalculate average rating of the mess
    feedbacks = db.query(models.Feedback).filter(models.Feedback.mess_id == fb_in.mess_id).all()
    if feedbacks:
        all_scores = []
        for f in feedbacks:
            score = (f.rating_taste + f.rating_quantity + f.rating_quality + f.rating_packaging + f.rating_delivery) / 5.0
            all_scores.append(score)
        avg_score = sum(all_scores) / len(all_scores)
        
        mess = db.query(models.Mess).filter(models.Mess.id == fb_in.mess_id).first()
        if mess:
            mess.rating = round(avg_score, 1)
            db.commit()

    return fb

@router.get("/mess/{mess_id}")
def get_mess_feedbacks(mess_id: int, db: Session = Depends(get_db)):
    feedbacks = db.query(models.Feedback).filter(models.Feedback.mess_id == mess_id).order_by(models.Feedback.created_at.desc()).all()
    result = []
    for f in feedbacks:
        result.append({
            "id": f.id,
            "customer_name": f.customer.name,
            "date": f.date,
            "meal_type": f.meal_type,
            "average_rating": round((f.rating_taste + f.rating_quantity + f.rating_quality + f.rating_packaging + f.rating_delivery) / 5.0, 1),
            "comment": f.comment,
            "sentiment": f.sentiment,
            "created_at": f.created_at
        })
    return result

@router.get("/dashboard")
def get_feedback_dashboard_metrics(
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    mess = db.query(models.Mess).filter(models.Mess.owner_id == current_user.id).first()
    if not mess:
        raise HTTPException(status_code=404, detail="Mess profile not found")
        
    fbs = db.query(models.Feedback).filter(models.Feedback.mess_id == mess.id).all()
    
    if not fbs:
        return {
            "averages": {"taste": 5.0, "quantity": 5.0, "quality": 5.0, "packaging": 5.0, "delivery": 5.0, "overall": 5.0},
            "sentiments": {"positive": 0, "neutral": 0, "negative": 0},
            "recent_reviews": []
        }
        
    # Compute averages
    taste = sum(f.rating_taste for f in fbs) / len(fbs)
    qty = sum(f.rating_quantity for f in fbs) / len(fbs)
    qual = sum(f.rating_quality for f in fbs) / len(fbs)
    pack = sum(f.rating_packaging for f in fbs) / len(fbs)
    deliv = sum(f.rating_delivery for f in fbs) / len(fbs)
    
    overall = (taste + qty + qual + pack + deliv) / 5.0
    
    sentiments = {
        "positive": sum(1 for f in fbs if f.sentiment == "positive"),
        "neutral": sum(1 for f in fbs if f.sentiment == "neutral"),
        "negative": sum(1 for f in fbs if f.sentiment == "negative")
    }
    
    recent = []
    # Get last 10 reviews
    sorted_fbs = sorted(fbs, key=lambda x: x.created_at, reverse=True)[:10]
    for f in sorted_fbs:
        recent.append({
            "id": f.id,
            "customer_name": f.customer.name,
            "date": f.date,
            "meal_type": f.meal_type,
            "taste": f.rating_taste,
            "qty": f.rating_quantity,
            "qual": f.rating_quality,
            "pack": f.rating_packaging,
            "deliv": f.rating_delivery,
            "comment": f.comment,
            "sentiment": f.sentiment,
            "created_at": f.created_at
        })
        
    return {
        "averages": {
            "taste": round(taste, 1),
            "quantity": round(qty, 1),
            "quality": round(qual, 1),
            "packaging": round(pack, 1),
            "delivery": round(deliv, 1),
            "overall": round(overall, 1)
        },
        "sentiments": sentiments,
        "recent_reviews": recent
    }
