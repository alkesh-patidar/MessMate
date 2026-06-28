from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import datetime
import json
from app.database import get_db
from app import models, auth
from app.ml.demand_predictor import predict_meal_demand
from app.ml.ingredient_predictor import predict_ingredients
from app.ml.business_insights import generate_business_insights

router = APIRouter(prefix="/api/ai", tags=["AI Analytics"])

@router.get("/predict-demand/{mess_id}")
def get_predicted_demand(
    mess_id: int,
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    # Verify owner owns this mess
    mess = db.query(models.Mess).filter(models.Mess.id == mess_id, models.Mess.owner_id == current_user.id).first()
    if not mess:
        raise HTTPException(status_code=403, detail="Unauthorized access to this mess's statistics.")
        
    tomorrow = datetime.date.today() + datetime.timedelta(days=1)
    
    # Predict lunch & dinner
    predicted_lunch = predict_meal_demand(mess_id, tomorrow, "lunch", db)
    predicted_dinner = predict_meal_demand(mess_id, tomorrow, "dinner", db)
    
    # Count currently scheduled skips and extra meals for tomorrow
    skips_lunch = db.query(models.MealLog).join(models.Subscription).join(models.SubscriptionPlan)\
        .filter(models.SubscriptionPlan.mess_id == mess_id, models.MealLog.date == tomorrow, models.MealLog.meal_type == "lunch", models.MealLog.status == "skipped").count()
    extras_lunch = db.query(models.MealLog).join(models.Subscription).join(models.SubscriptionPlan)\
        .filter(models.SubscriptionPlan.mess_id == mess_id, models.MealLog.date == tomorrow, models.MealLog.meal_type == "lunch", models.MealLog.status == "extra").count()
        
    skips_dinner = db.query(models.MealLog).join(models.Subscription).join(models.SubscriptionPlan)\
        .filter(models.SubscriptionPlan.mess_id == mess_id, models.MealLog.date == tomorrow, models.MealLog.meal_type == "dinner", models.MealLog.status == "skipped").count()
    extras_dinner = db.query(models.MealLog).join(models.Subscription).join(models.SubscriptionPlan)\
        .filter(models.SubscriptionPlan.mess_id == mess_id, models.MealLog.date == tomorrow, models.MealLog.meal_type == "dinner", models.MealLog.status == "extra").count()

    return {
        "date": tomorrow.strftime("%Y-%m-%d"),
        "lunch": {
            "prediction": predicted_lunch,
            "scheduled_skips": skips_lunch,
            "scheduled_extras": extras_lunch
        },
        "dinner": {
            "prediction": predicted_dinner,
            "scheduled_skips": skips_dinner,
            "scheduled_extras": extras_dinner
        }
    }

@router.get("/predict-ingredients/{mess_id}")
def get_predicted_ingredients(
    mess_id: int,
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    mess = db.query(models.Mess).filter(models.Mess.id == mess_id, models.Mess.owner_id == current_user.id).first()
    if not mess:
        raise HTTPException(status_code=403, detail="Unauthorized access to this mess's statistics.")
        
    tomorrow = datetime.date.today() + datetime.timedelta(days=1)
    
    # Grabs tomorrow's menu
    lunch_menu = db.query(models.DailyMenu).filter(models.DailyMenu.mess_id == mess_id, models.DailyMenu.date == tomorrow, models.DailyMenu.meal_type == "lunch").first()
    dinner_menu = db.query(models.DailyMenu).filter(models.DailyMenu.mess_id == mess_id, models.DailyMenu.date == tomorrow, models.DailyMenu.meal_type == "dinner").first()
    
    # Predict tomorrow's meal counts
    predicted_lunch = predict_meal_demand(mess_id, tomorrow, "lunch", db)
    predicted_dinner = predict_meal_demand(mess_id, tomorrow, "dinner", db)
    
    lunch_items = []
    if lunch_menu:
        try:
            lunch_items = json.loads(lunch_menu.items)
        except Exception:
            lunch_items = [item.strip() for item in lunch_menu.items.replace('[', '').replace(']', '').replace('"', '').split(',')]

    dinner_items = []
    if dinner_menu:
        try:
            dinner_items = json.loads(dinner_menu.items)
        except Exception:
            dinner_items = [item.strip() for item in dinner_menu.items.replace('[', '').replace(']', '').replace('"', '').split(',')]
            
    # Calculate ingredients
    lunch_ingredients = predict_ingredients(lunch_items, predicted_lunch)
    dinner_ingredients = predict_ingredients(dinner_items, predicted_dinner)
    
    # Combine ingredients
    combined = {}
    
    def add_ingredients(ing_dict):
        for name, qty in ing_dict.items():
            val = float(qty.split()[0])
            unit = qty.split()[1] if len(qty.split()) > 1 else ""
            key = f"{name} ({unit})" if unit else name
            combined[key] = combined.get(key, 0.0) + val

    add_ingredients(lunch_ingredients)
    add_ingredients(dinner_ingredients)
    
    # Re-format combined ingredients
    formatted_combined = []
    for k, v in combined.items():
        if "pcs" in k:
            formatted_combined.append({"ingredient": k, "quantity": f"{int(v)} pcs"})
        elif "L" in k or "Liters" in k:
            formatted_combined.append({"ingredient": k.split(" (")[0], "quantity": f"{v:.2f} L"})
        else:
            formatted_combined.append({"ingredient": k.split(" (")[0], "quantity": f"{v:.2f} Kg"})

    return {
        "date": tomorrow.strftime("%Y-%m-%d"),
        "lunch_menu": lunch_items,
        "lunch_count": predicted_lunch,
        "dinner_menu": dinner_items,
        "dinner_count": predicted_dinner,
        "ingredients": formatted_combined
    }

@router.get("/business-insights/{mess_id}")
def get_insights(
    mess_id: int,
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    mess = db.query(models.Mess).filter(models.Mess.id == mess_id, models.Mess.owner_id == current_user.id).first()
    if not mess:
        raise HTTPException(status_code=403, detail="Unauthorized access to this mess's statistics.")
        
    return generate_business_insights(mess_id, db)
