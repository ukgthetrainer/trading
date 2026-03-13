-- GoldSilver Trading App - Initial Database Schema
-- Migration: V1__initial_schema.sql

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector"; -- pgvector for AI embeddings

-- =============================================
-- USERS TABLE
-- =============================================
CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    first_name          VARCHAR(100) NOT NULL,
    last_name           VARCHAR(100) NOT NULL,
    email               VARCHAR(255) NOT NULL UNIQUE,
    phone_number        VARCHAR(15) NOT NULL UNIQUE,
    password_hash       TEXT NOT NULL,
    pan_number          VARCHAR(10) UNIQUE,
    aadhaar_number      VARCHAR(12),
    kyc_status          VARCHAR(20) NOT NULL DEFAULT 'PENDING'
                            CHECK (kyc_status IN ('PENDING', 'IN_REVIEW', 'VERIFIED', 'REJECTED')),
    date_of_birth       DATE,
    role                VARCHAR(20) NOT NULL DEFAULT 'USER'
                            CHECK (role IN ('USER', 'ADMIN', 'SUPPORT')),
    is_active           BOOLEAN NOT NULL DEFAULT true,
    is_email_verified   BOOLEAN NOT NULL DEFAULT false,
    is_phone_verified   BOOLEAN NOT NULL DEFAULT false,
    two_factor_enabled  BOOLEAN NOT NULL DEFAULT false,
    profile_image_url   VARCHAR(500),
    referral_code       VARCHAR(20) UNIQUE,
    referred_by         VARCHAR(20),
    daily_buy_limit     DECIMAL(15,2) DEFAULT 200000.00,
    daily_sell_limit    DECIMAL(15,2) DEFAULT 200000.00,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_login_at       TIMESTAMPTZ
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_phone ON users(phone_number);
CREATE INDEX idx_users_pan ON users(pan_number) WHERE pan_number IS NOT NULL;
CREATE INDEX idx_users_kyc_status ON users(kyc_status);

-- =============================================
-- WALLETS TABLE
-- =============================================
CREATE TABLE wallets (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    available_balance   DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    locked_balance      DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    total_credited      DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    total_debited       DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    currency            VARCHAR(3) NOT NULL DEFAULT 'INR',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT wallet_available_balance_non_negative CHECK (available_balance >= 0),
    CONSTRAINT wallet_locked_balance_non_negative CHECK (locked_balance >= 0)
);

-- =============================================
-- WALLET TRANSACTIONS TABLE
-- =============================================
CREATE TABLE wallet_transactions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    wallet_id           UUID NOT NULL REFERENCES wallets(id),
    user_id             UUID NOT NULL REFERENCES users(id),
    transaction_type    VARCHAR(20) NOT NULL CHECK (transaction_type IN ('CREDIT', 'DEBIT')),
    amount              DECIMAL(15,2) NOT NULL,
    balance_before      DECIMAL(15,2) NOT NULL,
    balance_after       DECIMAL(15,2) NOT NULL,
    reference_id        VARCHAR(100),
    description         VARCHAR(500),
    payment_method      VARCHAR(50),
    payment_gateway_id  VARCHAR(100),
    status              VARCHAR(20) NOT NULL DEFAULT 'SUCCESS',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_wallet_txn_user_id ON wallet_transactions(user_id);
CREATE INDEX idx_wallet_txn_created_at ON wallet_transactions(created_at DESC);

-- =============================================
-- TRADES TABLE
-- =============================================
CREATE TABLE trades (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    metal_type          VARCHAR(10) NOT NULL CHECK (metal_type IN ('GOLD', 'SILVER')),
    trade_type          VARCHAR(10) NOT NULL CHECK (trade_type IN ('BUY', 'SELL')),
    quantity_grams      DECIMAL(15,6) NOT NULL,
    price_per_gram      DECIMAL(15,4) NOT NULL,
    metal_value         DECIMAL(15,2) NOT NULL,
    gst_amount          DECIMAL(15,2) NOT NULL,
    total_amount        DECIMAL(15,2) NOT NULL,
    status              VARCHAR(20) NOT NULL DEFAULT 'PENDING'
                            CHECK (status IN ('PENDING','PROCESSING','SUCCESS','FAILED','CANCELLED','REFUNDED')),
    vault_receipt_id    VARCHAR(100),
    payment_reference   VARCHAR(100),
    failure_reason      VARCHAR(500),
    ip_address          VARCHAR(50),
    device_id           VARCHAR(100),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at        TIMESTAMPTZ,
    CONSTRAINT trade_quantity_positive CHECK (quantity_grams > 0),
    CONSTRAINT trade_price_positive CHECK (price_per_gram > 0),
    CONSTRAINT trade_amount_positive CHECK (total_amount > 0)
);

CREATE INDEX idx_trades_user_id ON trades(user_id);
CREATE INDEX idx_trades_metal_type ON trades(metal_type);
CREATE INDEX idx_trades_trade_type ON trades(trade_type);
CREATE INDEX idx_trades_status ON trades(status);
CREATE INDEX idx_trades_created_at ON trades(created_at DESC);
CREATE INDEX idx_trades_user_metal ON trades(user_id, metal_type);

-- =============================================
-- PORTFOLIO TABLE
-- =============================================
CREATE TABLE portfolios (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    metal_type          VARCHAR(10) NOT NULL CHECK (metal_type IN ('GOLD', 'SILVER')),
    total_grams         DECIMAL(15,6) NOT NULL DEFAULT 0,
    total_invested      DECIMAL(15,2) NOT NULL DEFAULT 0,
    avg_buy_price       DECIMAL(15,4) NOT NULL DEFAULT 0,
    vault_account_id    VARCHAR(100),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, metal_type),
    CONSTRAINT portfolio_grams_non_negative CHECK (total_grams >= 0),
    CONSTRAINT portfolio_invested_non_negative CHECK (total_invested >= 0)
);

CREATE INDEX idx_portfolio_user_id ON portfolios(user_id);

-- =============================================
-- PRICE HISTORY TABLE
-- =============================================
CREATE TABLE price_history (
    id                  BIGSERIAL PRIMARY KEY,
    metal_type          VARCHAR(10) NOT NULL CHECK (metal_type IN ('GOLD', 'SILVER')),
    price               DECIMAL(15,4) NOT NULL,
    open_price          DECIMAL(15,4),
    high_price          DECIMAL(15,4),
    low_price           DECIMAL(15,4),
    close_price         DECIMAL(15,4),
    volume              DECIMAL(20,4),
    source              VARCHAR(50),
    recorded_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_price_history_metal ON price_history(metal_type);
CREATE INDEX idx_price_history_recorded_at ON price_history(recorded_at DESC);
CREATE INDEX idx_price_history_metal_time ON price_history(metal_type, recorded_at DESC);

-- =============================================
-- MARKET INTELLIGENCE EMBEDDINGS (pgvector)
-- =============================================
CREATE TABLE market_embeddings (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content             TEXT NOT NULL,
    embedding           vector(1536),     -- OpenAI text-embedding-3-small
    metal_type          VARCHAR(10),
    source              VARCHAR(100),
    category            VARCHAR(50),      -- news, report, analysis, price_data
    sentiment           VARCHAR(20),
    metadata            JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at          TIMESTAMPTZ
);

CREATE INDEX idx_embeddings_vector ON market_embeddings USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);
CREATE INDEX idx_embeddings_metal_type ON market_embeddings(metal_type);
CREATE INDEX idx_embeddings_category ON market_embeddings(category);
CREATE INDEX idx_embeddings_created_at ON market_embeddings(created_at DESC);

-- =============================================
-- KYC DOCUMENTS TABLE
-- =============================================
CREATE TABLE kyc_documents (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    document_type       VARCHAR(30) NOT NULL, -- PAN, AADHAAR, PASSPORT
    document_number     VARCHAR(30),
    front_image_url     VARCHAR(500),
    back_image_url      VARCHAR(500),
    selfie_url          VARCHAR(500),
    verification_status VARCHAR(20) DEFAULT 'PENDING',
    verified_at         TIMESTAMPTZ,
    rejection_reason    VARCHAR(500),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================
-- NOTIFICATIONS TABLE
-- =============================================
CREATE TABLE notifications (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    title               VARCHAR(200) NOT NULL,
    body                TEXT NOT NULL,
    type                VARCHAR(50) NOT NULL,
    is_read             BOOLEAN DEFAULT false,
    data                JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_notifications_user_id ON notifications(user_id);
CREATE INDEX idx_notifications_is_read ON notifications(user_id, is_read);

-- =============================================
-- AUDIT LOGS TABLE
-- =============================================
CREATE TABLE audit_logs (
    id                  BIGSERIAL PRIMARY KEY,
    user_id             UUID REFERENCES users(id),
    action              VARCHAR(100) NOT NULL,
    resource_type       VARCHAR(50),
    resource_id         VARCHAR(100),
    old_value           JSONB,
    new_value           JSONB,
    ip_address          VARCHAR(50),
    user_agent          VARCHAR(500),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_action ON audit_logs(action);
CREATE INDEX idx_audit_created_at ON audit_logs(created_at DESC);

-- =============================================
-- AUTO-UPDATE TIMESTAMP FUNCTION
-- =============================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply triggers to all tables with updated_at
CREATE TRIGGER trg_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_wallets_updated_at BEFORE UPDATE ON wallets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_trades_updated_at BEFORE UPDATE ON trades
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_portfolios_updated_at BEFORE UPDATE ON portfolios
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
