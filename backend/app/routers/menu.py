from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import datetime
from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/api/menu", tags=["Menu Management"])

@router.get("/weekly/{mess_id}", response_model=List[schemas.DailyMenuResponse])
def get_weekly_menu(mess_id: int, db: Session = Depends(get_db)):
    today = datetime.date.today()
    one_week_later = today + datetime.timedelta(days=7)
    
    # Retrieve all menu records between today and 7 days later
    menus = db.query(models.DailyMenu).filter(
        models.DailyMenu.mess_id == mess_id,
        models.DailyMenu.date >= today,
        models.DailyMenu.date <= one_week_later
    ).order_by(models.DailyMenu.date.asc(), models.DailyMenu.meal_type.asc()).all()
    
    return menus

@router.post("", response_model=schemas.DailyMenuResponse)
def create_or_update_menu(
    menu_in: schemas.DailyMenuCreate,
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    mess = db.query(models.Mess).filter(models.Mess.owner_id == current_user.id).first()
    if not mess:
        raise HTTPException(status_code=404, detail="Mess profile not found")
        
    # Check if a menu already exists for this date and meal_type
    existing_menu = db.query(models.DailyMenu).filter(
        models.DailyMenu.mess_id == mess.id,
        models.DailyMenu.date == menu_in.date,
        models.DailyMenu.meal_type == menu_in.meal_type
    ).first()
    
    if existing_menu:
        # Update
        existing_menu.items = menu_in.items
        existing_menu.is_special = menu_in.is_special
        db.commit()
        db.refresh(existing_menu)
        return existing_menu
    else:
        # Create new
        menu = models.DailyMenu(
            mess_id=mess.id,
            date=menu_in.date,
            meal_type=menu_in.meal_type,
            items=menu_in.items,
            is_special=menu_in.is_special
        )
        db.add(menu)
        db.commit()
        db.refresh(menu)
        return menu
