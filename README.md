# CarInfo Hub - Setup & Run Guide

This project is a premium full-stack web application for car enthusiasts.

## Prerequisites
- **Python 3.9+** (Already detected on your system)

## How to Run

### 1. Start the Backend (API)
The easiest way is to use the `start.ps1` script. 
If running manually, open a terminal in the `backend` directory and run:
```powershell
# Create venv if it doesn't exist
python -m venv venv
.\venv\Scripts\activate
python -m pip install fastapi uvicorn sqlalchemy pydantic python-multipart
# Run the app
python -m uvicorn main:app --reload
```

### 2. Start the Frontend
Open the `frontend/index.html` file directly in your browser. 
*Note: For the best experience (and to allow the frontend to talk to the API), you should serve the frontend.*
In a new terminal, in the `frontend` directory, run:
```powershell
python -m http.server 3000
```
Then visit `http://127.0.0.1:3000`.

## Features
- **Immersive Search**: Fast, real-time car searching.
- **Glassmorphic UI**: Premium design with dark mode and smooth animations.
- **Car Upload**: Functional form to list new vehicles in the database.
- **Detailed Specs**: Engine, HP, Torque, and Price comparisons.

## Tech Stack
- **Backend**: FastAPI, SQLAlchemy, SQLite.
- **Frontend**: React 18, Tailwind CSS, Lucide Icons.
