import re
from datetime import datetime
from typing import Any, Dict, List, Optional

import pytesseract
from PIL import Image, ImageOps, ImageFilter


NOISE_KEYWORDS = [
    "total",
    "subtotal",
    "tax",
    "visa",
    "mastercard",
    "amex",
    "cash",
    "change",
    "approved",
    "auth",
    "receipt",
    "invoice",
    "thank",
    "date",
    "time",
    "sale",
    "balance",
    "amount",
    "card",
    "debit",
    "credit",
    "merchant copy",
    "customer copy",
    "terminal",
    "transaction",
    "ref",
    "authorization",
]


def preprocess_receipt_image(image_path: str) -> Image.Image:
    """
    Tesseract performs much better when receipt images are normalized before OCR.
    This is intentionally local and dependency-light for Docker RC1.
    """
    image = Image.open(image_path)

    # Normalize color / contrast.
    image = image.convert("L")
    image = ImageOps.autocontrast(image)

    # Resize small mobile screenshots/receipts.
    width, height = image.size
    scale = 2 if max(width, height) < 2400 else 1
    if scale > 1:
        image = image.resize((width * scale, height * scale))

    # Sharpen and threshold.
    image = image.filter(ImageFilter.SHARPEN)
    image = image.point(lambda pixel: 255 if pixel > 175 else 0)

    return image


def run_multipass_ocr(image: Image.Image) -> Dict[str, Any]:
    """
    Multi-pass OCR gives us better coverage for receipts:
    - General block reading
    - Sparse text reading
    - Numeric-heavy reading
    """
    configs = {
        "general": "--oem 3 --psm 6",
        "sparse": "--oem 3 --psm 11",
        "block": "--oem 3 --psm 4",
    }

    results: Dict[str, str] = {}

    for key, config in configs.items():
        try:
            text_value = pytesseract.image_to_string(image, config=config)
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
        "character_count": len(combined_text),
    }


def normalize_ocr_text(text_value: str) -> str:
    text_value = text_value or ""

    replacements = {
        "O": "0",
        "o": "0",
        "S": "$",
        ",": ".",
        "l": "1",
        "|": "1",
    }

    normalized = text_value
    for old, new in replacements.items():
        normalized = normalized.replace(old, new)

    normalized = re.sub(r"[^\S\r\n]+", " ", normalized)
    return normalized


def extract_merchant_name(text_value: str) -> Optional[str]:
    lines = [
        line.strip()
        for line in (text_value or "").splitlines()
        if line.strip()
    ]

    for line in lines[:10]:
        lower_line = line.lower()

        if len(line) < 3:
            continue

        if any(keyword in lower_line for keyword in NOISE_KEYWORDS):
            continue

        if re.search(r"\d+\.\d{2}", line):
            continue

        if re.search(r"\d{1,2}/\d{1,2}/\d{2,4}", line):
            continue

        cleaned = re.sub(r"[^A-Za-z0-9&'\-\.\s]", "", line).strip()

        if len(cleaned) >= 3:
            return cleaned[:100]

    return lines[0][:100] if lines else None


def extract_total_amount(text_value: str) -> Optional[float]:
    normalized = normalize_ocr_text(text_value)

    priority_patterns = [
        r"(?:grand\s+total|total\s+due|amount\s+due|balance\s+due|total|sale)\s*[:\-]?\s*\$?\s*(\d+\.\d{2})",
        r"\$?\s*(\d+\.\d{2})\s*(?:total|due|paid)",
    ]

    candidates: List[float] = []

    for pattern in priority_patterns:
        matches = re.findall(pattern, normalized, re.IGNORECASE)
        for match in matches:
            try:
                number = float(match)
                if 0 < number < 10000:
                    candidates.append(number)
            except ValueError:
                pass

    if candidates:
        return candidates[-1]

    money_matches = re.findall(r"\$?\s*(\d+\.\d{2})", normalized)

    money_values: List[float] = []

    for value in money_matches:
        try:
            number = float(value)
            if 0 < number < 10000:
                money_values.append(number)
        except ValueError:
            pass

    # On receipts, the largest currency number is often the total.
    if money_values:
        return max(money_values)

    return None


def extract_receipt_date(text_value: str) -> Optional[datetime.date]:
    date_patterns = [
        r"\d{1,2}/\d{1,2}/\d{4}",
        r"\d{1,2}/\d{1,2}/\d{2}",
        r"\d{1,2}-\d{1,2}-\d{4}",
        r"\d{4}-\d{1,2}-\d{1,2}",
        r"[A-Za-z]+\s+\d{1,2},\s+\d{4}",
    ]

    date_formats = [
        "%m/%d/%Y",
        "%m/%d/%y",
        "%m-%d-%Y",
        "%Y-%m-%d",
        "%B %d, %Y",
    ]

    for pattern in date_patterns:
        matches = re.findall(pattern, text_value or "")
        for date_text in matches:
            for date_format in date_formats:
                try:
                    return datetime.strptime(date_text, date_format).date()
                except ValueError:
                    pass

    return None


def calculate_field_confidence(
    merchant_name: Optional[str],
    amount: Optional[float],
    receipt_date: Optional[datetime.date],
    raw_text: str,
) -> Dict[str, Any]:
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
        if re.search(r"(total|amount due|balance due|grand total)", raw_text or "", re.IGNORECASE):
            amount_confidence += 20

    if receipt_date:
        date_confidence = 90

    merchant_confidence = min(merchant_confidence, 100)
    amount_confidence = min(amount_confidence, 100)
    date_confidence = min(date_confidence, 100)

    available_scores = [merchant_confidence, amount_confidence, date_confidence]
    overall = round(sum(available_scores) / len(available_scores), 2)

    return {
        "merchant": merchant_confidence,
        "amount": amount_confidence,
        "date": date_confidence,
        "overall": overall,
    }


def extract_receipt_fields(text_value: str) -> Dict[str, Any]:
    merchant_name = extract_merchant_name(text_value)
    amount = extract_total_amount(text_value)
    receipt_date = extract_receipt_date(text_value)

    confidence = calculate_field_confidence(
        merchant_name=merchant_name,
        amount=amount,
        receipt_date=receipt_date,
        raw_text=text_value,
    )

    return {
        "merchant_name": merchant_name,
        "receipt_amount": amount,
        "receipt_date": receipt_date,
        "confidence": confidence,
        "review_status": "Ready For Review" if merchant_name and amount and receipt_date else "Needs Review",
    }


def process_receipt_image_v3(image_path: str) -> Dict[str, Any]:
    image = preprocess_receipt_image(image_path)
    ocr_result = run_multipass_ocr(image)

    text_for_extraction = ocr_result["combined_text"] or ocr_result["best_text"]

    extracted_fields = extract_receipt_fields(text_for_extraction)

    return {
        "ocr": ocr_result,
        "fields": extracted_fields,
    }
