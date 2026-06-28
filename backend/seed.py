import datetime
import random
import json
from sqlalchemy.orm import Session
from app.database import engine, SessionLocal, Base
from app import models, auth

def seed_database():
    # 1. Create tables
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        print("Seeding database...")
        
        # 2. Create users
        # 2a. Owner
        owner = models.User(
            name="Rahul Sharma",
            email="owner@messmate.com",
            password_hash=auth.get_password_hash("password123"),
            phone="+919876543210",
            role="owner"
        )
        db.add(owner)
        
        # 2b. Staff
        staff1 = models.User(
            name="Amit Patel",
            email="staff1@messmate.com",
            password_hash=auth.get_password_hash("password123"),
            phone="+919876543211",
            role="staff"
        )
        staff2 = models.User(
            name="Karan Kumar",
            email="staff2@messmate.com",
            password_hash=auth.get_password_hash("password123"),
            phone="+919876543212",
            role="staff"
        )
        db.add(staff1)
        db.add(staff2)
        
        # 2c. Customers (10 test customers)
        customers = []
        cust_names = [
            "Aarav Mehta", "Ishaan Roy", "Aditya Sen", "Vihaan Rao",
            "Ananya Nair", "Diya Sharma", "Sneha Iyer", "Rohan Joshi",
            "Pooja Deshmukh", "Siddharth Verma"
        ]
        for i, name in enumerate(cust_names):
            cust = models.User(
                name=name,
                email=f"customer{i+1}@messmate.com",
                password_hash=auth.get_password_hash("password123"),
                phone=f"+9199988877{i:02d}",
                role="customer"
            )
            db.add(cust)
            customers.append(cust)
            
        db.commit()
        db.refresh(owner)
        db.refresh(staff1)
        db.refresh(staff2)
        for c in customers:
            db.refresh(c)

        print(f"Created users: 1 Owner, 2 Staff, {len(customers)} Customers.")

        # 3. Create Mess
        mess = models.Mess(
            owner_id=owner.id,
            name="Annapurna Tiffin & Mess Services",
            description="Homemade healthy and hygienic meals cooked with fresh ingredients. Specializing in North Indian and Gujarati meals.",
            address="Sector 62, Noida, Uttar Pradesh, 201301",
            latitude=28.6273,
            longitude=77.3725,
            image_url="https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=500&q=80",
            rating=4.5,
            contact_number="+919876543210"
        )
        db.add(mess)
        db.commit()
        db.refresh(mess)
        print(f"Created Mess: {mess.name}")

        # 4. Create Plans
        plan_monthly = models.SubscriptionPlan(
            mess_id=mess.id,
            name="Premium Monthly (Lunch + Dinner)",
            type="monthly",
            price=3200.00,
            meal_type="both",
            description="Full monthly subscription including lunch and dinner. Authentic homestyle meals.",
            max_meals=60
        )
        plan_weekly_lunch = models.SubscriptionPlan(
            mess_id=mess.id,
            name="Weekly Lunch Box",
            type="weekly",
            price=600.00,
            meal_type="lunch",
            description="Lunch only box for 6 days (Mon-Sat). Ideal for office goers.",
            max_meals=6
        )
        plan_weekly_both = models.SubscriptionPlan(
            mess_id=mess.id,
            name="Weekly Combo (Lunch + Dinner)",
            type="weekly",
            price=1100.00,
            meal_type="both",
            description="Lunch and dinner for 6 days (Mon-Sat).",
            max_meals=12
        )
        db.add(plan_monthly)
        db.add(plan_weekly_lunch)
        db.add(plan_weekly_both)
        db.commit()
        db.refresh(plan_monthly)
        db.refresh(plan_weekly_lunch)
        db.refresh(plan_weekly_both)
        print("Created subscription plans.")

        # 5. Create Subscriptions & Payments for active/past periods
        # We will simulate data for the past 60 days.
        # Let's say subscriptions start at various times.
        today = datetime.date.today()
        start_date_base = today - datetime.timedelta(days=60)
        
        # Subscriptions list to reference
        all_subs = []
        
        # Set up subscriptions for customers
        for idx, customer in enumerate(customers):
            # We will give them two consecutive subscriptions to simulate history
            # Past subscription (Completed)
            sub_past = models.Subscription(
                customer_id=customer.id,
                plan_id=plan_monthly.id if idx % 2 == 0 else plan_weekly_both.id,
                start_date=start_date_base + datetime.timedelta(days=idx * 2),
                end_date=start_date_base + datetime.timedelta(days=idx * 2 + 28),
                status="completed",
                dues=0.0,
                remaining_meals=0,
                created_at=datetime.datetime.combine(start_date_base + datetime.timedelta(days=idx * 2), datetime.time(10, 0))
            )
            db.add(sub_past)
            db.commit()
            db.refresh(sub_past)
            all_subs.append(sub_past)
            
            # Past Payment
            payment_past = models.Payment(
                subscription_id=sub_past.id,
                amount=plan_monthly.price if idx % 2 == 0 else plan_weekly_both.price,
                payment_method="upi",
                status="success",
                transaction_id=f"TXN_PAST_{idx}_{random.randint(100000, 999999)}",
                created_at=sub_past.created_at
            )
            db.add(payment_past)

            # Active Subscription (Current)
            sub_active = models.Subscription(
                customer_id=customer.id,
                plan_id=plan_monthly.id if idx % 3 != 0 else plan_weekly_lunch.id,
                start_date=today - datetime.timedelta(days=15 + idx),
                end_date=today + datetime.timedelta(days=15 - idx),
                status="active",
                dues=0.0,
                remaining_meals=30, # dummy count
                created_at=datetime.datetime.combine(today - datetime.timedelta(days=15 + idx), datetime.time(9, 30))
            )
            db.add(sub_active)
            db.commit()
            db.refresh(sub_active)
            all_subs.append(sub_active)
            
            # Active Payment
            payment_active = models.Payment(
                subscription_id=sub_active.id,
                amount=plan_monthly.price if idx % 3 != 0 else plan_weekly_lunch.price,
                payment_method="card" if idx % 2 == 0 else "upi",
                status="success",
                transaction_id=f"TXN_ACT_{idx}_{random.randint(100000, 999999)}",
                created_at=sub_active.created_at
            )
            db.add(payment_active)
            
        db.commit()
        print(f"Created {len(all_subs)} Subscriptions and Payments.")

        # 6. Generate Historical Menu, Meal Logs, Feedbacks, and Deliveries
        # Menus for past 60 days and next 7 days
        menu_items_lunch = [
            '["Paneer Kadhai", "Dal Fry", "Tawa Roti", "Jeera Rice", "Salad"]',
            '["Aloo Gobhi", "Dal Tadka", "Roti", "Plain Rice", "Raita"]',
            '["Mix Veg Sabji", "Chana Dal", "Roti", "Veg Pulav", "Salad"]',
            '["Chole Masala", "Dal Makhani", "Bhature", "Jeera Rice", "Boondi Raita"]',
            '["Paneer Butter Masala", "Dal Tadka", "Roti", "Plain Rice", "Salad"]',
            '["Rajma Masala", "Moong Dal", "Roti", "Plain Rice", "Raita"]'
        ]
        
        menu_items_dinner = [
            '["Sev Tamatar", "Moong Dal", "Roti", "Plain Rice", "Salad"]',
            '["Bhindi Fry", "Dal Fry", "Roti", "Plain Rice", "Raita"]',
            '["Paneer Bhurji", "Chana Dal", "Roti", "Plain Rice", "Salad"]',
            '["Baingan Bharta", "Dal Tadka", "Roti", "Jeera Rice", "Salad"]',
            '["Kadhi Pakoda", "Aloo Beans", "Roti", "Plain Rice", "Salad"]',
            '["Chicken Curry", "Dal Fry", "Roti", "Plain Rice", "Salad"]' # Non-veg option
        ]

        # Feedbacks templates
        positive_feedbacks = [
            "Food was absolutely delicious! Paneer was very soft.",
            "Loved the Dal Tadka and hot Roti. Packaging was neat.",
            "Really clean and tasty meal, not too spicy. Very satisfied.",
            "Aloo gobhi was awesome today, tastes just like home.",
            "On-time delivery, warm food, and great quantity.",
            "Super quality food! Highly recommended."
        ]
        
        neutral_feedbacks = [
            "Decent meal. Roti was a bit dry but taste was fine.",
            "Good taste but the quantity of dal was a bit less today.",
            "Okay experience, food was standard homestyle.",
            "Food was good, but packaging was a little messy.",
            "Average taste. Sev Tamatar was a bit too sweet."
        ]
        
        negative_feedbacks = [
            "Food was too oily and spicy today, had stomach pain.",
            "Delivery was late by 45 minutes, food was completely cold.",
            "Packaging was leaking, oil spilled all over the tiffin box.",
            "Dal tadka was tasteless and watery. Disappointed.",
            "The chapati was burnt and hard to chew."
        ]

        print("Generating historical meal logs and feedback...")
        
        start_date = today - datetime.timedelta(days=60)
        
        # Loop through each day
        for d_offset in range(68): # 60 days past + today + 7 days future
            current_date = start_date + datetime.timedelta(days=d_offset)
            is_future = current_date > today
            
            # Create Menus for current_date
            lunch_menu = models.DailyMenu(
                mess_id=mess.id,
                date=current_date,
                meal_type="lunch",
                items=menu_items_lunch[d_offset % len(menu_items_lunch)],
                is_special=(d_offset % 7 == 3) # Special lunch on Sundays/Wednesdays
            )
            dinner_menu = models.DailyMenu(
                mess_id=mess.id,
                date=current_date,
                meal_type="dinner",
                items=menu_items_dinner[d_offset % len(menu_items_dinner)],
                is_special=False
            )
            db.add(lunch_menu)
            db.add(dinner_menu)
            
            # Only create Meal Logs & Feedback for past/present days
            if not is_future:
                # Find active subscriptions on this date
                subs_active_on_date = [
                    s for s in all_subs 
                    if s.start_date <= current_date <= s.end_date
                ]
                
                for sub in subs_active_on_date:
                    # Decide statuses
                    # Standard consumer is consumed. Weekend has higher skip rate.
                    is_weekend = current_date.weekday() in [5, 6]
                    
                    for meal_type in ["lunch", "dinner"]:
                        # If plan doesn't support meal type, skip
                        if sub.plan.meal_type != "both" and sub.plan.meal_type != meal_type:
                            continue
                            
                        # Roll status: Consumed vs Skipped vs Extra
                        status_roll = random.random()
                        
                        # Particular customer (e.g. Customer 4, index 3) has extremely high skip rate to show churn detection
                        is_churn_case = (sub.customer_id == customers[3].id)
                        
                        if is_churn_case:
                            skip_threshold = 0.50 if is_weekend else 0.35
                        else:
                            skip_threshold = 0.25 if is_weekend else 0.08
                            
                        if status_roll < skip_threshold:
                            status = "skipped"
                        elif status_roll > 0.96 and not is_weekend:
                            status = "extra"
                        else:
                            status = "consumed"
                            
                        # Create log
                        log = models.MealLog(
                            subscription_id=sub.id,
                            date=current_date,
                            meal_type=meal_type,
                            status=status
                        )
                        db.add(log)
                        db.commit()
                        db.refresh(log)
                        
                        # Create delivery log if status is consumed or extra
                        if status in ["consumed", "extra"]:
                            staff_choice = random.choice([staff1.id, staff2.id, None]) # None represents owner self-delivery
                            deliv_status = "delivered" if current_date < today else "pending"
                            
                            delivery = models.Delivery(
                                meal_log_id=log.id,
                                staff_id=staff_choice,
                                status=deliv_status,
                                collected_tiffins=(random.random() > 0.15) if deliv_status == "delivered" else False,
                                notes="Delivered to reception" if (random.random() > 0.8 and deliv_status == "delivered") else None
                            )
                            db.add(delivery)
                            
                            # Randomly create Customer Feedback for consumed meals (approx 20% participation)
                            if current_date < today and random.random() < 0.20:
                                # Determine ratings and comments based on customer satisfaction profile
                                # Customer 4 is unhappy
                                if is_churn_case:
                                    rating_taste = random.randint(1, 3)
                                    rating_qty = random.randint(1, 3)
                                    rating_qual = random.randint(1, 2)
                                    rating_pack = random.randint(2, 4)
                                    rating_del = random.randint(1, 3)
                                    comment = random.choice(negative_feedbacks)
                                    sentiment = "negative"
                                else:
                                    roll_feedback = random.random()
                                    if roll_feedback > 0.35: # Positive
                                        rating_taste = random.randint(4, 5)
                                        rating_qty = random.randint(4, 5)
                                        rating_qual = random.randint(4, 5)
                                        rating_pack = random.randint(4, 5)
                                        rating_del = random.randint(4, 5)
                                        comment = random.choice(positive_feedbacks)
                                        sentiment = "positive"
                                    elif roll_feedback > 0.08: # Neutral
                                        rating_taste = random.randint(3, 4)
                                        rating_qty = random.randint(3, 4)
                                        rating_qual = random.randint(3, 4)
                                        rating_pack = random.randint(3, 4)
                                        rating_del = random.randint(3, 4)
                                        comment = random.choice(neutral_feedbacks)
                                        sentiment = "neutral"
                                    else: # Negative
                                        rating_taste = random.randint(1, 3)
                                        rating_qty = random.randint(1, 3)
                                        rating_qual = random.randint(1, 2)
                                        rating_pack = random.randint(1, 3)
                                        rating_del = random.randint(1, 3)
                                        comment = random.choice(negative_feedbacks)
                                        sentiment = "negative"

                                feedback = models.Feedback(
                                    customer_id=sub.customer_id,
                                    mess_id=mess.id,
                                    date=current_date,
                                    meal_type=meal_type,
                                    rating_taste=rating_taste,
                                    rating_quantity=rating_qty,
                                    rating_quality=rating_qual,
                                    rating_packaging=rating_pack,
                                    rating_delivery=rating_del,
                                    comment=comment,
                                    sentiment=sentiment
                                )
                                db.add(feedback)
                                db.commit()
                                db.refresh(feedback)
                                
                                # Update feedback ID back in log
                                log.feedback_id = feedback.id
                                db.add(log)
                                db.commit()

        db.commit()
        print("Database seeded successfully with historical logs!")
        
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
