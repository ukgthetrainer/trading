# ⚜️ GoldVault — Digital Gold & Silver Trading App

A full-stack mobile trading application (JAR-like) for buying and selling digital gold and silver, powered by AI market intelligence.

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    GoldVault Full Stack                         │
├──────────────┬──────────────┬──────────────┬───────────────────┤
│   FRONTEND   │  AI MIDDLEWARE│   BACKEND    │     DATABASE      │
│              │              │              │                   │
│  Angular 17  │   Python 3.12│  Spring Boot │   PostgreSQL 16   │
│  TypeScript  │   FastAPI    │  Java 21     │   + pgVector      │
│  SCSS        │   LangChain  │  Spring Sec  │   pgAdmin 4       │
│  PWA/Android │   Claude API │  JPA/Hibernate│  Redis Cache     │
│  Port: 80    │  Port: 8001  │  Port: 8080  │   Port: 5432      │
└──────────────┴──────────────┴──────────────┴───────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+
- Java 21
- Python 3.12+

### 1. Clone & Configure
```bash
git clone <repo>
cd goldsilver-app
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start Full Stack
```bash
docker-compose up -d
```

| Service     | URL                       |
|-------------|---------------------------|
| App (UI)    | http://localhost          |
| Backend API | http://localhost:8080     |
| AI Middleware | http://localhost:8001   |
| pgAdmin 4   | http://localhost:5050     |
| Swagger UI  | http://localhost:8080/swagger-ui |

---

## 📱 Frontend — Angular

**Location:** `./frontend`

```
src/app/
├── modules/
│   ├── dashboard/        # Home screen with live prices
│   ├── trade/            # Buy/Sell gold & silver
│   ├── portfolio/        # Holdings & P&L
│   ├── ai-advisor/       # LLM-powered chat & insights
│   ├── transactions/     # Trade history
│   └── auth/             # Login, OTP, KYC
├── core/
│   ├── services/         # API services
│   ├── guards/           # Route protection
│   └── interceptors/     # Auth, error, loading
└── shared/               # Components, pipes, directives
```

**Run locally:**
```bash
cd frontend
npm install
ng serve
```

---

## 🤖 AI Middleware — Python + FastAPI

**Location:** `./middleware`

**Key capabilities:**
- **Daily Insights** — LLM-generated market commentary
- **RAG Pipeline** — pgvector-backed retrieval of market news
- **AI Chat** — Conversational advisor using Claude/GPT
- **Price Prediction** — LLM analysis of historical trends
- **Sentiment Analysis** — News sentiment for gold & silver

**Run locally:**
```bash
cd middleware
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

**API Docs:** http://localhost:8001/docs

---

## ☕ Backend — Java Spring Boot

**Location:** `./backend`

**Key modules:**
- **Trade Engine** — Atomic buy/sell with vault integration
- **Wallet Service** — INR wallet with debit/credit
- **Portfolio** — Real-time holdings & P&L
- **Price Feed** — MCX/SafeGold live price ingestion
- **KYC** — PAN + Aadhaar verification flow
- **Notifications** — FCM push notifications
- **Audit** — Complete transaction audit trail

**Run locally:**
```bash
cd backend
mvn spring-boot:run
```

**Swagger UI:** http://localhost:8080/swagger-ui

---

## 🗄️ Database — PostgreSQL + pgVector

**Tables:**
| Table | Purpose |
|-------|---------|
| `users` | User accounts & KYC status |
| `wallets` | INR wallet balances |
| `wallet_transactions` | Wallet credits/debits |
| `trades` | All buy/sell records |
| `portfolios` | Gold/silver holdings |
| `price_history` | Historical price data |
| `market_embeddings` | pgVector AI embeddings |
| `kyc_documents` | KYC verification docs |
| `notifications` | Push notification log |
| `audit_logs` | Security audit trail |

**pgAdmin 4:** http://localhost:5050  
Login: `admin@goldsilver.com` / password from `.env`

---

## 💰 Trading Features

| Feature | Description |
|---------|-------------|
| **Buy by Amount** | Enter ₹100–₹2,00,000 and get equivalent grams |
| **Buy by Grams** | Enter exact grams to purchase |
| **Sell** | Sell holdings at live price |
| **Live Prices** | Real-time MCX-linked prices (5-second refresh) |
| **GST Calculation** | Automatic 3% GST on all trades |
| **Price Lock** | 30-second price lock for trade confirmation |
| **Vault Storage** | Physical gold/silver stored in insured vaults |
| **Redemption** | Request physical delivery of metal |
| **Gift** | Gift gold/silver to others |

---

## 🔒 Security

- JWT access tokens (24h) + refresh tokens (7 days)
- KYC mandatory before trading (PAN + Aadhaar)
- Daily trading limits (₹2,00,000)
- 2FA support
- Complete audit logging
- Rate limiting on AI endpoints

---

## 🧪 Environment Variables

```env
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=goldsilver_db
DB_USER=postgres
DB_PASSWORD=SecurePassword

# JWT
JWT_SECRET=your-256-bit-secret

# AI
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Payments
RAZORPAY_KEY_ID=rzp_live_...
RAZORPAY_KEY_SECRET=...

# Vault Partner
VAULT_API_KEY=...

# Price Feed
PRICE_API_KEY=...
```

---

## 📊 Tech Stack Summary

| Layer | Technology |
|-------|-----------|
| Mobile/Web UI | Angular 17, TypeScript, SCSS |
| State Management | NgRx / RxJS |
| HTTP Client | Angular HttpClient |
| AI Middleware | Python 3.12, FastAPI, LangChain |
| LLM | Claude (Anthropic), GPT-4o (OpenAI) |
| Vector DB | pgvector (PostgreSQL extension) |
| Backend | Java 21, Spring Boot 3.3, Spring Security |
| ORM | JPA/Hibernate, Flyway migrations |
| Cache | Redis (Spring Cache) |
| Database | PostgreSQL 16 with pgvector |
| DB GUI | pgAdmin 4 |
| Payments | Razorpay |
| Push Notifications | Firebase FCM |
| Containerization | Docker, Docker Compose |
| Reverse Proxy | Nginx |

---

*Built for digital gold & silver trading — similar to Jar, SafeGold, Augmont platforms.*
