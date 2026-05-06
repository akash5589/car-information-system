from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext

import models, schemas, database
from database import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)

# Security Config
SECRET_KEY = "SUPER_SECRET_KEY_FOR_DEMO"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI(title="CarInfo Hub API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount assets
if not os.path.exists("../frontend/assets"):
    os.makedirs("../frontend/assets")
app.mount("/assets", StaticFiles(directory="../frontend/assets"), name="assets")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Auth Utilities
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

# Auth Routes
@app.post("/register", response_model=schemas.User)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == user.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    db_user = models.User(
        name=user.name,
        email=user.email,
        hashed_password=get_password_hash(user.password),
        avatar_url=user.avatar_url
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

# Car Routes
@app.get("/cars", response_model=List[schemas.Car])
def read_cars(skip: int = 0, limit: int = 100, q: str = None, db: Session = Depends(get_db)):
    query = db.query(models.Car)
    if q:
        query = query.filter(models.Car.name.contains(q) | models.Car.brand.contains(q))
    return query.offset(skip).limit(limit).all()

@app.get("/cars/{car_id}", response_model=schemas.Car)
def read_car(car_id: int, db: Session = Depends(get_db)):
    db_car = db.query(models.Car).filter(models.Car.id == car_id).first()
    if db_car is None:
        raise HTTPException(status_code=404, detail="Car not found")
    return db_car

@app.get("/compare", response_model=List[schemas.Car])
def compare_cars(ids: str, db: Session = Depends(get_db)):
    id_list = [int(i) for i in ids.split(",")]
    return db.query(models.Car).filter(models.Car.id.in_(id_list)).all()

@app.post("/favorites/{car_id}")
def add_favorite(car_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = db.query(models.Favorite).filter(models.Favorite.car_id == car_id, models.Favorite.user_id == current_user.id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return {"status": "removed"}
    fav = models.Favorite(user_id=current_user.id, car_id=car_id)
    db.add(fav)
    db.commit()
    return {"status": "added"}

@app.get("/favorites", response_model=List[schemas.Car])
def get_favorites(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    favs = db.query(models.Favorite).filter(models.Favorite.user_id == current_user.id).all()
    car_ids = [f.car_id for f in favs]
    return db.query(models.Car).filter(models.Car.id.in_(car_ids)).all()

@app.post("/cars", response_model=schemas.Car)
def create_car(car: schemas.CarCreate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    db_car = models.Car(**car.dict())
    db.add(db_car)
    current_user.points += 20
    db.commit()
    db.refresh(db_car)
    return db_car

@app.get("/user/profile", response_model=schemas.User)
def get_profile(current_user: models.User = Depends(get_current_user)):
    return current_user

@app.post("/user/redeem")
def redeem_membership(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.points < 20:
        raise HTTPException(status_code=400, detail="Insufficient points. Need 20 points for 1-day membership.")
    
    current_user.points -= 20
    current_user.is_member = True
    
    # Calculate new expiry date
    now = datetime.utcnow()
    if current_user.membership_expires_at:
        expiry = datetime.fromisoformat(current_user.membership_expires_at)
        if expiry > now:
            new_expiry = expiry + timedelta(days=1)
        else:
            new_expiry = now + timedelta(days=1)
    else:
        new_expiry = now + timedelta(days=1)
    
    current_user.membership_expires_at = new_expiry.isoformat()
    db.commit()
    return {"status": "success", "message": f"1-day Membership activated! Expires on {new_expiry.strftime('%Y-%m-%d %H:%M')}"}

# Quiz Data
QUIZ_QUESTIONS = [
    {
        "id": 1,
        "type": "shadow",
        "image_url": "https://images.unsplash.com/photo-1590362891991-f776e747a588?auto=format&fit=crop&q=80&w=1000",
        "question": "Which car shadow is this?",
        "options": ["Swift", "Baleno", "i20", "Altroz"],
        "answer": "Swift"
    },
    {
        "id": 2,
        "type": "mcq",
        "question": "Which brand manufactures the 'Thar'?",
        "options": ["Tata", "Mahindra", "Maruti", "Force"],
        "answer": "Mahindra"
    },
    {
        "id": 3,
        "type": "shadow",
        "image_url": "https://images.unsplash.com/photo-1619682817481-e994891cd1f5?auto=format&fit=crop&q=80&w=1000",
        "question": "Guess this premium SUV by its shadow:",
        "options": ["Safari", "XUV700", "Scorpio-N", "Harrier"],
        "answer": "XUV700"
    },
    {
        "id": 4,
        "type": "mcq",
        "question": "What is the approximate range of the Tata Nexon EV Max?",
        "options": ["250 km", "312 km", "437 km", "465 km"],
        "answer": "465 km"
    },
    {
        "id": 5,
        "type": "shadow",
        "image_url": "https://images.unsplash.com/photo-1618231548130-91124e4d642a?auto=format&fit=crop&q=80&w=1000",
        "question": "This off-road icon is identified by which shadow?",
        "options": ["Gurkha", "Thar", "Jimny", "Wrangler"],
        "answer": "Thar"
    },
    {
        "id": 6,
        "type": "shadow",
        "image_url": "https://images.unsplash.com/photo-1616422285623-13ff0167c95c?auto=format&fit=crop&q=80&w=1000",
        "question": "Which SUV shadow is this?",
        "options": ["Safari", "Harrier", "Hector", "Alcazar"],
        "answer": "Safari"
    }
]

@app.get("/quiz/questions", response_model=List[schemas.QuizQuestion])
def get_quiz_questions():
    return QUIZ_QUESTIONS

@app.post("/quiz/submit")
def submit_quiz(submission: schemas.QuizSubmission, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    question = next((q for q in QUIZ_QUESTIONS if q["id"] == submission.question_id), None)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    if submission.answer == question["answer"]:
        current_user.points += 5
        db.commit()
        return {"correct": True, "points": current_user.points}
    return {"correct": False, "points": current_user.points}

# Initial Seeding
def seed_data():
    db = SessionLocal()
    try:
        if db.query(models.Car).count() == 0:
            cars = [
                {
                    "name": "Swift",
                    "brand": "Maruti Suzuki",
                    "year": 2024,
                    "engine_hp": 89,
                    "torque": "113 Nm",
                    "mileage": 22.5,
                    "price": 850000,
                    "image_url": "https://images.unsplash.com/photo-1590362891991-f776e747a588?auto=format&fit=crop&q=80&w=1000",
                    "description": "The sporty hatchback loved by millions in India, now with more tech.",
                    "specs": {"Engine": "K-Series", "Safety": "HEARTECT"}
                },
                {
                    "name": "Dzire",
                    "brand": "Maruti Suzuki",
                    "year": 2024,
                    "engine_hp": 89,
                    "torque": "113 Nm",
                    "mileage": 23.2,
                    "price": 950000,
                    "image_url": "https://images.unsplash.com/photo-1549317661-bd32c8ce0db2?auto=format&fit=crop&q=80&w=1000",
                    "description": "The premium sedan version of India's favorite hatchback.",
                    "specs": {"Boot Space": "378L", "Fuel": "CNG/Petrol"}
                },
                {
                    "name": "XUV700",
                    "brand": "Mahindra",
                    "year": 2024,
                    "engine_hp": 200,
                    "torque": "380 Nm",
                    "mileage": 14.5,
                    "price": 2450000,
                    "image_url": "https://images.unsplash.com/photo-1619682817481-e994891cd1f5?auto=format&fit=crop&q=80&w=1000",
                    "description": "Premium SUV with ADAS and panoramic sunroof, redefining luxury.",
                    "specs": {"Drive": "AWD", "Tech": "Adrenox"}
                },
                {
                    "name": "Safari",
                    "brand": "Tata Motors",
                    "year": 2024,
                    "engine_hp": 170,
                    "torque": "350 Nm",
                    "mileage": 16.1,
                    "price": 2600000,
                    "image_url": "https://images.unsplash.com/photo-1616422285623-13ff0167c95c?auto=format&fit=crop&q=80&w=1000",
                    "description": "Luxury 7-seater SUV with a powerful Kryotec engine.",
                    "specs": {"Platform": "OmegaArc", "Airbags": "7"}
                },
                {
                    "name": "Nexon EV",
                    "brand": "Tata Motors",
                    "year": 2024,
                    "engine_hp": 143,
                    "torque": "250 Nm",
                    "mileage": 465.0,
                    "price": 1850000,
                    "image_url": "https://images.unsplash.com/photo-1629891228203-6170669527e0?auto=format&fit=crop&q=80&w=1000",
                    "description": "India's best-selling electric SUV with long range and fast charging.",
                    "specs": {"Battery": "40.5kWh", "Charger": "7.2kW AC"}
                },
                {
                    "name": "Thar",
                    "brand": "Mahindra",
                    "year": 2024,
                    "engine_hp": 150,
                    "torque": "320 Nm",
                    "mileage": 15.2,
                    "price": 1650000,
                    "image_url": "https://images.unsplash.com/photo-1618231548130-91124e4d642a?auto=format&fit=crop&q=80&w=1000",
                    "description": "The ultimate off-road icon for rugged adventures, now with refined interiors.",
                    "specs": {"Drive": "4x4", "Wading Depth": "650mm"}
                },
                {
                    "name": "Verna",
                    "brand": "Hyundai",
                    "year": 2024,
                    "engine_hp": 158,
                    "torque": "253 Nm",
                    "mileage": 18.6,
                    "price": 1750000,
                    "image_url": "https://images.unsplash.com/photo-1618843479313-40f8afb4b4d8?auto=format&fit=crop&q=80&w=1000",
                    "description": "Futuristic sedan with turbo-charged performance and tech-first cabin.",
                    "specs": {"Engine": "1.5L Turbo", "ADAS": "Level 2"}
                },
                {
                    "name": "Seltos",
                    "brand": "Kia",
                    "year": 2024,
                    "engine_hp": 158,
                    "torque": "253 Nm",
                    "mileage": 17.0,
                    "price": 1950000,
                    "image_url": "https://images.unsplash.com/photo-1627914856427-02058e1c6673?auto=format&fit=crop&q=80&w=1000",
                    "description": "Tech-loaded compact SUV with a dominant road presence.",
                    "specs": {"Display": "Dual 10.25\"", "Seats": "Ventilated"}
                },
                {
                    "name": "Fortuner",
                    "brand": "Toyota",
                    "year": 2024,
                    "engine_hp": 201,
                    "torque": "500 Nm",
                    "mileage": 10.0,
                    "price": 5200000,
                    "image_url": "https://images.unsplash.com/photo-1606148481844-d3bc58a0d2ba?auto=format&fit=crop&q=80&w=1000",
                    "description": "The undisputed king of premium SUVs in India, known for reliability and presence.",
                    "specs": {"Drive": "4WD", "Transmission": "6-Speed AT"}
                },
                {
                    "name": "Creta",
                    "brand": "Hyundai",
                    "year": 2024,
                    "engine_hp": 115,
                    "torque": "144 Nm",
                    "mileage": 18.0,
                    "price": 1850000,
                    "image_url": "https://images.unsplash.com/photo-1583121274602-3e2820c69888?auto=format&fit=crop&q=80&w=1000",
                    "description": "The ultimate SUV that has dominated the Indian roads with its premium features.",
                    "specs": {"Sunroof": "Panoramic", "Safety": "6 Airbags"}
                }
            ]
            for car_data in cars:
                db.add(models.Car(**car_data))
            db.commit()
    finally:
        db.close()

seed_data()
