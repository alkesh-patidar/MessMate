import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    role = Column(String, nullable=False) # "customer", "owner", "staff"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    messes = relationship("Mess", back_populates="owner")
    subscriptions = relationship("Subscription", back_populates="customer")
    feedbacks = relationship("Feedback", back_populates="customer")
    deliveries = relationship("Delivery", back_populates="staff")

class Mess(Base):
    __tablename__ = "messes"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    address = Column(String, nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    image_url = Column(String, nullable=True)
    rating = Column(Float, default=5.0)
    contact_number = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    owner = relationship("User", back_populates="messes")
    plans = relationship("SubscriptionPlan", back_populates="mess")
    menus = relationship("DailyMenu", back_populates="mess")
    feedbacks = relationship("Feedback", back_populates="mess")

class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    id = Column(Integer, primary_key=True, index=True)
    mess_id = Column(Integer, ForeignKey("messes.id"), nullable=False)
    name = Column(String, nullable=False) # e.g. "Monthly Gold", "Weekly Basic"
    type = Column(String, nullable=False) # "daily", "weekly", "monthly"
    price = Column(Float, nullable=False)
    meal_type = Column(String, nullable=False) # "lunch", "dinner", "both"
    description = Column(Text, nullable=True)
    max_meals = Column(Integer, nullable=False) # number of meals in plan

    # Relationships
    mess = relationship("Mess", back_populates="plans")
    subscriptions = relationship("Subscription", back_populates="plan")

class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String, default="active") # "active", "suspended", "completed"
    dues = Column(Float, default=0.0)
    remaining_meals = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    customer = relationship("User", back_populates="subscriptions")
    plan = relationship("SubscriptionPlan", back_populates="subscriptions")
    payments = relationship("Payment", back_populates="subscription")
    meal_logs = relationship("MealLog", back_populates="subscription")

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=False)
    amount = Column(Float, nullable=False)
    payment_method = Column(String, nullable=False) # "upi", "card", "netbanking", "wallet"
    status = Column(String, default="success") # "success", "pending", "failed"
    transaction_id = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    subscription = relationship("Subscription", back_populates="payments")

class DailyMenu(Base):
    __tablename__ = "daily_menus"

    id = Column(Integer, primary_key=True, index=True)
    mess_id = Column(Integer, ForeignKey("messes.id"), nullable=False)
    date = Column(Date, nullable=False)
    meal_type = Column(String, nullable=False) # "lunch", "dinner"
    items = Column(Text, nullable=False) # JSON list or string of food items
    is_special = Column(Boolean, default=False)

    # Relationships
    mess = relationship("Mess", back_populates="menus")

class MealLog(Base):
    __tablename__ = "meal_logs"

    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=False)
    date = Column(Date, nullable=False)
    meal_type = Column(String, nullable=False) # "lunch", "dinner"
    status = Column(String, default="consumed") # "consumed", "skipped", "extra"
    feedback_id = Column(Integer, nullable=True) # links to feedback, if left

    # Relationships
    subscription = relationship("Subscription", back_populates="meal_logs")
    delivery = relationship("Delivery", back_populates="meal_log", uselist=False)

class Feedback(Base):
    __tablename__ = "feedbacks"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    mess_id = Column(Integer, ForeignKey("messes.id"), nullable=False)
    date = Column(Date, nullable=False)
    meal_type = Column(String, nullable=False) # "lunch", "dinner"
    rating_taste = Column(Integer, nullable=False)
    rating_quantity = Column(Integer, nullable=False)
    rating_quality = Column(Integer, nullable=False)
    rating_packaging = Column(Integer, nullable=False)
    rating_delivery = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    sentiment = Column(String, default="neutral") # "positive", "neutral", "negative"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    customer = relationship("User", back_populates="feedbacks")
    mess = relationship("Mess", back_populates="feedbacks")

class Delivery(Base):
    __tablename__ = "deliveries"

    id = Column(Integer, primary_key=True, index=True)
    meal_log_id = Column(Integer, ForeignKey("meal_logs.id"), nullable=False)
    staff_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Nullable for unassigned or self delivery
    status = Column(String, default="pending") # "pending", "assigned", "in_transit", "delivered", "failed"
    collected_tiffins = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    meal_log = relationship("MealLog", back_populates="delivery")
    staff = relationship("User", back_populates="deliveries")
