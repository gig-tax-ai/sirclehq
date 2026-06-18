from pydantic import BaseModel
from typing import Optional
from fastapi import FastAPI, Depends, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine
from sqlalchemy import text
from app.security.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)
import pandas as pd
from io import StringIO
import os
import shutil
from uuid import uuid4
import pytesseract
from PIL import Image
import re
from datetime import datetime

# TODO later: move this to .env
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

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
    vehicle_id: str
    trip_date: str
    start_location: str
    end_location: str
    miles_driven: float
    purpose: str


class RegisterRequest(BaseModel):
    first_name: str
    last_name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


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
    "cafe", "coffee"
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
            return {"error": "Invalid credentials"}

        if not verify_password(request.password, user[1]):
            return {"error": "Invalid credentials"}

        token = create_access_token({"sub": str(user[0])})

        return {
            "access_token": token,
            "token_type": "bearer"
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
            "quarterly_payment": round(quarterly_payment, 2)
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
                "purpose": mileage.purpose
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
# Receipts / OCR
# =========================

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
                    extracted_text
                )
                VALUES
                (
                    :user_id,
                    :transaction_id,
                    :file_path,
                    :extracted_text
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
                    COALESCE(t.merchant_name, r.merchant_name),
                    COALESCE(t.transaction_date, r.receipt_date)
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
                "transaction_date": str(row[5]) if row[5] else None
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
                    r.auto_created_transaction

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
            "auto_created_transaction": bool(row[14]) if row[14] is not None else False
        }


@app.post("/process-receipt/{receipt_id}")
def process_receipt(
    receipt_id: str,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        receipt = connection.execute(
            text("""
                SELECT file_path
                FROM receipts
                WHERE
                    receipt_id = :receipt_id
                    AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        ).fetchone()

        if not receipt:
            return {"error": "Receipt not found"}

        file_path = receipt[0]

        try:
            image = Image.open(file_path)
            extracted_text = pytesseract.image_to_string(image)

            connection.execute(
                text("""
                    UPDATE receipts
                    SET
                        extracted_text = :extracted_text,
                        ocr_status = 'Completed'
                    WHERE
                        receipt_id = :receipt_id
                        AND user_id = :user_id
                """),
                {
                    "extracted_text": extracted_text,
                    "receipt_id": receipt_id,
                    "user_id": current_user
                }
            )

            connection.commit()

            return {
                "message": "OCR completed",
                "extracted_text": extracted_text[:500]
            }

        except Exception as e:
            connection.execute(
                text("""
                    UPDATE receipts
                    SET ocr_status = 'Failed'
                    WHERE
                        receipt_id = :receipt_id
                        AND user_id = :user_id
                """),
                {
                    "receipt_id": receipt_id,
                    "user_id": current_user
                }
            )

            connection.commit()

            return {"error": str(e)}


def extract_receipt_data(text_value: str):
    lines = [
        line.strip()
        for line in text_value.splitlines()
        if line.strip()
    ]

    merchant_name = lines[0] if lines else None
    amount = None

    normalized_text = (
        text_value.replace("O", "0")
            .replace("o", "0")
            .replace("S", "$")
            .replace(",", ".")
    )

    total_match = re.search(
        r"Total\s*\$?\s*(\d+\.\d{2})",
        normalized_text,
        re.IGNORECASE
    )

    if total_match:
        amount = float(total_match.group(1))

    if amount is None:
        total_truncated_match = re.search(
            r"Total\s*\$?\s*(\d+)\.",
            normalized_text,
            re.IGNORECASE
        )

        if total_truncated_match:
            amount = float(total_truncated_match.group(1))

    if amount is None:
        amount_matches = re.findall(
            r"\$?\s*(\d+\.\d{2})",
            normalized_text
        )

        if amount_matches:
            amount = float(amount_matches[-1])

    if amount is None:
        truncated_matches = re.findall(
            r"\$?\s*(\d+)\.",
            normalized_text
        )

        if truncated_matches:
            amount = float(truncated_matches[-1])

    receipt_date = None

    date_patterns = [
        r"\d{2}/\d{2}/\d{4}",
        r"\d{2}-\d{2}-\d{4}",
        r"\d{4}-\d{2}-\d{2}",
        r"[A-Za-z]+\s+\d{1,2},\s+\d{4}"
    ]

    for pattern in date_patterns:
        match = re.search(pattern, text_value)

        if match:
            date_text = match.group()

            for fmt in ["%m/%d/%Y", "%m-%d-%Y", "%Y-%m-%d", "%B %d, %Y"]:
                try:
                    receipt_date = datetime.strptime(date_text, fmt).date()
                    break
                except ValueError:
                    pass

        if receipt_date:
            break

    confidence = 0

    if merchant_name:
        confidence += 30
    if amount is not None:
        confidence += 40
    if receipt_date:
        confidence += 30

    return {
        "merchant_name": merchant_name,
        "receipt_amount": amount,
        "receipt_date": receipt_date,
        "extraction_confidence": confidence
    }


@app.post("/analyze-receipt/{receipt_id}")
def analyze_receipt(
    receipt_id: str,
    current_user: str = Depends(get_current_user)
):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT extracted_text
                FROM receipts
                WHERE
                    receipt_id = :receipt_id
                    AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        )

        row = result.fetchone()

        if not row:
            return {"error": "Receipt not found"}

        extracted_text = row[0]

        if not extracted_text:
            return {"error": "No OCR text found. Process OCR first."}

        extracted_data = extract_receipt_data(extracted_text)

        connection.execute(
            text("""
                UPDATE receipts
                SET
                    merchant_name = :merchant_name,
                    receipt_amount = :receipt_amount,
                    receipt_date = :receipt_date,
                    extraction_confidence = :extraction_confidence
                WHERE
                    receipt_id = :receipt_id
                    AND user_id = :user_id
            """),
            {
                "merchant_name": extracted_data["merchant_name"],
                "receipt_amount": extracted_data["receipt_amount"],
                "receipt_date": extracted_data["receipt_date"],
                "extraction_confidence": extracted_data["extraction_confidence"],
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        )

        connection.commit()

        return {
            "message": "Receipt analyzed successfully",
            "merchant_name": extracted_data["merchant_name"],
            "receipt_amount": extracted_data["receipt_amount"],
            "receipt_date": str(extracted_data["receipt_date"]) if extracted_data["receipt_date"] else None,
            "extraction_confidence": extracted_data["extraction_confidence"]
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
                    merchant_name,
                    receipt_amount,
                    receipt_date
                FROM receipts
                WHERE
                    receipt_id = :receipt_id
                    AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        ).fetchone()

        if not receipt:
            return {"error": "Receipt not found"}

        receipt_merchant = receipt[0]
        receipt_amount = receipt[1]
        receipt_date = receipt[2]

        if not receipt_amount:
            return {"error": "Analyze receipt first. Receipt amount missing."}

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

            amount_difference = abs(transaction_amount - float(receipt_amount))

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
                    match_confidence = :match_confidence
                WHERE
                    receipt_id = :receipt_id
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
            "message": "Best match found",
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
                    merchant_name,
                    receipt_amount,
                    receipt_date,
                    auto_created_transaction,
                    matched_transaction_id
                FROM receipts
                WHERE
                    receipt_id = :receipt_id
                    AND user_id = :user_id
            """),
            {
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        ).fetchone()

        if not receipt:
            return {"error": "Receipt not found"}

        merchant_name = receipt[0]
        amount = receipt[1]
        receipt_date = receipt[2]
        auto_created = receipt[3]
        matched_transaction_id = receipt[4]

        if auto_created:
            return {"error": "Transaction has already been created from this receipt."}

        if matched_transaction_id:
            return {
                "error": "Receipt is already linked to an existing transaction.",
                "matched_transaction_id": str(matched_transaction_id)
            }

        if not merchant_name or not amount or not receipt_date:
            return {"error": "Analyze receipt first. Merchant, amount, or date is missing."}

        duplicate_transaction = connection.execute(
            text("""
                SELECT
                    transaction_id,
                    merchant_name,
                    amount,
                    transaction_date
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
                "transaction_date": receipt_date,
                "amount": amount,
                "merchant_name": merchant_name
            }
        ).fetchone()

        if duplicate_transaction:
            connection.execute(
                text("""
                    UPDATE receipts
                    SET
                        transaction_id = :matched_transaction_id,
                        matched_transaction_id = :matched_transaction_id,
                        match_confidence = 100,
                        auto_created_transaction = FALSE
                    WHERE
                        receipt_id = :receipt_id
                        AND user_id = :user_id
                """),
                {
                    "matched_transaction_id": duplicate_transaction[0],
                    "receipt_id": receipt_id,
                    "user_id": current_user
                }
            )

            connection.commit()

            return {
                "message": "Matching transaction already exists. Receipt linked instead.",
                "matched_transaction_id": str(duplicate_transaction[0]),
                "merchant_name": duplicate_transaction[1],
                "amount": float(duplicate_transaction[2]),
                "transaction_date": str(duplicate_transaction[3])
            }

        new_category_id, confidence = determine_category(merchant_name)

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
                "transaction_date": receipt_date,
                "merchant_name": merchant_name,
                "description": "Created from receipt OCR",
                "amount": amount,
                "category_id": category_id,
                "ai_categorized": ai_categorized
            }
        )

        new_transaction_id = transaction_result.fetchone()[0]

        if new_category_id:
            log_ai_categorization(
                connection,
                new_transaction_id,
                merchant_name,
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
                    auto_created_transaction = TRUE
                WHERE
                    receipt_id = :receipt_id
                    AND user_id = :user_id
            """),
            {
                "transaction_id": new_transaction_id,
                "receipt_id": receipt_id,
                "user_id": current_user
            }
        )

        connection.commit()

        return {
            "message": "Transaction created from receipt",
            "transaction_id": str(new_transaction_id),
            "merchant_name": merchant_name,
            "amount": float(amount),
            "transaction_date": str(receipt_date),
            "category_id": category_id,
            "ai_categorized": ai_categorized
        }
