# AI Tax Strategy Platform — RC1 Release Notes

## Release Name

AI Tax Strategy Platform — RC1 Docker Build + OCR v3

## Status

Operational

## Verified Working

- Docker frontend container
- Docker backend container
- Docker PostgreSQL container
- Register
- Login
- Logout
- Refresh-token authentication
- Protected routes
- Transactions
- Manual transaction creation
- AI categorization
- Mileage tracking
- Receipt upload
- OCR processing
- OCR v3 reviewed receipt fields
- User approval step
- Transaction creation from approved receipt data
- Backend transaction verification
- Receipt locking to prevent duplicate creation
- Dashboard totals update
- Tax Estimate updates
- AI Tax Advisor updates

## Canonical Configuration

### Database Name

gig_tax_ai

### Backend Database URL

postgresql://postgres:postgres@db:5432/gig_tax_ai

### Local Docker URLs

- Frontend: http://localhost:8100
- Backend: http://localhost:8000
- FastAPI Docs: http://localhost:8000/docs

## Final Receipt Workflow

OCR guess  
→ User review/correction  
→ Approved receipt data  
→ Transaction creation from approved data  
→ Backend verifies the transaction exists  
→ Receipt locks to prevent duplicates  
→ Dashboard and tax views update

## OCR v3 Logic

OCR extracted fields are treated as guesses:

- merchant_name
- receipt_amount
- receipt_date

User-approved fields are treated as the source of truth:

- reviewed_merchant_name
- reviewed_amount
- reviewed_date
- reviewed_by_user = TRUE

Transactions are created only from approved receipt data.

## Required Database Tables

- users
- refresh_tokens
- expense_categories
- transactions
- mileage_logs
- receipts
- ai_categorization_log
- audit_logs

## Required OCR v3 Receipt Columns

- reviewed_merchant_name
- reviewed_amount
- reviewed_date
- reviewed_by_user
- reviewed_at
- review_status
- ocr_confidence
- ocr_engine
- ocr_raw_json
- receipt_locked
- locked_at

## Known Issues / Next Polish

- OCR accuracy can still improve with better preprocessing and image quality warnings.
- Email delivery for password reset and email verification should be configured with a real provider before public launch.
- The exposed OpenAI API key should be rotated immediately.
- Add automated database migrations later with Alembic or a migration runner.
- Add production hosting, SSL, backups, and monitoring before public deployment.

## RC1 Backup Commands

Export schema only:

```cmd
mkdir sql
docker exec ai_tax_db pg_dump -U postgres -d gig_tax_ai --schema-only --no-owner --no-privileges > sql\rc1_schema.sql
```

Optional full database backup:

```cmd
docker exec ai_tax_db pg_dump -U postgres -d gig_tax_ai --no-owner --no-privileges > sql\rc1_full_backup.sql
```

Verify schema file exists:

```cmd
dir sql\rc1_schema.sql
```

## Restore Schema Into Fresh Docker Database

```cmd
docker exec -i ai_tax_db psql -U postgres -d gig_tax_ai < sql\rc1_schema.sql
```

## RC1 Rule

Do not add new features until this working version is committed, backed up, and tagged.
