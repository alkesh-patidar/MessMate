from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import datetime
from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/api/deliveries", tags=["Delivery Management"])

class AssignmentRequest(BaseModel):
    delivery_id: int
    staff_id: Optional[int] = None # Use None to represent unassigned/self delivery

@router.get("")
def get_deliveries(
    current_user: models.User = Depends(auth.require_role(["owner", "staff"])),
    db: Session = Depends(get_db)
):
    if current_user.role == "owner":
        # Find owner's mess
        mess = db.query(models.Mess).filter(models.Mess.owner_id == current_user.id).first()
        if not mess:
            raise HTTPException(status_code=404, detail="Mess not found")
            
        # Get deliveries today or pending
        today = datetime.date.today()
        deliveries = db.query(models.Delivery)\
            .join(models.MealLog)\
            .join(models.Subscription)\
            .join(models.SubscriptionPlan)\
            .filter(
                models.SubscriptionPlan.mess_id == mess.id,
                (models.MealLog.date == today) | (models.Delivery.status == "pending") | (models.Delivery.status == "assigned")
            ).order_by(models.Delivery.status.asc(), models.MealLog.meal_type.asc()).all()
    else:
        # Staff user: get assigned deliveries that are not completed or completed today
        today = datetime.date.today()
        deliveries = db.query(models.Delivery)\
            .join(models.MealLog)\
            .filter(
                models.Delivery.staff_id == current_user.id,
                (models.MealLog.date == today) | (models.Delivery.status != "delivered")
            ).order_by(models.Delivery.status.asc(), models.MealLog.meal_type.asc()).all()
            
    result = []
    for d in deliveries:
        sub = d.meal_log.subscription
        cust = sub.customer
        staff_name = d.staff.name if d.staff else "Owner (Self)"
        result.append({
            "id": d.id,
            "meal_log_id": d.meal_log_id,
            "date": d.meal_log.date,
            "meal_type": d.meal_log.meal_type,
            "customer_name": cust.name,
            "customer_address": sub.plan.mess.address if current_user.role == "owner" else f"Address: {cust.name}'s Residence (Simulated near Mess)", # Mock/simple Address
            "customer_phone": cust.phone,
            "status": d.status,
            "collected_tiffins": d.collected_tiffins,
            "notes": d.notes,
            "staff_id": d.staff_id,
            "staff_name": staff_name,
            "updated_at": d.updated_at
        })
    return result

@router.put("/{delivery_id}", response_model=schemas.DeliveryResponse)
def update_delivery_status(
    delivery_id: int,
    del_update: schemas.DeliveryUpdate,
    current_user: models.User = Depends(auth.require_role(["owner", "staff"])),
    db: Session = Depends(get_db)
):
    delivery = db.query(models.Delivery).filter(models.Delivery.id == delivery_id).first()
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery record not found")
        
    # Check permissions (staff can only update their own assigned deliveries)
    if current_user.role == "staff" and delivery.staff_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only update deliveries assigned to you")
        
    delivery.status = del_update.status
    if del_update.collected_tiffins is not None:
        delivery.collected_tiffins = del_update.collected_tiffins
    if del_update.notes is not None:
        delivery.notes = del_update.notes
        
    db.commit()
    db.refresh(delivery)
    return delivery

@router.post("/assign")
def assign_delivery_staff(
    req: AssignmentRequest,
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    delivery = db.query(models.Delivery).filter(models.Delivery.id == req.delivery_id).first()
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery record not found")
        
    # Verify staff_id exists and is actually a staff member
    if req.staff_id:
        staff_user = db.query(models.User).filter(
            models.User.id == req.staff_id,
            models.User.role == "staff"
        ).first()
        if not staff_user:
            raise HTTPException(status_code=400, detail="Invalid staff member specified")
            
    delivery.staff_id = req.staff_id
    delivery.status = "assigned" if req.staff_id else "pending"
    db.commit()
    
    return {"message": "Delivery successfully assigned.", "staff_id": req.staff_id}

@router.get("/staff-members")
def get_staff_list(
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    staff_users = db.query(models.User).filter(models.User.role == "staff").all()
    return [{"id": s.id, "name": s.name, "email": s.email, "phone": s.phone} for s in staff_users]
