CREATE EXTENSION IF NOT EXISTS "pgcrypto";

ALTER TABLE receipts
    ADD COLUMN IF NOT EXISTS reviewed_merchant_name TEXT,
    ADD COLUMN IF NOT EXISTS reviewed_amount NUMERIC(12,2),
    ADD COLUMN IF NOT EXISTS reviewed_date DATE,
    ADD COLUMN IF NOT EXISTS reviewed_by_user BOOLEAN DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMP,
    ADD COLUMN IF NOT EXISTS review_status TEXT DEFAULT 'Needs Review',
    ADD COLUMN IF NOT EXISTS ocr_confidence NUMERIC(5,2) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS ocr_engine TEXT,
    ADD COLUMN IF NOT EXISTS ocr_raw_json JSONB,
    ADD COLUMN IF NOT EXISTS receipt_locked BOOLEAN DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS locked_at TIMESTAMP;

CREATE INDEX IF NOT EXISTS idx_receipts_review_status
ON receipts(review_status);

CREATE INDEX IF NOT EXISTS idx_receipts_reviewed_by_user
ON receipts(reviewed_by_user);

CREATE INDEX IF NOT EXISTS idx_receipts_locked
ON receipts(receipt_locked);

CREATE INDEX IF NOT EXISTS idx_receipts_transaction_id
ON receipts(transaction_id);
