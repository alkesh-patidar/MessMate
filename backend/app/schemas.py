from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Any
from datetime import datetime, date

# Auth / User Schemas
class UserBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    role: str # "customer", "owner", "staff"

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    user: UserResponse

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

# Mess Schemas
class MessBase(BaseModel):
    name: str
    description: Optional[str] = None
    address: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    image_url: Optional[str] = None
    contact_number: Optional[str] = None

class MessCreate(MessBase):
    pass

class MessResponse(MessBase):
    id: int
    owner_id: int
    rating: float
    created_at: datetime

    class Config:
        from_attributes = True

# Plan Schemas
class SubscriptionPlanBase(BaseModel):
    name: str
    type: str # "daily", "weekly", "monthly"
    price: float
    meal_type: str # "lunch", "dinner", "both"
    description: Optional[str] = None
    max_meals: int

class SubscriptionPlanCreate(SubscriptionPlanBase):
    pass

class SubscriptionPlanResponse(SubscriptionPlanBase):
    id: int
    mess_id: int

    class Config:
        from_attributes = True

# Subscription Schemas
class SubscriptionCreate(BaseModel):
    plan_id: int
    start_date: date
    end_date: date
    payment_method: str

class SubscriptionResponse(BaseModel):
    id: int
    customer_id: int
    plan_id: int
    start_date: date
    end_date: date
    status: str
    dues: float
    remaining_meals: int
    created_at: datetime
    plan: SubscriptionPlanResponse

    class Config:
        from_attributes = True

# Payment Schemas
class PaymentCreate(BaseModel):
    subscription_id: int
    amount: float
    payment_method: str

class PaymentResponse(BaseModel):
    id: int
    subscription_id: int
    amount: float
    payment_method: str
    status: str
    transaction_id: str
    created_at: datetime

    class Config:
        from_attributes = True

# Menu Schemas
class DailyMenuBase(BaseModel):
    date: date
    meal_type: str # "lunch", "dinner"
    items: str # JSON list of items (e.g. '["Dal", "Rice", "Roti", "Paneer"]')
    is_special: bool = False

class DailyMenuCreate(DailyMenuBase):
    pass

class DailyMenuResponse(DailyMenuBase):
    id: int
    mess_id: int

    class Config:
        from_attributes = True

# Meal Log Schemas
class MealLogResponse(BaseModel):
    id: int
    subscription_id: int
    date: date
    meal_type: str
    status: str # "consumed", "skipped", "extra"
    feedback_id: Optional[int] = None

    class Config:
        from_attributes = True

# Feedback Schemas
class FeedbackCreate(BaseModel):
    mess_id: int
    date: date
    meal_type: str
    rating_taste: int = Field(..., ge=1, le=5)
    rating_quantity: int = Field(..., ge=1, le=5)
    rating_quality: int = Field(..., ge=1, le=5)
    rating_packaging: int = Field(..., ge=1, le=5)
    rating_delivery: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None

class FeedbackResponse(BaseModel):
    id: int
    customer_id: int
    mess_id: int
    date: date
    meal_type: str
    rating_taste: int
    rating_quantity: int
    rating_quality: int
    rating_packaging: int
    rating_delivery: int
    comment: Optional[str] = None
    sentiment: str
    created_at: datetime

    class Config:
        from_attributes = True

# Delivery Schemas
class DeliveryUpdate(BaseModel):
    status: str # "pending", "assigned", "in_transit", "delivered", "failed"
    collected_tiffins: Optional[bool] = None
    notes: Optional[str] = None

class DeliveryResponse(BaseModel):
    id: int
    meal_log_id: int
    staff_id: Optional[int] = None
    status: str
    collected_tiffins: bool
    notes: Optional[str] = None
    updated_at: datetime
    meal_log: MealLogResponse

    class Config:
        from_attributes = True
