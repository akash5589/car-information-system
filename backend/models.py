from sqlalchemy import Column, Integer, String, Float, JSON, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    points = Column(Integer, default=0)
    is_member = Column(Boolean, default=False)
    membership_expires_at = Column(String, nullable=True) # ISO format string for simplicity in SQLite
    avatar_url = Column(String, default="https://api.dicebear.com/7.x/avataaars/svg?seed=Felix")
    favorites = relationship("Favorite", back_populates="user")

class Car(Base):
    __tablename__ = "cars"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    brand = Column(String, index=True)
    year = Column(Integer)
    engine_hp = Column(Integer)
    torque = Column(String)
    mileage = Column(Float)
    price = Column(Float)
    image_url = Column(String)
    description = Column(String)
    specs = Column(JSON)

class Favorite(Base):
    __tablename__ = "favorites"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    car_id = Column(Integer, ForeignKey("cars.id"))
    user = relationship("User", back_populates="favorites")
    car = relationship("Car")
