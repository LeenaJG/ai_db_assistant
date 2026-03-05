from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from app.models.tenant import Tenant
import time
from app.models.database_connection import DatabaseConnection
from fastapi.middleware.cors import CORSMiddleware
from app.schemas.user import RegisterRequest

from app.core.database import engine, SessionLocal
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    SECRET_KEY,
    ALGORITHM
)
from app.models.base import Base
from app.models import user  # IMPORTANT: ensures models are registered
from app.models.user import User

# -----------------------------
# App Initialization
# -----------------------------

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# -----------------------------
# Database Startup Handling
# -----------------------------

def wait_for_db():
    while True:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            break
        except OperationalError:
            print("Database not ready... waiting 2 seconds")
            time.sleep(2)


@app.on_event("startup")
def startup():
    wait_for_db()
    print("Database connected!")
    Base.metadata.create_all(bind=engine)
    print("Tables created!")


# -----------------------------
# Database Dependency
# -----------------------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -----------------------------
# Root Endpoint
# -----------------------------

@app.get("/")
def home():
    return {"message": "Backend Running"}


# -----------------------------
# Authentication Endpoints
# -----------------------------


@app.post("/register")
def register(user: RegisterRequest, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(User.email == user.email).first()

    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    tenant = db.query(Tenant).filter(Tenant.name == user.company_name).first()

    if not tenant:
        tenant = Tenant(name=user.company_name)
        db.add(tenant)
        db.commit()
        db.refresh(tenant)

    new_user = User(
        email=user.email,
        name=user.name,
        hashed_password=hash_password(user.password),
        tenant_id=tenant.id
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully",
        "tenant_id": tenant.id
    }

# 🔥 FIXED LOGIN USING OAuth2 FORM
@app.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == form_data.username).first()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token({"sub": user.email})

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# -----------------------------
# JWT Protected Routes
# -----------------------------

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Invalid authentication credentials"
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")

        if email is None:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()

    if user is None:
        raise credentials_exception

    return user


@app.get("/me")
def read_current_user(current_user: User = Depends(get_current_user)):
    return {
        "email": current_user.email,
        "name": current_user.name
    }