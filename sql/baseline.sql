--
-- PostgreSQL database dump
--

\restrict V3RaxIUnJXFNEl1cwKKM0cfyrp6dZZyxbVcwAZ6apOlpCmQEaYEyrvadoH0E6YW

-- Dumped from database version 17.10
-- Dumped by pg_dump version 17.10

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: pgcrypto; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA public;


--
-- Name: EXTENSION pgcrypto; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION pgcrypto IS 'cryptographic functions';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: ai_categorization_log; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ai_categorization_log (
    log_id uuid DEFAULT gen_random_uuid() NOT NULL,
    transaction_id uuid NOT NULL,
    merchant_name character varying(255),
    original_category_id integer,
    ai_category_id integer,
    confidence_score numeric(5,2),
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: ai_recommendations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ai_recommendations (
    recommendation_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    recommendation_type character varying(100),
    recommendation_text text,
    potential_savings numeric(12,2),
    confidence_score numeric(5,2),
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.audit_logs (
    audit_log_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    email text,
    event_type text NOT NULL,
    ip_address text,
    user_agent text,
    metadata text,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: email_verification_tokens; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.email_verification_tokens (
    email_verification_token_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    token_hash text NOT NULL,
    expires_at timestamp without time zone NOT NULL,
    used boolean DEFAULT false,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: expense_categories; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.expense_categories (
    category_id integer NOT NULL,
    category_name character varying(100),
    irs_code character varying(50),
    is_tax_deductible boolean DEFAULT true
);


--
-- Name: expense_categories_category_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.expense_categories_category_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: expense_categories_category_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.expense_categories_category_id_seq OWNED BY public.expense_categories.category_id;


--
-- Name: income_sources; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.income_sources (
    income_source_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    source_name character varying(255),
    source_type character varying(100),
    is_system_source boolean DEFAULT false,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: mileage_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.mileage_logs (
    mileage_log_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    vehicle_id uuid,
    trip_date date,
    start_location text,
    end_location text,
    miles_driven numeric(10,2),
    purpose text,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: organizations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.organizations (
    organization_id uuid DEFAULT gen_random_uuid() NOT NULL,
    organization_name character varying(255),
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: password_reset_tokens; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.password_reset_tokens (
    password_reset_token_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    token_hash text NOT NULL,
    expires_at timestamp without time zone NOT NULL,
    used boolean DEFAULT false,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: receipts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.receipts (
    receipt_id uuid DEFAULT gen_random_uuid() NOT NULL,
    transaction_id uuid,
    file_path text,
    extracted_text text,
    uploaded_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    ocr_status character varying(50) DEFAULT 'Pending'::character varying,
    merchant_name character varying(255),
    receipt_amount numeric(12,2),
    receipt_date date,
    extraction_confidence numeric(5,2),
    matched_transaction_id uuid,
    match_confidence numeric(5,2),
    auto_created_transaction boolean DEFAULT false,
    user_id uuid
);


--
-- Name: refresh_tokens; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.refresh_tokens (
    refresh_token_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    token_hash text NOT NULL,
    expires_at timestamp without time zone NOT NULL,
    revoked boolean DEFAULT false,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: subscriptions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.subscriptions (
    subscription_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    subscription_plan character varying(50),
    status character varying(50),
    renewal_date date,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: tax_estimates; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tax_estimates (
    estimate_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    tax_year integer,
    estimated_income numeric(12,2),
    estimated_deductions numeric(12,2),
    estimated_tax_owed numeric(12,2),
    self_employment_tax numeric(12,2),
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: transactions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.transactions (
    transaction_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    transaction_date date NOT NULL,
    merchant_name character varying(255),
    description text,
    amount numeric(12,2) NOT NULL,
    transaction_type character varying(50),
    category_id integer,
    income_source_id uuid,
    is_business boolean DEFAULT true,
    confidence_score numeric(5,2),
    ai_categorized boolean DEFAULT false,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: user_organizations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.user_organizations (
    user_organization_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    organization_id uuid,
    role_name character varying(50),
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    user_id uuid DEFAULT gen_random_uuid() NOT NULL,
    first_name character varying(100),
    last_name character varying(100),
    email character varying(255) NOT NULL,
    password_hash text NOT NULL,
    phone_number character varying(30),
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    is_active boolean DEFAULT true,
    email_verified boolean DEFAULT false
);


--
-- Name: vehicles; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.vehicles (
    vehicle_id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    make character varying(100),
    model character varying(100),
    vehicle_year integer,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: expense_categories category_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_categories ALTER COLUMN category_id SET DEFAULT nextval('public.expense_categories_category_id_seq'::regclass);


--
-- Data for Name: ai_categorization_log; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.ai_categorization_log (log_id, transaction_id, merchant_name, original_category_id, ai_category_id, confidence_score, created_at) FROM stdin;
420f04a3-daab-4c58-bad5-904b94d4fa30	c36ddc79-6c18-47e4-b27b-a56781411a2c	Shell Gas Station	3	3	95.00	2026-06-01 08:26:59.018471
23d620c2-831a-477c-9268-49ee0fab7288	3facb1b7-faf7-4647-a041-0debb55d5fe9	McDonald's	7	7	85.00	2026-06-01 08:27:48.972567
39bc9349-6294-4118-b60e-6145946d1f47	79220421-2a10-4e30-bd05-c7d2de06d79b	Wawa	3	3	95.00	2026-06-01 08:44:54.126779
c740f3ac-11f9-4e37-9e78-65307047af14	d7526e3a-2a91-4e72-8a0e-8b3305fb98e1	Shell Gas Station	3	3	95.00	2026-06-01 08:45:00.957154
e477c0e0-f7de-405c-875e-74d193cc4a91	f0670eeb-afce-4b80-ac42-13a97564509d	Microsoft Azure	9	9	95.00	2026-06-01 19:26:12.139785
314506ff-153b-4ecc-940d-e30a043c9733	074b067f-f089-49f3-86de-242680fdf0f6	Verizon	5	5	90.00	2026-06-01 19:26:16.682265
8f869688-22fd-4437-abc2-54896cd73f10	75e085e0-a3d7-4101-9de0-9046cac4d2a7	Shell Gas Station	3	3	95.00	2026-06-01 19:26:24.571028
622e36eb-4cf7-471d-8a13-de4074e39fe5	6050272b-d6f2-4e0c-b120-a1094aaa923d	Shell Gas Station	17	3	95.00	2026-06-01 19:48:51.806751
1f570732-01af-4eb5-a124-54e36c1ffdad	c1432eb3-340f-4bc9-92f4-1b281fbb312f	Wavy Wireless	5	5	90.00	2026-06-02 09:01:50.640123
\.


--
-- Data for Name: ai_recommendations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.ai_recommendations (recommendation_id, user_id, recommendation_type, recommendation_text, potential_savings, confidence_score, created_at) FROM stdin;
\.


--
-- Data for Name: audit_logs; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.audit_logs (audit_log_id, user_id, email, event_type, ip_address, user_agent, metadata, created_at) FROM stdin;
\.


--
-- Data for Name: email_verification_tokens; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.email_verification_tokens (email_verification_token_id, user_id, token_hash, expires_at, used, created_at) FROM stdin;
\.


--
-- Data for Name: expense_categories; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.expense_categories (category_id, category_name, irs_code, is_tax_deductible) FROM stdin;
1	Vehicle Expense	AUTO	t
2	Mileage	MILEAGE	t
3	Fuel	FUEL	t
4	Repairs and Maintenance	REPAIRS	t
5	Phone and Internet	PHONE_INTERNET	t
6	Supplies	SUPPLIES	t
7	Meals	MEALS	t
8	Advertising	ADVERTISING	t
9	Software and Subscriptions	SOFTWARE	t
10	Insurance	INSURANCE	t
11	Parking and Tolls	PARKING_TOLLS	t
12	Bank Fees	BANK_FEES	t
13	Office Expense	OFFICE	t
14	Professional Services	PROFESSIONAL_SERVICES	t
15	Education and Training	EDUCATION	t
16	Non-Deductible Personal Expense	PERSONAL	f
17	Uncategorized	UNCATEGORIZED	f
\.


--
-- Data for Name: income_sources; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.income_sources (income_source_id, user_id, source_name, source_type, is_system_source, created_at) FROM stdin;
207c3782-ab80-439b-aaa6-c8e3d75713b8	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Uber	rideshare	t	2026-05-27 20:46:36.348948
e2c006a1-6a93-4b47-bf41-82ccb5f383bb	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Uber Eats	delivery	t	2026-05-27 20:46:36.348948
f463e641-2ffe-4903-80f9-e66e5e9a982c	ee98c289-f08b-48c6-b1f6-d8623d6059e5	DoorDash	delivery	t	2026-05-27 20:46:36.348948
6e38acc2-0eab-4194-8706-ea793142a132	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Instacart	delivery	t	2026-05-27 20:46:36.348948
44081262-1ece-47b0-a0a9-7ebc4b320d05	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Lyft	rideshare	t	2026-05-27 20:46:36.348948
c4c18884-af91-44fa-9ad1-f6f41fb0d966	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Grubhub	delivery	t	2026-05-27 20:46:36.348948
965656da-6a36-488c-8cf8-4ecd4f8f7a4c	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Amazon Flex	delivery	t	2026-05-27 20:46:36.348948
648217ce-6e58-49a4-bbe9-ad1ac0c2eafd	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Spark Driver	delivery	t	2026-05-27 20:46:36.348948
d8dd7977-6680-45d2-b539-2e28063d9d2b	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Shipt	delivery	t	2026-05-27 20:46:36.348948
f90600b2-0c45-47f5-86be-3fecf9fea2e1	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Fiverr	freelance	t	2026-05-27 20:46:36.348948
80939afa-5346-4b10-8d13-95842b2e7405	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Upwork	freelance	t	2026-05-27 20:46:36.348948
57638022-6223-4a62-bfbd-d1aa167eae50	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Stripe	payment_processor	t	2026-05-27 20:46:36.348948
81564828-5102-443c-a1d4-891c3688b279	ee98c289-f08b-48c6-b1f6-d8623d6059e5	PayPal	payment_processor	t	2026-05-27 20:46:36.348948
83ecbf6b-aafe-43a4-9014-fc3cc65c9859	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Cash App	payment_processor	t	2026-05-27 20:46:36.348948
ef7f0d5e-044b-47a3-8b49-ae628e78f553	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Venmo	payment_processor	t	2026-05-27 20:46:36.348948
\.


--
-- Data for Name: mileage_logs; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.mileage_logs (mileage_log_id, user_id, vehicle_id, trip_date, start_location, end_location, miles_driven, purpose, created_at) FROM stdin;
7a5feef5-aabc-4ab2-844e-6f7001cad91a	ee98c289-f08b-48c6-b1f6-d8623d6059e5	b94445bc-146c-45c6-ae1d-e627d9751124	2026-05-29	Home	Downtown	18.50	Uber Eats Delivery	2026-05-29 16:41:55.501845
5f7b8863-868e-4186-b6b1-88ff1d70be5d	ee98c289-f08b-48c6-b1f6-d8623d6059e5	b94445bc-146c-45c6-ae1d-e627d9751124	2026-05-30	Home	Downtown	18.50	Uber Eats Delivery	2026-05-30 10:44:24.051109
\.


--
-- Data for Name: organizations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.organizations (organization_id, organization_name, created_at) FROM stdin;
\.


--
-- Data for Name: password_reset_tokens; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.password_reset_tokens (password_reset_token_id, user_id, token_hash, expires_at, used, created_at) FROM stdin;
\.


--
-- Data for Name: receipts; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.receipts (receipt_id, transaction_id, file_path, extracted_text, uploaded_at, ocr_status, merchant_name, receipt_amount, receipt_date, extraction_confidence, matched_transaction_id, match_confidence, auto_created_transaction, user_id) FROM stdin;
bff8eea4-e04f-42f7-81da-5b779a1dcdf1	d7526e3a-2a91-4e72-8a0e-8b3305fb98e1	uploads/receipts\\6116d2af-dae9-4f41-95e0-1a04fa708f6c.png	=GIVE ano GG\n\n— GAS STATION —\n\nGive and Go Gas Station\n1234 Highway 17 North\nAnywhere, USA 12345\n\n(555) 555-0170\n\nDate: 05/20/2024 08:41 AM\nReceipt #: 642517\nPump: 04\n\nTransaction ID: 9876543210\nPayment Method: Visa\nCard #: eK 1234\nAuth #: 04562B\n\nDescription Qty Price\n\nUnleaded Regular 12.345 $3.299\nPrice/Gallon $3.299\n\nSubtotal:\nTax (7.00%):\n\nThank you for choosing\nGive and Go Gas Station!\n\nDrive safe. See you next time!\n\nVisit us at www.giveandgogas.com\n	2026-06-01 21:06:14.249972	Completed	=GIVE ano GG	12.34	2024-05-20	100.00	\N	\N	f	\N
11666890-d24a-4a77-9279-ef28adc63045	\N	uploads/receipts\\93ce3ed7-de36-4cca-87c7-024fd31e1f29.jpg	—~\nRideSwift\n\nEarnings Statement\nWeek of May 6 ~ May 12, 2024\n\nEARNINGS SUMMARY\n\nPassenger Payments $523.46\nPromotions $35.00\nOther $0.00\n\nTotal Earnings $558.46\n\nDEDUCTIONS\n\nService Fee -$111.69\nPayment Processing Fee $15.42\nOther Deductions -$2.00\n\nTotal Deductions $129.11\n\nNET PAY $429.35\n\nPayout Method: Direct Deposit\nPayout Date: May 14, 2024\n\nRideSwift, Inc\n1234 Mobility Way, Austin, TX 78701\n\n	2026-06-04 13:49:41.458455	Completed	—~	429.35	2024-05-12	100.00	\N	\N	f	\N
ea0fac0c-6fc9-4131-a7ac-8e6e543e8afe	c36ddc79-6c18-47e4-b27b-a56781411a2c	uploads/receipts\\ab1350d0-8763-42c5-9b27-cddface87879.PNG	WAVY\nWIRELESS\n\nOFFICIAL PAYMENT RECEIPT\n\nDate: OCT 26, 2023 Time: 11:15 AM\nTransaction ID; WW987654321\nCustomer Name: ALEX JOHNSON\nAccount Number: 445-332-110\n\nPayment Receiver\n\nNew Charges:\nStandard Plan:\nData Add-on (5GB):\nTaxes & Fees:\n\nTotal Amount Due:\n\nAMOUNT PAID: $85.50\nMETHOD: CREDIT CARD (VISA ****1234)\nStatus: PAID IN FULL\n\nThank you for riding the wave with us!\n\n	2026-06-02 09:04:17.612817	Completed	WAVY	85.50	2023-10-26	100.00	c1432eb3-340f-4bc9-92f4-1b281fbb312f	100.00	f	\N
94cc9cd3-018b-4b40-9a8d-915ae7fd09ed	074b067f-f089-49f3-86de-242680fdf0f6	uploads/receipts\\9bd55f31-b310-4c9f-a631-b6350fc02a4b.jpg	\N	2026-06-04 13:34:46.699309	Pending	\N	\N	\N	\N	\N	\N	f	\N
9e5967cd-2cb6-47de-af28-c2482e45624e	\N	uploads/receipts\\9549cf5d-ad35-4d22-b92a-e0b1a277049e.jpg	GoMove\n\nThanks for riding with GoMove!\n\nTrip Receipt\nMay 11, 2024, 2:37 PM\n\nDriver: Jamie T.\nTrip ID: GM-47382910\n\nBase Fare $5.\nDistance (5.3 mi) $6.\nTime (12 min) $2.\nBooking Fee $1.\n\nTotal $15.\nMastercard +++ 5555 $15.\nGoMove Technologies\n\n500 Innovation Blvd\nDenver, CO 80202\n\n	2026-06-04 14:03:13.33434	Completed	GoMove	\N	2024-05-11	60.00	\N	\N	f	\N
\.


--
-- Data for Name: refresh_tokens; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.refresh_tokens (refresh_token_id, user_id, token_hash, expires_at, revoked, created_at) FROM stdin;
\.


--
-- Data for Name: subscriptions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.subscriptions (subscription_id, user_id, subscription_plan, status, renewal_date, created_at) FROM stdin;
\.


--
-- Data for Name: tax_estimates; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.tax_estimates (estimate_id, user_id, tax_year, estimated_income, estimated_deductions, estimated_tax_owed, self_employment_tax, created_at) FROM stdin;
\.


--
-- Data for Name: transactions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.transactions (transaction_id, user_id, transaction_date, merchant_name, description, amount, transaction_type, category_id, income_source_id, is_business, confidence_score, ai_categorized, created_at) FROM stdin;
ddc2cbf2-b157-4bfe-8e73-707630efb324	ee98c289-f08b-48c6-b1f6-d8623d6059e5	2026-05-28	Uber Eats	Weekly payout	623.14	income	\N	\N	t	\N	f	2026-05-28 12:52:18.760204
5eaf326d-57a7-45c0-8689-218b85617169	466642b1-097f-496c-a67d-8cad97197bb4	2026-05-29	Uber Eats	Weekly payout	623.14	income	17	\N	t	\N	f	2026-05-29 17:51:20.787053
c36ddc79-6c18-47e4-b27b-a56781411a2c	ee98c289-f08b-48c6-b1f6-d8623d6059e5	2026-05-28	Shell Gas Station	Fuel purchase	45.87	expense	3	\N	t	\N	t	2026-05-28 12:52:00.43695
3facb1b7-faf7-4647-a041-0debb55d5fe9	466642b1-097f-496c-a67d-8cad97197bb4	2026-05-29	McDonald's	Business meal	18.42	expense	7	\N	t	\N	t	2026-05-29 17:51:20.787053
79220421-2a10-4e30-bd05-c7d2de06d79b	ee98c289-f08b-48c6-b1f6-d8623d6059e5	2026-05-30	Wawa	Fuel purchase	52.25	expense	3	\N	t	\N	t	2026-05-30 10:26:47.172681
d7526e3a-2a91-4e72-8a0e-8b3305fb98e1	466642b1-097f-496c-a67d-8cad97197bb4	2026-05-29	Shell Gas Station	Fuel purchase	45.87	expense	3	\N	t	\N	t	2026-05-29 17:51:20.787053
f0670eeb-afce-4b80-ac42-13a97564509d	ee98c289-f08b-48c6-b1f6-d8623d6059e5	2026-06-01	Microsoft Azure	Internet Provider	41.55	expense	9	\N	t	\N	t	2026-06-01 19:26:06.95531
074b067f-f089-49f3-86de-242680fdf0f6	ee98c289-f08b-48c6-b1f6-d8623d6059e5	2026-06-01	Verizon	Bill Payment	34.32	expense	5	\N	t	\N	t	2026-06-01 19:25:08.242222
75e085e0-a3d7-4101-9de0-9046cac4d2a7	ee98c289-f08b-48c6-b1f6-d8623d6059e5	2026-06-01	Shell Gas Station	Fuel Purchase	34.00	expense	3	\N	t	\N	t	2026-06-01 19:24:09.86465
6050272b-d6f2-4e0c-b120-a1094aaa923d	ee98c289-f08b-48c6-b1f6-d8623d6059e5	2026-06-01	Shell Gas Station	Fuel purchase	45.00	expense	3	\N	t	\N	t	2026-06-01 19:48:35.692109
c1432eb3-340f-4bc9-92f4-1b281fbb312f	ee98c289-f08b-48c6-b1f6-d8623d6059e5	2023-10-26	Wavy Wireless	Cell Phone bill	85.50	expense	5	\N	t	\N	t	2026-06-02 09:01:36.643688
\.


--
-- Data for Name: user_organizations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.user_organizations (user_organization_id, user_id, organization_id, role_name, created_at) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.users (user_id, first_name, last_name, email, password_hash, phone_number, created_at, updated_at, is_active, email_verified) FROM stdin;
ee98c289-f08b-48c6-b1f6-d8623d6059e5	Test	User	test@example.com	temporary_hash_for_dev_only	\N	2026-05-27 20:44:44.09047	2026-05-27 20:44:44.09047	t	f
466642b1-097f-496c-a67d-8cad97197bb4	Royal	Royal	royal@example.com	$2b$12$eN.O8LeU4H1ut5zb8Td2We/ScMzZH/dzAHS0dRASZ.EmZ/zPEtjAW	\N	2026-05-29 17:17:46.770971	2026-05-29 17:17:46.770971	t	f
\.


--
-- Data for Name: vehicles; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.vehicles (vehicle_id, user_id, make, model, vehicle_year, created_at) FROM stdin;
b94445bc-146c-45c6-ae1d-e627d9751124	ee98c289-f08b-48c6-b1f6-d8623d6059e5	Toyota	Camry	2018	2026-05-27 20:46:51.570682
\.


--
-- Name: expense_categories_category_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.expense_categories_category_id_seq', 17, true);


--
-- Name: ai_categorization_log ai_categorization_log_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_categorization_log
    ADD CONSTRAINT ai_categorization_log_pkey PRIMARY KEY (log_id);


--
-- Name: ai_recommendations ai_recommendations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_recommendations
    ADD CONSTRAINT ai_recommendations_pkey PRIMARY KEY (recommendation_id);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (audit_log_id);


--
-- Name: email_verification_tokens email_verification_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_verification_tokens
    ADD CONSTRAINT email_verification_tokens_pkey PRIMARY KEY (email_verification_token_id);


--
-- Name: expense_categories expense_categories_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expense_categories
    ADD CONSTRAINT expense_categories_pkey PRIMARY KEY (category_id);


--
-- Name: income_sources income_sources_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_sources
    ADD CONSTRAINT income_sources_pkey PRIMARY KEY (income_source_id);


--
-- Name: mileage_logs mileage_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mileage_logs
    ADD CONSTRAINT mileage_logs_pkey PRIMARY KEY (mileage_log_id);


--
-- Name: organizations organizations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.organizations
    ADD CONSTRAINT organizations_pkey PRIMARY KEY (organization_id);


--
-- Name: password_reset_tokens password_reset_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.password_reset_tokens
    ADD CONSTRAINT password_reset_tokens_pkey PRIMARY KEY (password_reset_token_id);


--
-- Name: receipts receipts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.receipts
    ADD CONSTRAINT receipts_pkey PRIMARY KEY (receipt_id);


--
-- Name: refresh_tokens refresh_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_pkey PRIMARY KEY (refresh_token_id);


--
-- Name: subscriptions subscriptions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.subscriptions
    ADD CONSTRAINT subscriptions_pkey PRIMARY KEY (subscription_id);


--
-- Name: tax_estimates tax_estimates_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tax_estimates
    ADD CONSTRAINT tax_estimates_pkey PRIMARY KEY (estimate_id);


--
-- Name: transactions transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_pkey PRIMARY KEY (transaction_id);


--
-- Name: user_organizations user_organizations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_organizations
    ADD CONSTRAINT user_organizations_pkey PRIMARY KEY (user_organization_id);


--
-- Name: users users_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (user_id);


--
-- Name: vehicles vehicles_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.vehicles
    ADD CONSTRAINT vehicles_pkey PRIMARY KEY (vehicle_id);


--
-- Name: idx_ai_recommendations_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_ai_recommendations_user ON public.ai_recommendations USING btree (user_id);


--
-- Name: idx_audit_logs_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_audit_logs_created_at ON public.audit_logs USING btree (created_at);


--
-- Name: idx_audit_logs_event_type; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_audit_logs_event_type ON public.audit_logs USING btree (event_type);


--
-- Name: idx_audit_logs_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_audit_logs_user_id ON public.audit_logs USING btree (user_id);


--
-- Name: idx_email_verification_tokens_token_hash; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_email_verification_tokens_token_hash ON public.email_verification_tokens USING btree (token_hash);


--
-- Name: idx_mileage_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_mileage_user ON public.mileage_logs USING btree (user_id);


--
-- Name: idx_password_reset_tokens_token_hash; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_password_reset_tokens_token_hash ON public.password_reset_tokens USING btree (token_hash);


--
-- Name: idx_refresh_tokens_token_hash; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_refresh_tokens_token_hash ON public.refresh_tokens USING btree (token_hash);


--
-- Name: idx_refresh_tokens_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_refresh_tokens_user_id ON public.refresh_tokens USING btree (user_id);


--
-- Name: idx_transactions_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_transactions_date ON public.transactions USING btree (transaction_date);


--
-- Name: idx_transactions_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_transactions_user ON public.transactions USING btree (user_id);


--
-- Name: ai_recommendations ai_recommendations_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_recommendations
    ADD CONSTRAINT ai_recommendations_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: audit_logs audit_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE SET NULL;


--
-- Name: email_verification_tokens email_verification_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_verification_tokens
    ADD CONSTRAINT email_verification_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: income_sources income_sources_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.income_sources
    ADD CONSTRAINT income_sources_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: mileage_logs mileage_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mileage_logs
    ADD CONSTRAINT mileage_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: mileage_logs mileage_logs_vehicle_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mileage_logs
    ADD CONSTRAINT mileage_logs_vehicle_id_fkey FOREIGN KEY (vehicle_id) REFERENCES public.vehicles(vehicle_id);


--
-- Name: password_reset_tokens password_reset_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.password_reset_tokens
    ADD CONSTRAINT password_reset_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: receipts receipts_transaction_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.receipts
    ADD CONSTRAINT receipts_transaction_id_fkey FOREIGN KEY (transaction_id) REFERENCES public.transactions(transaction_id);


--
-- Name: receipts receipts_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.receipts
    ADD CONSTRAINT receipts_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: refresh_tokens refresh_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: subscriptions subscriptions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.subscriptions
    ADD CONSTRAINT subscriptions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: tax_estimates tax_estimates_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tax_estimates
    ADD CONSTRAINT tax_estimates_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: transactions transactions_category_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_category_id_fkey FOREIGN KEY (category_id) REFERENCES public.expense_categories(category_id);


--
-- Name: transactions transactions_income_source_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_income_source_id_fkey FOREIGN KEY (income_source_id) REFERENCES public.income_sources(income_source_id);


--
-- Name: transactions transactions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: user_organizations user_organizations_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_organizations
    ADD CONSTRAINT user_organizations_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(organization_id);


--
-- Name: user_organizations user_organizations_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_organizations
    ADD CONSTRAINT user_organizations_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: vehicles vehicles_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.vehicles
    ADD CONSTRAINT vehicles_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- PostgreSQL database dump complete
--

\unrestrict V3RaxIUnJXFNEl1cwKKM0cfyrp6dZZyxbVcwAZ6apOlpCmQEaYEyrvadoH0E6YW

