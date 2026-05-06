from pydantic import BaseModel
from typing import Optional, List, Dict

class UserBase(BaseModel):
    name: str
    email: str
    avatar_url: Optional[str] = "https://api.dicebear.com/7.x/avataaars/svg?seed=Felix"

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    points: int
    is_member: bool
    membership_expires_at: Optional[str] = None

    class Config:
        from_attributes = True

class QuizQuestion(BaseModel):
    id: int
    type: str # 'shadow' or 'mcq'
    image_url: Optional[str] = None
    question: str
    options: List[str]
    answer: str

class QuizSubmission(BaseModel):
    question_id: int
    answer: str

class CarBase(BaseModel):
    name: str
    brand: str
    year: int
    engine_hp: int
    torque: str
    mileage: float
    price: float
    image_url: str
    description: str
    specs: Optional[Dict] = None

class CarCreate(CarBase):
    pass

class Car(CarBase):
    id: int

    class Config:
        from_attributes = True
