from fastapi import APIRouter, Depends, HTTPException, status
from app.core.database import get_database
from app.schemas import schemas
from app.core import security
from app.core.config import settings
from datetime import datetime, timedelta
from fastapi.security import OAuth2PasswordRequestForm
from app.utils.helpers import serialize_mongo_doc

router = APIRouter()

@router.post("/register", response_model=schemas.UserResponse)
async def register(user: schemas.UserCreate, db = Depends(get_database)):
    # Check if user already exists
    db_user = await db.users.find_one({"email": user.email})
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = security.get_password_hash(user.password)
    new_user = {
        "name": user.name,
        "email": user.email,
        "hashed_password": hashed_password,
        "role": user.role,
        "created_at": datetime.utcnow()
    }
    
    result = await db.users.insert_one(new_user)
    # Fetch inserted document
    created_user = await db.users.find_one({"_id": result.inserted_id})
    return serialize_mongo_doc(created_user)

@router.post("/login", response_model=schemas.Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db = Depends(get_database)):
    user = await db.users.find_one({"email": form_data.username})
    if not user or not security.verify_password(form_data.password, user.get("hashed_password")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user["email"], "role": user.get("role", "student")}, 
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=schemas.UserResponse)
async def read_users_me(current_user: dict = Depends(security.get_current_user)):
    return serialize_mongo_doc(current_user)
