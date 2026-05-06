import os
import sys

# Change directory to backend to ensure relative paths work
os.chdir(os.path.join(os.path.dirname(__file__), '..', 'backend'))
sys.path.append(os.getcwd())

from sqlalchemy.orm import Session
from database import SessionLocal
import database
import models
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_test_user():
    models.Base.metadata.create_all(bind=database.engine)
    db = SessionLocal()
    email = "admin@carhub.in"
    password = "password123"
    
    # Check if exists
    existing = db.query(models.User).filter(models.User.email == email).first()
    if existing:
        db.delete(existing)
        db.commit()
    
    new_user = models.User(
        name="Test Administrator",
        email=email,
        hashed_password=pwd_context.hash(password),
        points=100,
        is_member=True,
        avatar_url="https://api.dicebear.com/7.x/avataaars/svg?seed=Maya"
    )
    db.add(new_user)
    db.commit()
    print(f"Test user created: {email} / {password}")
    print(f"Database path used: {os.path.abspath('cars.db')}")
    db.close()

if __name__ == "__main__":
    create_test_user()
