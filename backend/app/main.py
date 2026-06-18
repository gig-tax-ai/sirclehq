from pydantic import BaseModel
from typing import Optional
from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.database import engine
from sqlalchemy import text
from app.security.auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_refresh_token,
    hash_token,
    REFRESH_TOKEN_DAYS,
    get_current_user
)
import pandas as pd
from io import StringIO
import os
import shutil
from uuid import uuid4
import pytesseract
from PIL import Image, ImageOps, ImageFilter
import re
import time
import secrets
import json
from collections import defaultdict, deque
from datetime import datetime, timedelta

TESSERACT_PATH = os.getenv(
    "TESSERACT_PATH",
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

app = FastAPI(title="AI Tax Strategy Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8100",
        "http://127.0.0.1:8100"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# Launch Hardening
# =========================

RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "120"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
RATE_LIMIT_EXCLUDED_PATHS = {"/", "/db-test"}

_rate_limit_store = defaultdict(deque)


def audit_event(
    event_type: str,
    user_id: Optional[str] = None,
    email: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    metadata: Optional[str] = None
):
    try:
        with engine.connect() as connection:
            connection.execute(
                text("""
                    INSERT INTO audit_logs
                    (
                        user_id,
                        email,
                        event_type,
                        ip_address,
                        user_agent,
                        metadata
                    )
                    VALUES
                    (
                        :user_id,
                        :email,
                        :event_type,
                        :ip_address,
                        :user_agent,
                        :metadata
                    )
                """),
                {
                    "user_id": user_id,
                    "email": email,
                    "event_type": event_type,
                    "ip_address": ip_address,
                    "user_agent": user_agent,
                    "metadata": metadata
                }
            )

            connection.commit()
    except Exception as error:
        print(f"Audit log failed: {error}")


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    path = request.url.path

    if path in RATE_LIMIT_EXCLUDED_PATHS:
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{path}"
    now = time.time()

    request_times = _rate_limit_store[key]

    while request_times and request_times[0] < now - RATE_LIMIT_WINDOW_SECONDS:
        request_times.popleft()

    if len(request_times) >= RATE_LIMIT_REQUESTS:
        return JSONResponse(
            status_code=429,
            content={
                "error": "Too many requests. Please try again shortly."
            }
        )

    request_times.append(now)

    return await call_next(request)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "path": request.url.path
        }
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    audit_event(
        event_type="unhandled_exception",
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        metadata=str(exc)
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "status_code": 500,
            "path": request.url.path
        }
    )


# =========================
# Request Models
# =========================

class CategorizeTransactionRequest(BaseModel):
    transaction_id: str


class TransactionCreate(BaseModel):
    # Kept optional for frontend compatibility, but backend uses JWT current_user.
    user_email: Optional[str] = None
    transaction_date: str
    merchant_name: str
    description: Optional[str] = None
    amount: float
    transaction_type: str
    category_id: Optional[int] = None
    is_business: bool = True


class MileageCreate(BaseModel):
    # Kept optional for frontend compatibility, but backend uses JWT current_user.
    user_email: Optional[str] = None
    vehicle_id: Optional[str] = None
    trip_date: str
    start_location: str
    end_location: str
    miles_driven: float
    purpose: Optional[str] = None
    business_purpose: Optional[str] = None


class RegisterRequest(BaseModel):
    first_name: str
    last_name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class ReceiptReviewUpdate(BaseModel):
    reviewed_merchant_name: str
    reviewed_amount: float
    reviewed_date: str


class PasswordResetRequest(BaseModel):
    email: str


class PasswordResetConfirmRequest(BaseModel):
    reset_token: str
    new_password: str


class EmailVerificationRequest(BaseModel):
    verification_token: str


# =========================
# Categorization Rules
# =========================

FUEL_KEYWORDS = [
    "shell", "wawa", "exxon", "sunoco", "bp", "chevron", "mobil",
    "speedway", "citgo", "raceway", "pilot", "loves", "love's",
    "sheetz", "royal farms", "rofo", "marathon", "76", "gas", "fuel"
]

PHONE_KEYWORDS = [
    "verizon", "att", "at&t", "tmobile", "t-mobile", "sprint",
    "xfinity", "comcast", "cox", "spectrum", "frontier", "optimum",
    "internet", "wireless", "boost-mobile", "cricket", "metro by t-mobile",
    "visible", "cellular"
]

SOFTWARE_KEYWORDS = [
    "microsoft", "office365", "office 365", "azure", "adobe", "github",
    "openai", "chatgpt", "google", "google workspace", "icloud", "dropbox",
    "notion", "canva", "quickbooks", "xero", "slack", "zoom", "aws",
    "amazon web services", "digitalocean", "linode", "namecheap", "godaddy"
]

MEAL_KEYWORDS = [
    "mcdonald", "burger king", "wendys", "chick-fil-a", "chipotle",
    "starbucks", "dunkin", "panera", "subway", "dominos", "pizza hut",
    "papa john", "five guys", "arbys", "taco bell", "kfc", "restaurant",
    "cafe", "coffee", "food court", "foot court", "mall food", "dining",
    "eatery", "grill", "deli", "kitchen", "bistro"
]

SUPPLIES_KEYWORDS = [
    "staples", "office depot", "office max", "officemax", "amazon",
    "walmart", "target", "best buy", "micro center", "microcenter"
]

PARKING_KEYWORDS = [
    "ezpass", "e-zpass", "parking", "parkmobile", "meter", "toll", "turnpike"
]

ADVERTISING_KEYWORDS = [
    "facebook", "meta", "google ads", "linkedin", "bing ads", "mailchimp",
    "constant contact", "hubspot"
]


def determine_category(merchant_name: str):
    merchant = (merchant_name or "").lower()

    if any(keyword in merchant for keyword in FUEL_KEYWORDS):
        return 3, 95
    if any(keyword in merchant for keyword in PHONE_KEYWORDS):
        return 5, 90
    if any(keyword in merchant for keyword in SOFTWARE_KEYWORDS):
        return 9, 95
    if any(keyword in merchant for keyword in MEAL_KEYWORDS):
        return 7, 85
    if any(keyword in merchant for keyword in SUPPLIES_KEYWORDS):
        return 6, 90
    if any(keyword in merchant for keyword in PARKING_KEYWORDS):
        return 11, 95
    if any(keyword in merchant for keyword in ADVERTISING_KEYWORDS):
        return 8, 90

    return None, 0


def log_ai_categorization(connection, transaction_id, merchant_name, original_category_id, ai_category_id, confidence_score):
    connection.execute(
        text("""
            INSERT INTO ai_categorization_log
            (
                transaction_id,
                merchant_name,
                original_category_id,
                ai_category_id,
                confidence_score
            )
            VALUES
            (
                :transaction_id,
                :merchant_name,
                :original_category_id,
                :ai_category_id,
                :confidence_score
            )
        """),
        {
            "transaction_id": transaction_id,
            "merchant_name": merchant_name,
            "original_category_id": original_category_id,
            "ai_category_id": ai_category_id,
            "confidence_score": confidence_score
        }
    )


# =========================
# Health / Public Routes
# =========================

@app.get("/")
def home():
    return {"message": "AI Tax Strategy API is running"}


@app.get("/db-test")
def db_test():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT version();"))
        return {"postgres_version": result.fetchone()[0]}


@app.get("/expense-categories")
def get_expense_categories():
    with engine.connect() as connection:
        result = connection.execute(text("""
            SELECT category_id, category_name, irs_code, is_tax_deductible
            FROM expense_categories
            ORDER BY category_id;
        """))

        categories = [
            {
                "category_id": row[0],
                "category_name": row[1],
                "irs_code": row[2],
                "is_tax_deductible": row[3]
            }
            for row in result
        ]

        return {"expense_categories": categories}


# =========================
# Auth
# =========================

@app.post("/register")
def register(request: RegisterRequest):
    hashed_password = hash_password(request.password)

    with engine.connect() as connection:
        existing_user = connection.execute(
            text("""
                SELECT user_id
                FROM users
                WHERE email = :email
            """),
            {"email": request.email}
        ).fetchone()

        if existing_user:
            return {"error": "Email already registered"}

        connection.execute(
            text("""
                INSERT INTO users
                (
                    first_name,
                    last_name,
                    email,
                    password_hash
                )
                VALUES
                (
                    :first_name,
                    :last_name,
                    :email,
                    :password_hash
                )
            """),
            {
                "first_name": request.first_name,
                "last_name": request.last_name,
                "email": request.email,
                "password_hash": hashed_password
            }
        )

        connection.commit()

        return {"message": "User registered"}


@app.post("/login")
def login(request: LoginRequest):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    user_id,
                    password_hash
                FROM users
                WHERE email = :email
            """),
            {"email": request.email}
        )

        user = result.fetchone()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials"
            )

        if not verify_password(request.password, user[1]):
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials"
            )

        user_id = str(user[0])

        access_token = create_access_token(
            {"sub": user_id}
        )

        refresh_token = create_refresh_token(
            {"sub": user_id}
        )

        refresh_token_hash = hash_token(refresh_token)

        connection.execute(
            text("""
                INSERT INTO refresh_tokens
                (
                    user_id,
                    token_hash,
                    expires_at,
                    revoked
                )
                VALUES
                (
                    :user_id,
                    :token_hash,
                    :expires_at,
                    FALSE
                )
            """),
            {
                "user_id": user_id,
                "token_hash": refresh_token_hash,
                "expires_at": datetime.utcnow() + timedelta(days=REFRESH_TOKEN_DAYS)
            }
        )

        connection.commit()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }


@app.post("/refresh-token")
def refresh_token(request: RefreshTokenRequest):
    payload = verify_refresh_token(
        request.refresh_token
    )

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token"
        )

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token"
        )

    incoming_token_hash = hash_token(
        request.refresh_token
    )

    with engine.connect() as connection:
        stored_token = connection.execute(
            text("""
                SELECT
                    refresh_token_id,
                    revoked,
                    expires_at
                FROM refresh_tokens
                WHERE
                    user_id = :user_id
                    AND token_hash = :token_hash
                LIMIT 1
            """),
            {
                "user_id": user_id,
                "token_hash": incoming_token_hash
            }
        ).fetchone()

        if not stored_token:
            raise HTTPException(
                status_code=401,
                detail="Refresh token not recognized"
            )

        if stored_token[1]:
            raise HTTPException(
                status_code=401,
                detail="Refresh token has been revoked"
            )

        if stored_token[2] < datetime.utcnow():
            raise HTTPException(
                status_code=401,
                detail="Refresh token has expired"
            )

        connection.execute(
            text("""
                UPDATE refresh_tokens
                SET revoked = TRUE
                WHERE refresh_token_id = :refresh_token_id
            """),
            {
                "refresh_token_id": stored_token[0]
            }
        )

        new_access_token = create_access_token(
            {"sub": user_id}
        )

        new_refresh_token = create_refresh_token(
            {"sub": user_id}
        )

        connection.execute(
            text("""
                INSERT INTO refresh_tokens
                (
                    user_id,
                    token_hash,
                    expires_at,
                    revoked
                )
                VALUES
                (
                    :user_id,
                    :token_hash,
                    :expires_at,
                    FALSE
                )
            """),
            {
                "user_id": user_id,
                "token_hash": hash_token(new_refresh_token),
                "expires_at": datetime.utcnow() + timedelta(days=REFRESH_TOKEN_DAYS)
            }
        )

        connection.commit()

        return {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer"
        }


@app.post("/logout")
def logout(request: LogoutRequest):
    if not request.refresh_token:
        return {
            "message": "Logged out"
        }

    token_hash = hash_token(
        request.refresh_token
    )

    with engine.connect() as connection:
        connection.execute(
            text("""
                UPDATE refresh_tokens
                SET revoked = TRUE
                WHERE token_hash = :token_hash
            """),
            {
                "token_hash": token_hash
            }
        )

        connection.commit()

    return {
        "message": "Logged out"
    }


@app.post("/request-password-reset")
def request_password_reset(request: PasswordResetRequest, http_request: Request):
    raw_token = secrets.token_urlsafe(48)
    token_hash = hash_token(raw_token)
    expires_at = datetime.utcnow() + timedelta(minutes=30)

    with engine.connect() as connection:
        user = connection.execute(
            text("""
                SELECT user_id
                FROM users
                WHERE email = :email
            """),
            {"email": request.email}
        ).fetchone()

        # Do not reveal whether the email exists.
        if user:
            connection.execute(
                text("""
                    INSERT INTO password_reset_tokens
                    (
                        user_id,
                        token_hash,
                        expires_at,
                        used
                    )
                    VALUES
                    (
                        :user_id,
                        :token_hash,
                        :expires_at,
                        FALSE
                    )
                """),
                {
                    "user_id": user[0],
                    "token_hash": token_hash,
                    "expires_at": expires_at
                }
            )

            connection.commit()

            audit_event(
                event_type="password_reset_requested",
                user_id=str(user[0]),
                email=request.email,
                ip_address=http_request.client.host if http_request.client else None,
                user_agent=http_request.headers.get("user-agent")
            )

    return {
        "message": "If the email exists, a password reset link has been generated.",
        "dev_reset_token": raw_token
    }


@app.post("/reset-password")
def reset_password(request: PasswordResetConfirmRequest, http_request: Request):
    if len(request.new_password) < 8:
        return {"error": "Password must be at least 8 characters."}

    token_hash = hash_token(request.reset_token)

    with engine.connect() as connection:
        token_record = connection.execute(
            text("""
                SELECT
                    password_reset_token_id,
                    user_id,
                    expires_at,
                    used
                FROM password_reset_tokens
                WHERE token_hash = :token_hash
                LIMIT 1
            """),
            {"token_hash": token_hash}
        ).fetchone()

        if not token_record:
            raise HTTPException(
                status_code=400,
                detail="Invalid password reset token"
            )

        if token_record[3]:
            raise HTTPException(
                status_code=400,
                detail="Password reset token already used"
            )

        if token_record[2] < datetime.utcnow():
            raise HTTPException(
                status_code=400,
                detail="Password reset token expired"
            )

        connection.execute(
            text("""
                UPDATE users
                SET password_hash = :password_hash
                WHERE user_id = :user_id
            """),
            {
                "password_hash": hash_password(request.new_password),
                "user_id": token_record[1]
            }
        )

        connection.execute(
            text("""
                UPDATE password_reset_tokens
                SET used = TRUE
                WHERE password_reset_token_id = :password_reset_token_id
            """),
            {
                "password_reset_token_id": token_record[0]
            }
        )

        connection.execute(
            text("""
                UPDATE refresh_tokens
                SET revoked = TRUE
                WHERE user_id = :user_id
            """),
            {
                "user_id": token_record[1]
            }
        )

        connection.commit()

        audit_event(
            event_type="password_reset_completed",
            user_id=str(token_record[1]),
            ip_address=http_request.client.host if http_request.client else None,
            user_agent=http_request.headers.get("user-agent")
        )

    return {
        "message": "Password reset successfully. Please log in again."
    }


@app.post("/request-email-verification")
def request_email_verification(
    http_request: Request,
    current_user: str = Depends(get_current_user)
):
    raw_token = secrets.token_urlsafe(48)
    token_hash = hash_token(raw_token)
    expires_at = datetime.utcnow() + timedelta(hours=24)

    with engine.connect() as connection:
        user = connection.execute(
            text("""
                SELECT email
                FROM users
                WHERE user_id = :user_id
            """),
            {"user_id": current_user}
        ).fetchone()

        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        connection.execute(
            text("""
                INSERT INTO email_verification_tokens
                (
                    user_id,
                    token_hash,
                    expires_at,
                    used
                )
                VALUES
                (
                    :user_id,
                    :token_hash,
                    :expires_at,
                    FALSE
                )
            """),
            {
                "user_id": current_user,
                "token_hash": token_hash,
                "expires_at": expires_at
            }
        )

        connection.commit()

        audit_event(
            event_type="email_verification_requested",
            user_id=current_user,
            email=user[0],
            ip_address=http_request.client.host if http_request.client else None,
            user_agent=http_request.headers.get("user-agent")
        )

    return {
        "message": "Email verification link generated.",
        "dev_verification_token": raw_token
    }


@app.post("/verify-email")
def verify_email(request: EmailVerificationRequest, http_request: Request):
    token_hash = hash_token(request.verification_token)

    with engine.connect() as connection:
        token_record = connection.execute(
            text("""
                SELECT
                    email_verification_token_id,
                    user_id,
                    expires_at,
                    used
                FROM email_verification_tokens
                WHERE token_hash = :token_hash
                LIMIT 1
            """),
            {"token_hash": token_hash}
        ).fetchone()

        if not token_record:
            raise HTTPException(
                status_code=400,
                detail="Invalid verification token"
            )

        if token_record[3]:
            raise HTTPException(
                status_code=400,
                detail="Verification token already used"
            )

        if token_record[2] < datetime.utcnow():
            raise HTTPException(
                status_code=400,
                detail="Verification token expired"
            )

        connection.execute(
            text("""
                UPDATE users
                SET email_verified = TRUE
                WHERE user_id = :user_id
            """),
            {"user_id": token_record[1]}
        )

        connection.execute(
            text("""
                UPDATE email_verification_tokens
                SET used = TRUE
                WHERE email_verification_token_id = :token_id
            """),
            {"token_id": token_record[0]}
        )

        connection.commit()

        audit_event(
            event_type="email_verified",
            user_id=str(token_record[1]),
            ip_address=http_request.client.host if http_request.client else None,
            user_agent=http_request.headers.get("user-agent")
        )

    return {
        "message": "Email verified successfully."
    }


@app.get("/me")
def get_me(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        user = connection.execute(
            text("""
                SELECT
                    user_id,
                    first_name,
                    last_name,
                    email,
                    COALESCE(email_verified, FALSE)
                FROM users
                WHERE user_id = :user_id
            """),
            {"user_id": current_user}
        ).fetchone()

        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        return {
            "user_id": str(user[0]),
            "first_name": user[1],
            "last_name": user[2],
            "email": user[3],
            "email_verified": bool(user[4])
        }


@app.get("/audit-logs")
def get_audit_logs(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    audit_log_id,
                    event_type,
                    ip_address,
                    user_agent,
                    metadata,
                    created_at
                FROM audit_logs
                WHERE user_id = :user_id
                ORDER BY created_at DESC
                LIMIT 100
            """),
            {"user_id": current_user}
        )

        return {
            "audit_logs": [
                {
                    "audit_log_id": str(row[0]),
                    "event_type": row[1],
                    "ip_address": row[2],
                    "user_agent": row[3],
                    "metadata": row[4],
                    "created_at": str(row[5])
                }
                for row in result
            ]
        }

# =========================
# Transactions
# =========================

@app.get("/transactions")
def get_transactions(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    transaction_id,
                    transaction_date,
                    merchant_name,
                    description,
                    amount,
                    transaction_type,
                    ai_categorized
                FROM transactions
                WHERE user_id = :user_id
                ORDER BY transaction_date DESC;
            """),
            {"user_id": current_user}
        )

        transactions = [
            {
                "transaction_id": str(row[0]),
                "transaction_date": str(row[1]),
                "merchant_name": row[2],
                "description": row[3],
                "amount": float(row[4]),
                "transaction_type": row[5],
                "ai_categorized": row[6]
            }
            for row in result
        ]

        return {"transactions": transactions}


@app.post("/transactions")
def create_transaction(
    transaction: TransactionCreate,
    current_user: str = Depends(get_current_user)
):
    category_id = transaction.category_id
    ai_categorized = False

    with engine.connect() as connection:
        duplicate_transaction = connection.execute(
            text("""
                SELECT transaction_id
                FROM transactions
                WHERE
                    user_id = :user_id
                    AND transaction_date = :transaction_date
                    AND ABS(amount - :amount) < 0.01
                    AND LOWER(merchant_name) = LOWER(:merchant_name)
                LIMIT 1
            """),
            {
                "user_id": current_user,
                "transaction_date": transaction.transaction_date,
                "amount": transaction.amount,
                "merchant_name": transaction.merchant_name
            }
        ).fetchone()

        if duplicate_transaction:
            return {
                "error": "Matching transaction already exists.",
                "transaction_id": str(duplicate_transaction[0])
            }

        connection.execute(
            text("""
                INSERT INTO transactions
                (
                    user_id,
                    transaction_date,
                    merchant_name,
                    description,
                    amount,
                    transaction_type,
                    category_id,
                    is_business,
                    ai_categorized
                )
                VALUES
                (
                    :user_id,
                    :transaction_date,
                    :merchant_name,
                    :description,
                    :amount,
                    :transaction_type,
                    :category_id,
                    :is_business,
                    :ai_categorized
                )
            """),
            {
                "user_id": current_user,
                "transaction_date": transaction.transaction_date,
                "merchant_name": transaction.merchant_name,
                "description": transaction.description,
                "amount": transaction.amount,
                "transaction_type": transaction.transaction_type,
                "category_id": category_id,
                "is_business": transaction.is_business,
                "ai_categorized": ai_categorized
            }
        )

        connection.commit()

        return {"message": "Transaction created successfully"}


@app.post("/categorize-transaction")
def categorize_single_transaction(
    request: CategorizeTransactionRequest,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        transaction = connection.execute(
            text("""
                SELECT
                    transaction_id,
                    merchant_name,
                    category_id
                FROM transactions
                WHERE
                    transaction_id = :transaction_id
                    AND user_id = :user_id
            """),
            {
                "transaction_id": request.transaction_id,
                "user_id": current_user
            }
        ).fetchone()

        if not transaction:
            return {"error": "Transaction not found"}

        new_category_id, confidence = determine_category(transaction[1])

        if not new_category_id:
            return {"message": "No category match found"}

        connection.execute(
            text("""
                UPDATE transactions
                SET
                    category_id = :category_id,
                    ai_categorized = TRUE
                WHERE
                    transaction_id = :transaction_id
                    AND user_id = :user_id
            """),
            {
                "category_id": new_category_id,
                "transaction_id": request.transaction_id,
                "user_id": current_user
            }
        )

        log_ai_categorization(
            connection,
            transaction[0],
            transaction[1],
            transaction[2],
            new_category_id,
            confidence
        )

        connection.commit()

        return {
            "message": "Transaction categorized",
            "confidence": confidence
        }


@app.post("/categorize-all-transactions")
def categorize_all_transactions(current_user: str = Depends(get_current_user)):
    processed = 0
    categorized = 0
    unmatched = 0
    unmatched_merchants = []

    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    transaction_id,
                    merchant_name,
                    category_id
                FROM transactions
                WHERE
                    user_id = :user_id
                    AND ai_categorized = FALSE
            """),
            {"user_id": current_user}
        )

        transactions = result.fetchall()

        for transaction in transactions:
            processed += 1

            transaction_id = transaction[0]
            merchant_name = transaction[1]
            original_category_id = transaction[2]

            new_category_id, confidence = determine_category(merchant_name)

            if new_category_id:
                connection.execute(
                    text("""
                        UPDATE transactions
                        SET
                            category_id = :category_id,
                            ai_categorized = TRUE
                        WHERE
                            transaction_id = :transaction_id
                            AND user_id = :user_id
                    """),
                    {
                        "category_id": new_category_id,
                        "transaction_id": transaction_id,
                        "user_id": current_user
                    }
                )

                log_ai_categorization(
                    connection,
                    transaction_id,
                    merchant_name,
                    original_category_id,
                    new_category_id,
                    confidence
                )

                categorized += 1
            else:
                unmatched += 1
                unmatched_merchants.append(merchant_name)

        connection.commit()

    return {
        "processed": processed,
        "categorized": categorized,
        "unmatched": unmatched,
        "unmatched_merchants": unmatched_merchants
    }


# =========================
# Dashboard / Analytics
# =========================

@app.get("/dashboard")
def dashboard(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    COALESCE(SUM(
                        CASE
                            WHEN transaction_type = 'income'
                            THEN amount
                            ELSE 0
                        END
                    ),0) AS total_income,

                    COALESCE(SUM(
                        CASE
                            WHEN transaction_type = 'expense'
                            THEN amount
                            ELSE 0
                        END
                    ),0) AS total_expenses,

                    COUNT(*) AS transaction_count

                FROM transactions
                WHERE user_id = :user_id
            """),
            {"user_id": current_user}
        )

        row = result.fetchone()

        total_income = float(row[0])
        total_expenses = float(row[1])

        return {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net_income": total_income - total_expenses,
            "transaction_count": row[2]
        }


@app.get("/tax-estimate")
def tax_estimate(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    COALESCE(SUM(
                        CASE WHEN transaction_type = 'income'
                        THEN amount ELSE 0 END
                    ), 0) AS total_income,

                    COALESCE(SUM(
                        CASE WHEN transaction_type = 'expense'
                        THEN amount ELSE 0 END
                    ), 0) AS total_expenses
                FROM transactions
                WHERE user_id = :user_id
            """),
            {"user_id": current_user}
        )

        row = result.fetchone()

        total_income = float(row[0])
        total_expenses = float(row[1])
        net_income = total_income - total_expenses

        self_employment_tax = net_income * 0.153 if net_income > 0 else 0
        estimated_federal_tax = net_income * 0.12 if net_income > 0 else 0
        estimated_total_tax = self_employment_tax + estimated_federal_tax
        quarterly_payment = estimated_total_tax / 4

        return {
            "total_income": round(total_income, 2),
            "total_expenses": round(total_expenses, 2),
            "net_income": round(net_income, 2),
            "self_employment_tax": round(self_employment_tax, 2),
            "estimated_federal_tax": round(estimated_federal_tax, 2),
            "estimated_total_tax": round(estimated_total_tax, 2),
            "estimated_quarterly_payment": round(quarterly_payment, 2),
            "disclaimer": "This is an MVP estimate only and not official tax advice."
        }


@app.get("/expense-summary")
def expense_summary(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    ec.category_name,
                    COALESCE(SUM(t.amount), 0) AS total_amount
                FROM transactions t
                LEFT JOIN expense_categories ec
                    ON t.category_id = ec.category_id
                WHERE
                    t.user_id = :user_id
                    AND t.transaction_type = 'expense'
                GROUP BY ec.category_name
                ORDER BY total_amount DESC
            """),
            {"user_id": current_user}
        )

        summary = [
            {
                "category_name": row[0],
                "total_amount": float(row[1])
            }
            for row in result
        ]

        return {"expense_summary": summary}


@app.get("/deduction-opportunities")
def deduction_opportunities(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    ec.category_name,
                    SUM(t.amount) AS total_amount
                FROM transactions t
                JOIN expense_categories ec
                    ON t.category_id = ec.category_id
                WHERE
                    t.user_id = :user_id
                    AND t.transaction_type = 'expense'
                    AND ec.is_tax_deductible = TRUE
                GROUP BY ec.category_name
                ORDER BY total_amount DESC
            """),
            {"user_id": current_user}
        )

        opportunities = [
            {
                "category": row[0],
                "potential_deduction": float(row[1])
            }
            for row in result
        ]

        return {"deduction_opportunities": opportunities}


@app.get("/quarterly-payments")
def quarterly_payments(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    COALESCE(SUM(
                        CASE WHEN transaction_type='income'
                        THEN amount ELSE 0 END
                    ),0),

                    COALESCE(SUM(
                        CASE WHEN transaction_type='expense'
                        THEN amount ELSE 0 END
                    ),0)
                FROM transactions
                WHERE user_id = :user_id
            """),
            {"user_id": current_user}
        )

        row = result.fetchone()

        income = float(row[0])
        expenses = float(row[1])
        net_income = income - expenses
        estimated_tax = net_income * 0.273 if net_income > 0 else 0
        quarterly_payment = estimated_tax / 4

        return {
            "estimated_tax": round(estimated_tax, 2),
            "quarterly_payment": round(quarterly_payment, 2),
            "estimated_total_tax": round(estimated_tax, 2),
            "estimated_quarterly_payment": round(quarterly_payment, 2)
        }


@app.get("/income-trends")
def income_trends(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    DATE_TRUNC('month', transaction_date) AS month,
                    SUM(amount)
                FROM transactions
                WHERE
                    user_id = :user_id
                    AND transaction_type='income'
                GROUP BY month
                ORDER BY month
            """),
            {"user_id": current_user}
        )

        trends = [
            {
                "month": str(row[0]),
                "income": float(row[1])
            }
            for row in result
        ]

        return {"income_trends": trends}


@app.get("/monthly-summary")
def monthly_summary(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    DATE_TRUNC('month', transaction_date) AS month,

                    SUM(
                        CASE WHEN transaction_type='income'
                        THEN amount ELSE 0 END
                    ) AS income,

                    SUM(
                        CASE WHEN transaction_type='expense'
                        THEN amount ELSE 0 END
                    ) AS expenses

                FROM transactions
                WHERE user_id = :user_id
                GROUP BY month
                ORDER BY month DESC
            """),
            {"user_id": current_user}
        )

        summaries = []

        for row in result:
            income = float(row[1] or 0)
            expenses = float(row[2] or 0)

            summaries.append(
                {
                    "month": str(row[0]),
                    "income": income,
                    "expenses": expenses,
                    "net_income": income - expenses
                }
            )

        return {"monthly_summary": summaries}


@app.get("/tax-recommendations")
def tax_recommendations(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    ec.category_name,
                    COALESCE(SUM(t.amount), 0) AS total_amount
                FROM transactions t
                JOIN expense_categories ec
                    ON t.category_id = ec.category_id
                WHERE
                    t.user_id = :user_id
                    AND t.transaction_type = 'expense'
                    AND ec.is_tax_deductible = TRUE
                GROUP BY ec.category_name
                ORDER BY total_amount DESC
            """),
            {"user_id": current_user}
        )

        deductions = []
        total_deductions = 0

        for row in result:
            category = row[0]
            amount = float(row[1])
            total_deductions += amount

            deductions.append({
                "category": category,
                "amount": round(amount, 2),
                "recommendation": f"Track and preserve receipts for {category.lower()} expenses."
            })

        estimated_tax_savings = total_deductions * 0.24

        return {
            "deductions": deductions,
            "total_potential_deductions": round(total_deductions, 2),
            "estimated_tax_savings": round(estimated_tax_savings, 2),
            "message": "These are estimated deduction opportunities based on categorized expenses. This is not official tax advice."
        }


# =========================
# CSV Uploads
# =========================

@app.post("/upload-transactions")
async def upload_transactions(
    file: UploadFile = File(...),
    current_user: str = Depends(get_current_user)
):
    contents = await file.read()
    csv_text = contents.decode("utf-8")
    df = pd.read_csv(StringIO(csv_text))

    required_columns = [
        "transaction_date",
        "merchant_name",
        "description",
        "amount",
        "transaction_type",
        "category_id"
    ]

    for column in required_columns:
        if column not in df.columns:
            return {"error": f"Missing required column: {column}"}

    inserted_count = 0
    skipped_duplicates = 0

    with engine.connect() as connection:
        for _, row in df.iterrows():
            duplicate_transaction = connection.execute(
                text("""
                    SELECT transaction_id
                    FROM transactions
                    WHERE
                        user_id = :user_id
                        AND transaction_date = :transaction_date
                        AND ABS(amount - :amount) < 0.01
                        AND LOWER(merchant_name) = LOWER(:merchant_name)
                    LIMIT 1
                """),
                {
                    "user_id": current_user,
                    "transaction_date": row["transaction_date"],
                    "amount": float(row["amount"]),
                    "merchant_name": row["merchant_name"]
                }
            ).fetchone()

            if duplicate_transaction:
                skipped_duplicates += 1
                continue

            connection.execute(
                text("""
                    INSERT INTO transactions
                    (
                        user_id,
                        transaction_date,
                        merchant_name,
                        description,
                        amount,
                        transaction_type,
                        category_id,
                        is_business,
                        ai_categorized
                    )
                    VALUES
                    (
                        :user_id,
                        :transaction_date,
                        :merchant_name,
                        :description,
                        :amount,
                        :transaction_type,
                        :category_id,
                        TRUE,
                        FALSE
                    )
                """),
                {
                    "user_id": current_user,
                    "transaction_date": row["transaction_date"],
                    "merchant_name": row["merchant_name"],
                    "description": row["description"],
                    "amount": float(row["amount"]),
                    "transaction_type": row["transaction_type"],
                    "category_id": int(row["category_id"])
                }
            )

            inserted_count += 1

        connection.commit()

    return {
        "message": "CSV uploaded successfully",
        "inserted_count": inserted_count,
        "skipped_duplicates": skipped_duplicates
    }


# =========================
# Mileage
# =========================

@app.post("/mileage")
def create_mileage_log(
    mileage: MileageCreate,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        connection.execute(
            text("""
                INSERT INTO mileage_logs
                (
                    user_id,
                    vehicle_id,
                    trip_date,
                    start_location,
                    end_location,
                    miles_driven,
                    purpose
                )
                VALUES
                (
                    :user_id,
                    :vehicle_id,
                    :trip_date,
                    :start_location,
                    :end_location,
                    :miles_driven,
                    :purpose
                )
            """),
            {
                "user_id": current_user,
                "vehicle_id": mileage.vehicle_id,
                "trip_date": mileage.trip_date,
                "start_location": mileage.start_location,
                "end_location": mileage.end_location,
                "miles_driven": mileage.miles_driven,
                "purpose": mileage.purpose or mileage.business_purpose
            }
        )

        connection.commit()

        return {"message": "Mileage log created"}


@app.get("/mileage")
def get_mileage(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    mileage_log_id,
                    trip_date,
                    start_location,
                    end_location,
                    miles_driven,
                    purpose
                FROM mileage_logs
                WHERE user_id = :user_id
                ORDER BY trip_date DESC
            """),
            {"user_id": current_user}
        )

        mileage_logs = [
            {
                "mileage_log_id": str(row[0]),
                "trip_date": str(row[1]),
                "start_location": row[2],
                "end_location": row[3],
                "miles_driven": float(row[4]),
                "purpose": row[5]
            }
            for row in result
        ]

        return {"mileage_logs": mileage_logs}


# =========================
# Receipts / OCR v3 Approved Data Workflow
# =========================

OCR_NOISE_KEYWORDS = [
    "total", "subtotal", "tax", "visa", "mastercard", "amex", "cash",
    "change", "approved", "auth", "receipt", "invoice", "thank", "date",
    "time", "sale", "balance", "amount", "card", "debit", "credit",
    "merchant copy", "customer copy", "terminal", "transaction", "ref",
    "authorization"
]


def preprocess_receipt_image(image_path: str):
    image = Image.open(image_path)
    image = image.convert("L")
    image = ImageOps.autocontrast(image)

    width, height = image.size

    if max(width, height) < 2400:
        image = image.resize((width * 2, height * 2))

    image = image.filter(ImageFilter.SHARPEN)
    image = image.point(lambda pixel: 255 if pixel > 175 else 0)

    return image


def run_multipass_ocr(image):
    configs = {
        "general": "--oem 3 --psm 6",
        "sparse": "--oem 3 --psm 11",
        "block": "--oem 3 --psm 4"
    }

    results = {}

    for key, config in configs.items():
        try:
            text_value = pytesseract.image_to_string(
                image,
                config=config
            )
            results[key] = (text_value or "").strip()
        except Exception as exc:
            results[key] = f"OCR_PASS_FAILED: {str(exc)}"

    usable_texts = [
        text_value
        for text_value in results.values()
        if text_value and not text_value.startswith("OCR_PASS_FAILED")
    ]

    combined_text = "\n\n".join(usable_texts).strip()
    best_text = max(usable_texts, key=len) if usable_texts else ""

    return {
        "engine": "tesseract-multipass-v3",
        "passes": results,
        "combined_text": combined_text,
        "best_text": best_text,
        "character_count": len(combined_text)
    }


def normalize_ocr_text(text_value: str):
    text_value = text_value or ""

    replacements = {
        "O": "0",
        "o": "0",
        "S": "$",
        ",": ".",
        "l": "1",
        "|": "1"
    }

    normalized = text_value

    for old, new_value in replacements.items():
        normalized = normalized.replace(old, new_value)

    normalized = re.sub(r"[^\S\r\n]+", " ", normalized)

    return normalized


def extract_merchant_name_v3(text_value: str):
    lines = [
        line.strip()
        for line in (text_value or "").splitlines()
        if line.strip()
    ]

    for line in lines[:10]:
        lower_line = line.lower()

        if len(line) < 3:
            continue

        if any(keyword in lower_line for keyword in OCR_NOISE_KEYWORDS):
            continue

        if re.search(r"\d+\.\d{2}", line):
            continue

        if re.search(r"\d{1,2}/\d{1,2}/\d{2,4}", line):
            continue

        cleaned = re.sub(r"[^A-Za-z0-9&'\-\.\s]", "", line).strip()

        if len(cleaned) >= 3:
            return cleaned[:100]

    return lines[0][:100] if lines else None


def extract_total_amount_v3(text_value: str):
    normalized = normalize_ocr_text(text_value)

    priority_patterns = [
        r"(?:grand\s+total|total\s+due|amount\s+due|balance\s+due|total|sale)\s*[:\-]?\s*\$?\s*(\d+\.\d{2})",
        r"\$?\s*(\d+\.\d{2})\s*(?:total|due|paid)"
    ]

    candidates = []

    for pattern in priority_patterns:
        matches = re.findall(
            pattern,
            normalized,
            re.IGNORECASE
        )

        for match in matches:
            try:
                number = float(match)

                if 0 < number < 10000:
                    candidates.append(number)
            except ValueError:
                pass

    if candidates:
        return candidates[-1]

    money_matches = re.findall(
        r"\$?\s*(\d+\.\d{2})",
        normalized
    )

    money_values = []

    for value in money_matches:
        try:
            number = float(value)

            if 0 < number < 10000:
                money_values.append(number)
        except ValueError:
            pass

    if money_values:
        return max(money_values)

    return None


def extract_receipt_date_v3(text_value: str):
    date_patterns = [
        r"\d{1,2}/\d{1,2}/\d{4}",
        r"\d{1,2}/\d{1,2}/\d{2}",
        r"\d{1,2}-\d{1,2}-\d{4}",
        r"\d{4}-\d{1,2}-\d{1,2}",
        r"[A-Za-z]+\s+\d{1,2},\s+\d{4}"
    ]

    date_formats = [
        "%m/%d/%Y",
        "%m/%d/%y",
        "%m-%d-%Y",
        "%Y-%m-%d",
        "%B %d, %Y"
    ]

    for pattern in date_patterns:
        matches = re.findall(
            pattern,
            text_value or ""
        )

        for date_text in matches:
            for date_format in date_formats:
                try:
                    return datetime.strptime(
                        date_text,
                        date_format
                    ).date()
                except ValueError:
                    pass

    return None


def calculate_receipt_confidence_v3(
    merchant_name,
    amount,
    receipt_date,
    raw_text: str
):
    merchant_confidence = 0
    amount_confidence = 0
    date_confidence = 0

    if merchant_name:
        merchant_confidence = 70

        if len(merchant_name) >= 5:
            merchant_confidence += 15

        if not re.search(r"\d+\.\d{2}", merchant_name):
            merchant_confidence += 10

    if amount is not None:
        amount_confidence = 75

        if re.search(
            r"(total|amount due|balance due|grand total)",
            raw_text or "",
            re.IGNORECASE
        ):
            amount_confidence += 20

    if receipt_date:
        date_confidence = 90

    merchant_confidence = min(merchant_confidence, 100)
    amount_confidence = min(amount_confidence, 100)
    date_confidence = min(date_confidence, 100)

    scores = [
        merchant_confidence,
        amount_confidence,
        date_confidence
    ]

    overall = round(sum(scores) / len(scores), 2)

    return {
        "merchant": merchant_confidence,
        "amount": amount_confidence,
        "date": date_confidence,
        "overall": overall
    }


def extract_receipt_fields_v3(text_value: str):
    merchant_name = extract_merchant_name_v3(text_value)
    amount = extract_total_amount_v3(text_value)
    receipt_date = extract_receipt_date_v3(text_value)

    confidence = calculate_receipt_confidence_v3(
        merchant_name=merchant_name,
        amount=amount,
        receipt_date=receipt_date,
        raw_text=text_value
    )

    return {
        "merchant_name": merchant_name,
        "receipt_amount": amount,
        "receipt_date": receipt_date,
        "confidence": confidence,
        "review_status": "Ready For Review" if merchant_name and amount and receipt_date else "Needs Review"
    }


def process_receipt_image_v3(image_path: str):
    image = preprocess_receipt_image(image_path)
    ocr_result = run_multipass_ocr(image)

    text_for_extraction = (
        ocr_result["combined_text"]
        or ocr_result["best_text"]
    )

    extracted_fields = extract_receipt_fields_v3(
        text_for_extraction
    )

    return {
        "ocr": ocr_result,
        "fields": extracted_fields
    }


@app.post("/upload-receipt")
async def upload_receipt(
    file: UploadFile = File(...),
    transaction_id: str | None = Form(None),
    current_user: str = Depends(get_current_user)
):
    upload_dir = "uploads/receipts"
    os.makedirs(upload_dir, exist_ok=True)

    file_extension = file.filename.split(".")[-1]
    unique_filename = f"{uuid4()}.{file_extension}"
    file_path = os.path.join(upload_dir, unique_filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    with engine.connect() as connection:
        if transaction_id:
            transaction = connection.execute(
                text("""
                    SELECT transaction_id
                    FROM transactions
                    WHERE
                        transaction_id = :transaction_id
                        AND user_id = :user_id
                """),
                {
                    "transaction_id": transaction_id,
                    "user_id": current_user
                }
            ).fetchone()

            if not transaction:
                return {"error": "Transaction not found for current user"}

        connection.execute(
            text("""
                INSERT INTO receipts
                (
                    user_id,
                    transaction_id,
                    file_path,
                    extracted_text,
                    review_status,
                    reviewed_by_user,
                    receipt_locked
                )
                VALUES
                (
                    :user_id,
                    :transaction_id,
                    :file_path,
                    :extracted_text,
                    'Needs Review',
                    FALSE,
                    FALSE
                )
            """),
            {
                "user_id": current_user,
                "transaction_id": transaction_id,
                "file_path": file_path,
                "extracted_text": None
            }
        )

        connection.commit()

    return {
        "message": "Receipt uploaded successfully",
        "file_path": file_path
    }


@app.get("/receipts")
def get_receipts(current_user: str = Depends(get_current_user)):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    r.receipt_id,
                    r.transaction_id,
                    r.file_path,
                    COALESCE(r.ocr_status, 'Pending'),
                    COALESCE(t.merchant_name, r.reviewed_merchant_name, r.merchant_name),
                    COALESCE(t.transaction_date, r.reviewed_date, r.receipt_date),
                    COALESCE(r.review_status, 'Needs Review'),
                    COALESCE(r.receipt_locked, FALSE),
                    COALESCE(r.reviewed_by_user, FALSE)
                FROM receipts r
                LEFT JOIN transactions t
                    ON r.transaction_id = t.transaction_id
                WHERE r.user_id = :user_id
                ORDER BY r.receipt_id DESC
            """),
            {"user_id": current_user}
        )

        receipts = []

        for row in result:
            receipts.append({
                "receipt_id": str(row[0]),
                "transaction_id": str(row[1]) if row[1] else None,
                "file_path": row[2],
                "ocr_status": row[3],
                "merchant_name": row[4],
                "transaction_date": str(row[5]) if row[5] else None,
                "review_status": row[6],
                "receipt_locked": bool(row[7]),
                "reviewed_by_user": bool(row[8])
            })

        return {"receipts": receipts}


@app.get("/receipt/{receipt_id}")
def get_receipt_detail(
    receipt_id: str,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    r.receipt_id,
                    r.transaction_id,
                    r.file_path,
                    COALESCE(r.ocr_status, 'Pending') AS ocr_status,
                    r.extracted_text,

                    t.merchant_name AS transaction_merchant_name,
                    t.transaction_date,
                    t.amount AS transaction_amount,

                    r.merchant_name AS receipt_merchant_name,
                    r.receipt_amount,
                    r.receipt_date,
                    r.extraction_confidence,
                    r.matched_transaction_id,
                    r.match_confidence,
                    r.auto_created_transaction,

                    r.reviewed_merchant_name,
                    r.reviewed_amount,
                    r.reviewed_date,
                    r.reviewed_by_user,
                    r.reviewed_at,
                    r.review_status,
                    r.ocr_confidence,
                    r.ocr_engine,
                    r.receipt_locked,
                    r.locked_at

                FROM receipts r
                LEFT JOIN transactions t
                    ON r.transaction_id = t.transaction_id
                WHERE
                    r.receipt_id = :receipt_id
                    AND r.user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        )

        row = result.fetchone()

        if not row:
            return {"error": "Receipt not found"}

        return {
            "receipt_id": str(row[0]),
            "transaction_id": str(row[1]) if row[1] else None,
            "file_path": row[2],
            "ocr_status": row[3],
            "extracted_text": row[4],

            "transaction_merchant_name": row[5],
            "transaction_date": str(row[6]) if row[6] else None,
            "transaction_amount": float(row[7]) if row[7] is not None else None,

            "receipt_merchant_name": row[8],
            "receipt_amount": float(row[9]) if row[9] is not None else None,
            "receipt_date": str(row[10]) if row[10] else None,
            "extraction_confidence": float(row[11]) if row[11] is not None else 0,
            "matched_transaction_id": str(row[12]) if row[12] else None,
            "match_confidence": float(row[13]) if row[13] is not None else 0,
            "auto_created_transaction": bool(row[14]) if row[14] is not None else False,

            "reviewed_merchant_name": row[15],
            "reviewed_amount": float(row[16]) if row[16] is not None else None,
            "reviewed_date": str(row[17]) if row[17] else None,
            "reviewed_by_user": bool(row[18]) if row[18] is not None else False,
            "reviewed_at": str(row[19]) if row[19] else None,
            "review_status": row[20],
            "ocr_confidence": float(row[21]) if row[21] is not None else 0,
            "ocr_engine": row[22],
            "receipt_locked": bool(row[23]) if row[23] is not None else False,
            "locked_at": str(row[24]) if row[24] else None
        }


@app.post("/process-receipt/{receipt_id}")
def process_receipt(
    receipt_id: str,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        receipt = connection.execute(
            text("""
                SELECT file_path, COALESCE(receipt_locked, FALSE)
                FROM receipts
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        ).fetchone()

        if not receipt:
            return {"error": "Receipt not found"}

        if receipt[1]:
            return {"error": "Receipt is locked and already linked to a transaction."}

        file_path = receipt[0]

        try:
            result = process_receipt_image_v3(file_path)

            extracted_text = (
                result["ocr"]["combined_text"]
                or result["ocr"]["best_text"]
            )
            fields = result["fields"]
            receipt_date = fields["receipt_date"]

            if not extracted_text:
                connection.execute(
                    text("""
                        UPDATE receipts
                        SET
                            ocr_status = 'Failed',
                            review_status = 'OCR Failed'
                        WHERE receipt_id = :receipt_id
                          AND user_id = :user_id
                    """),
                    {
                        "receipt_id": receipt_id,
                        "user_id": current_user
                    }
                )

                connection.commit()

                return {"error": "OCR failed. No readable text was extracted."}

            connection.execute(
                text("""
                    UPDATE receipts
                    SET
                        extracted_text = :extracted_text,
                        ocr_status = 'Completed',
                        merchant_name = :merchant_name,
                        receipt_amount = :receipt_amount,
                        receipt_date = :receipt_date,
                        extraction_confidence = :extraction_confidence,
                        ocr_confidence = :ocr_confidence,
                        ocr_engine = :ocr_engine,
                        ocr_raw_json = CAST(:ocr_raw_json AS JSONB),
                        review_status = :review_status,

                        reviewed_merchant_name = COALESCE(reviewed_merchant_name, :merchant_name),
                        reviewed_amount = COALESCE(reviewed_amount, :receipt_amount),
                        reviewed_date = COALESCE(reviewed_date, :receipt_date)
                    WHERE receipt_id = :receipt_id
                      AND user_id = :user_id
                """),
                {
                    "extracted_text": extracted_text,
                    "merchant_name": fields["merchant_name"],
                    "receipt_amount": fields["receipt_amount"],
                    "receipt_date": receipt_date,
                    "extraction_confidence": fields["confidence"]["overall"],
                    "ocr_confidence": fields["confidence"]["overall"],
                    "ocr_engine": result["ocr"]["engine"],
                    "ocr_raw_json": json.dumps(result, default=str),
                    "review_status": fields["review_status"],
                    "receipt_id": receipt_id,
                    "user_id": current_user
                }
            )

            connection.commit()

            return {
                "message": "OCR completed. Review extracted fields before creating transaction.",
                "ocr_status": "Completed",
                "review_status": fields["review_status"],
                "ocr_guess": {
                    "merchant_name": fields["merchant_name"],
                    "receipt_amount": fields["receipt_amount"],
                    "receipt_date": str(receipt_date) if receipt_date else None,
                    "confidence": fields["confidence"]
                },
                "character_count": result["ocr"]["character_count"]
            }

        except Exception as exc:
            connection.execute(
                text("""
                    UPDATE receipts
                    SET
                        ocr_status = 'Failed',
                        review_status = 'OCR Failed'
                    WHERE receipt_id = :receipt_id
                      AND user_id = :user_id
                """),
                {
                    "receipt_id": receipt_id,
                    "user_id": current_user
                }
            )

            connection.commit()

            return {"error": str(exc)}


@app.post("/analyze-receipt/{receipt_id}")
def analyze_receipt(
    receipt_id: str,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        row = connection.execute(
            text("""
                SELECT extracted_text, COALESCE(receipt_locked, FALSE)
                FROM receipts
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        ).fetchone()

        if not row:
            return {"error": "Receipt not found"}

        if row[1]:
            return {"error": "Receipt is locked and already linked to a transaction."}

        extracted_text = row[0]

        if not extracted_text:
            return {"error": "No OCR text found. Process OCR first."}

        fields = extract_receipt_fields_v3(extracted_text)
        receipt_date = fields["receipt_date"]

        connection.execute(
            text("""
                UPDATE receipts
                SET
                    merchant_name = :merchant_name,
                    receipt_amount = :receipt_amount,
                    receipt_date = :receipt_date,
                    extraction_confidence = :extraction_confidence,
                    ocr_confidence = :ocr_confidence,
                    review_status = :review_status,

                    reviewed_merchant_name = COALESCE(reviewed_merchant_name, :merchant_name),
                    reviewed_amount = COALESCE(reviewed_amount, :receipt_amount),
                    reviewed_date = COALESCE(reviewed_date, :receipt_date)
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "merchant_name": fields["merchant_name"],
                "receipt_amount": fields["receipt_amount"],
                "receipt_date": receipt_date,
                "extraction_confidence": fields["confidence"]["overall"],
                "ocr_confidence": fields["confidence"]["overall"],
                "review_status": fields["review_status"],
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        )

        connection.commit()

        return {
            "message": "Receipt analyzed. Review and approve fields before creating transaction.",
            "review_status": fields["review_status"],
            "ocr_guess": {
                "merchant_name": fields["merchant_name"],
                "receipt_amount": fields["receipt_amount"],
                "receipt_date": str(receipt_date) if receipt_date else None,
                "confidence": fields["confidence"]
            }
        }


@app.post("/receipt/{receipt_id}/review")
def save_reviewed_receipt_fields(
    receipt_id: str,
    request: ReceiptReviewUpdate,
    current_user: str = Depends(get_current_user)
):
    if not request.reviewed_merchant_name.strip():
        return {"error": "Reviewed merchant name is required."}

    if request.reviewed_amount <= 0:
        return {"error": "Reviewed amount must be greater than 0."}

    try:
        reviewed_date = datetime.strptime(
            request.reviewed_date,
            "%Y-%m-%d"
        ).date()
    except ValueError:
        return {"error": "Reviewed date must use YYYY-MM-DD format."}

    with engine.connect() as connection:
        receipt = connection.execute(
            text("""
                SELECT receipt_id, COALESCE(receipt_locked, FALSE)
                FROM receipts
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        ).fetchone()

        if not receipt:
            return {"error": "Receipt not found"}

        if receipt[1]:
            return {"error": "Receipt is locked and already linked to a transaction."}

        connection.execute(
            text("""
                UPDATE receipts
                SET
                    reviewed_merchant_name = :reviewed_merchant_name,
                    reviewed_amount = :reviewed_amount,
                    reviewed_date = :reviewed_date,
                    reviewed_by_user = TRUE,
                    reviewed_at = CURRENT_TIMESTAMP,
                    review_status = 'Approved'
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "reviewed_merchant_name": request.reviewed_merchant_name.strip(),
                "reviewed_amount": request.reviewed_amount,
                "reviewed_date": reviewed_date,
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        )

        connection.commit()

        return {
            "message": "Reviewed receipt fields saved.",
            "review_status": "Approved",
            "reviewed_by_user": True,
            "approved_receipt_data": {
                "reviewed_merchant_name": request.reviewed_merchant_name.strip(),
                "reviewed_amount": request.reviewed_amount,
                "reviewed_date": str(reviewed_date)
            }
        }


@app.post("/match-receipt/{receipt_id}")
def match_receipt(
    receipt_id: str,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        receipt = connection.execute(
            text("""
                SELECT
                    COALESCE(reviewed_merchant_name, merchant_name),
                    COALESCE(reviewed_amount, receipt_amount),
                    COALESCE(reviewed_date, receipt_date),
                    COALESCE(receipt_locked, FALSE)
                FROM receipts
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        ).fetchone()

        if not receipt:
            return {"error": "Receipt not found"}

        if receipt[3]:
            return {"error": "Receipt is locked and already linked to a transaction."}

        receipt_merchant = receipt[0]
        receipt_amount = receipt[1]
        receipt_date = receipt[2]

        if not receipt_amount:
            return {"error": "Analyze or review receipt first. Receipt amount missing."}

        possible_matches = connection.execute(
            text("""
                SELECT
                    transaction_id,
                    merchant_name,
                    amount,
                    transaction_date
                FROM transactions
                WHERE
                    user_id = :user_id
                    AND amount BETWEEN :low_amount AND :high_amount
                ORDER BY transaction_date DESC
            """),
            {
                "user_id": current_user,
                "low_amount": float(receipt_amount) - 1.00,
                "high_amount": float(receipt_amount) + 1.00
            }
        ).fetchall()

        best_match = None
        best_score = 0

        for transaction in possible_matches:
            score = 0

            transaction_merchant = transaction[1] or ""
            transaction_amount = float(transaction[2])
            transaction_date = transaction[3]

            amount_difference = abs(
                transaction_amount - float(receipt_amount)
            )

            if amount_difference < 0.01:
                score += 50
            elif amount_difference <= 0.50:
                score += 35
            elif amount_difference <= 1.00:
                score += 20

            if receipt_date and transaction_date:
                if str(receipt_date) == str(transaction_date):
                    score += 25

            if receipt_merchant and transaction_merchant:
                receipt_lower = receipt_merchant.lower()
                transaction_lower = transaction_merchant.lower()

                if receipt_lower in transaction_lower or transaction_lower in receipt_lower:
                    score += 25
                elif receipt_lower.split()[0] in transaction_lower:
                    score += 15

            if score > best_score:
                best_score = score
                best_match = transaction

        if not best_match:
            return {
                "message": "No matching transaction found",
                "match_confidence": 0
            }

        connection.execute(
            text("""
                UPDATE receipts
                SET
                    matched_transaction_id = :matched_transaction_id,
                    transaction_id = :matched_transaction_id,
                    match_confidence = :match_confidence,
                    receipt_locked = TRUE,
                    locked_at = CURRENT_TIMESTAMP,
                    review_status = 'Linked'
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "matched_transaction_id": best_match[0],
                "match_confidence": best_score,
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        )

        connection.commit()

        return {
            "message": "Best match found. Receipt linked and locked.",
            "matched_transaction_id": str(best_match[0]),
            "transaction_merchant": best_match[1],
            "transaction_amount": float(best_match[2]),
            "transaction_date": str(best_match[3]),
            "match_confidence": best_score
        }


@app.post("/create-transaction-from-receipt/{receipt_id}")
def create_transaction_from_receipt(
    receipt_id: str,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        receipt = connection.execute(
            text("""
                SELECT
                    receipt_id,
                    transaction_id,
                    reviewed_merchant_name,
                    reviewed_amount,
                    reviewed_date,
                    reviewed_by_user,
                    COALESCE(receipt_locked, FALSE)
                FROM receipts
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        ).fetchone()

        if not receipt:
            return {"error": "Receipt not found"}

        existing_transaction_id = receipt[1]
        reviewed_merchant_name = receipt[2]
        reviewed_amount = receipt[3]
        reviewed_date = receipt[4]
        reviewed_by_user = receipt[5]
        receipt_locked = receipt[6]

        if receipt_locked and existing_transaction_id:
            return {
                "message": "Receipt is already locked and linked to a transaction.",
                "created": False,
                "linked": True,
                "transaction_id": str(existing_transaction_id)
            }

        if not reviewed_by_user:
            return {
                "error": "Review and approve receipt fields before creating a transaction.",
                "created": False,
                "requires_review": True
            }

        if not reviewed_merchant_name or not reviewed_amount or not reviewed_date:
            return {
                "error": "Approved receipt data is incomplete.",
                "created": False,
                "requires_review": True
            }

        duplicate_transaction = connection.execute(
            text("""
                SELECT
                    transaction_id,
                    merchant_name,
                    amount,
                    transaction_date,
                    transaction_type,
                    category_id,
                    ai_categorized
                FROM transactions
                WHERE user_id = :user_id
                  AND transaction_date = :transaction_date
                  AND ABS(amount - :amount) < 0.01
                  AND LOWER(merchant_name) = LOWER(:merchant_name)
                LIMIT 1
            """),
            {
                "user_id": current_user,
                "transaction_date": reviewed_date,
                "amount": reviewed_amount,
                "merchant_name": reviewed_merchant_name
            }
        ).fetchone()

        if duplicate_transaction:
            connection.execute(
                text("""
                    UPDATE receipts
                    SET
                        transaction_id = :transaction_id,
                        matched_transaction_id = :transaction_id,
                        match_confidence = 100,
                        auto_created_transaction = FALSE,
                        receipt_locked = TRUE,
                        locked_at = CURRENT_TIMESTAMP,
                        review_status = 'Linked'
                    WHERE receipt_id = :receipt_id
                      AND user_id = :user_id
                """),
                {
                    "transaction_id": duplicate_transaction[0],
                    "receipt_id": receipt_id,
                    "user_id": current_user
                }
            )

            connection.commit()

            return {
                "message": "Matching transaction already exists. Receipt linked instead.",
                "created": False,
                "linked": True,
                "transaction": {
                    "transaction_id": str(duplicate_transaction[0]),
                    "merchant_name": duplicate_transaction[1],
                    "amount": float(duplicate_transaction[2]),
                    "transaction_date": str(duplicate_transaction[3]),
                    "transaction_type": duplicate_transaction[4],
                    "category_id": duplicate_transaction[5],
                    "ai_categorized": duplicate_transaction[6]
                }
            }

        new_category_id, confidence = determine_category(
            reviewed_merchant_name
        )

        if new_category_id:
            category_id = new_category_id
            ai_categorized = True
        else:
            category_id = 17
            ai_categorized = False

        transaction_result = connection.execute(
            text("""
                INSERT INTO transactions
                (
                    user_id,
                    transaction_date,
                    merchant_name,
                    description,
                    amount,
                    transaction_type,
                    category_id,
                    is_business,
                    ai_categorized
                )
                VALUES
                (
                    :user_id,
                    :transaction_date,
                    :merchant_name,
                    :description,
                    :amount,
                    'expense',
                    :category_id,
                    TRUE,
                    :ai_categorized
                )
                RETURNING transaction_id
            """),
            {
                "user_id": current_user,
                "transaction_date": reviewed_date,
                "merchant_name": reviewed_merchant_name,
                "description": "Created from approved receipt data",
                "amount": reviewed_amount,
                "category_id": category_id,
                "ai_categorized": ai_categorized
            }
        )

        new_transaction_id = transaction_result.fetchone()[0]

        if new_category_id:
            log_ai_categorization(
                connection,
                new_transaction_id,
                reviewed_merchant_name,
                None,
                new_category_id,
                confidence
            )

        connection.execute(
            text("""
                UPDATE receipts
                SET
                    transaction_id = :transaction_id,
                    matched_transaction_id = :transaction_id,
                    match_confidence = 100,
                    auto_created_transaction = TRUE,
                    receipt_locked = TRUE,
                    locked_at = CURRENT_TIMESTAMP,
                    review_status = 'Transaction Created'
                WHERE receipt_id = :receipt_id
                  AND user_id = :user_id
            """),
            {
                "transaction_id": new_transaction_id,
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        )

        verification = connection.execute(
            text("""
                SELECT
                    transaction_id,
                    transaction_date,
                    merchant_name,
                    amount,
                    transaction_type,
                    category_id,
                    ai_categorized
                FROM transactions
                WHERE transaction_id = :transaction_id
                  AND user_id = :user_id
            """),
            {
                "transaction_id": new_transaction_id,
                "user_id": current_user
            }
        ).fetchone()

        if not verification:
            connection.rollback()
            raise HTTPException(
                status_code=500,
                detail="Transaction creation failed verification."
            )

        connection.commit()

        return {
            "message": "Transaction created from approved receipt data.",
            "created": True,
            "linked": True,
            "transaction": {
                "transaction_id": str(verification[0]),
                "transaction_date": str(verification[1]),
                "merchant_name": verification[2],
                "amount": float(verification[3]),
                "transaction_type": verification[4],
                "category_id": verification[5],
                "ai_categorized": verification[6]
            }
        }
