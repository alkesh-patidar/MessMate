from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/api/marketplace", tags=["Marketplace"])

@router.get("/messes", response_model=List[schemas.MessResponse])
def get_messes(search: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(models.Mess)
    if search:
        query = query.filter(
            (models.Mess.name.ilike(f"%{search}%")) |
            (models.Mess.description.ilike(f"%{search}%")) |
            (models.Mess.address.ilike(f"%{search}%"))
        )
    return query.all()

@router.get("/messes/{mess_id}")
def get_mess_details(mess_id: int, db: Session = Depends(get_db)):
    mess = db.query(models.Mess).filter(models.Mess.id == mess_id).first()
    if not mess:
        raise HTTPException(status_code=404, detail="Mess not found")
    
    # Get associated subscription plans
    plans = db.query(models.SubscriptionPlan).filter(models.SubscriptionPlan.mess_id == mess_id).all()
    
    return {
        "id": mess.id,
        "name": mess.name,
        "description": mess.description,
        "address": mess.address,
        "latitude": mess.latitude,
        "longitude": mess.longitude,
        "image_url": mess.image_url,
        "rating": mess.rating,
        "contact_number": mess.contact_number,
        "plans": plans
    }

@router.put("/messes", response_model=schemas.MessResponse)
def update_mess(
    mess_in: schemas.MessCreate,
    current_user: models.User = Depends(auth.require_role(["owner"])),
    db: Session = Depends(get_db)
):
    mess = db.query(models.Mess).filter(models.Mess.owner_id == current_user.id).first()
    if not mess:
        # Create one if somehow missing
        mess = models.Mess(owner_id=current_user.id, name=mess_in.name, address=mess_in.address)
        db.add(mess)
    else:
        mess.name = mess_in.name
        mess.description = mess_in.description
        mess.address = mess_in.address
        mess.latitude = mess_in.latitude
        mess.longitude = mess_in.longitude
        mess.image_url = mess_in.image_url
        mess.contact_number = mess_in.contact_number
        
    db.commit()
    db.refresh(mess)
    return mess
