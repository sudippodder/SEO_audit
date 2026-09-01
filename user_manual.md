# 📘 AI SEO & GEO Readiness Audit Tool — User Manual

---

## 📑 Table of Contents

1. [Introduction & Overview](#1-introduction--overview)
2. [System Architecture & Technology Stack](#2-system-architecture--technology-stack)
3. [Installation & Setup](#3-installation--setup)
4. [User Roles & Authentication](#4-user-roles--authentication)
5. [How to Run a Website Audit](#5-how-to-run-a-website-audit)
6. [Understanding the Audit Report & Scoring](#6-understanding-the-audit-report--scoring)
7. [External Profile & Knowledge Graph Validation](#7-external-profile--knowledge-graph-validation)
8. [AI Support & Lead Capture Assistant](#8-ai-support--lead-capture-assistant)
9. [Exporting Reports (PDF & CSV)](#9-exporting-reports-pdf--csv)
10. [REST API Service](#10-rest-api-service)
11. [Troubleshooting & Common Fixes](#11-troubleshooting--common-fixes)

---

## 1. Introduction & Overview

The **AI SEO & GEO Readiness Audit Tool** is an enterprise-grade web application engineered to evaluate how visible, authoritative, and citation-ready any website is across both **Traditional Search Engines (Google, Bing)** and modern **Generative AI Engines** including:

- **ChatGPT** (OpenAI / GPTBot)
- **Perplexity AI** (PerplexityBot)
- **Google AI Overviews & Gemini** (Google-Extended)
- **Claude** (Anthropic / ClaudeBot)

### Traditional SEO vs. Generative Engine Optimization (GEO)

| Feature | Traditional SEO | Generative Engine Optimization (GEO) |
| :--- | :--- | :--- |
| **Primary Goal** | Rank #1–10 on 10 blue search links (SERPs) | Be cited and recommended in AI-synthesized direct answers |
| **Crawl Requirements** | `Googlebot`, `Bingbot` permissions | Explicit permission for `GPTBot`, `ClaudeBot`, `PerplexityBot` |
| **Machine Readability** | Standard HTML / Meta tags | Structured `/llms.txt`, JSON-LD Schemas (`Organization`, `FAQPage`, `Product`) |
| **Authority Signals** | Backlink volume and anchor texts | Verified third-party Knowledge Graphs (G2, Clutch, Trustpilot, Wikidata) |
| **Content Structure** | Keyword density and long-form articles | Direct factual answers, extractable summary tables, high entity density |

---

## 2. System Architecture & Technology Stack

The tool is built with a modular, scalable Python architecture:

```text
seo_audit/
├── app.py                    ← Streamlit Web Frontend & Page Routing
├── api.py                    ← FastAPI / Flask REST API Service
├── cms_pages.py              ← Branded Landing & Educational Resource CMS Pages
├── requirements.txt          ← Python Dependencies
├── seo_audits.db             ← Local SQLite Database
├── core/
│   ├── audit_engine.py       ← Master orchestrator running all diagnostic checks
│   ├── ai_support.py         ← Floating AI Support Chatbot & Lead Capture
│   ├── ai_tester.py          ← Live OpenAI simulated brand citation tester
│   ├── site_crawler.py       ← Multi-page crawler (~10 key pages) & link extractor
│   ├── fetcher.py            ← HTTP client with bot-emulation headers & BeautifulSoup
│   ├── external_validator.py ← Live validator for 9 authority platforms (G2, Trustpilot, etc.)
│   ├── checks.py             ← 40+ granular technical & content SEO evaluations
│   ├── geo_scorer.py         ← Generative Engine Optimization score aggregator
│   └── playwright_validator.py← Headless browser rendering for SPAs (React/Vue/Angular)
└── utils/
    ├── storage.py            ← SQLite persistence (audits, users, chat leads)
    ├── auth.py               ← Bcrypt password hashing & session management
    └── pdf_export.py         ← Branded executive PDF generator (FPDF2)
```

---

## 3. Installation & Setup

### Prerequisites
- **Python 3.10+** installed on Windows, macOS, or Linux.
- **Git** installed.

### Step 1: Clone and Navigate
```bash
git clone https://github.com/your-repo/seo_audit.git
cd seo_audit
```

### Step 2: Create Virtual Environment
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### Step 4: Environment Variables (`.env`)
Create a `.env` file in the project root:
```env
OPENAI_API_KEY=sk-your-openai-key-here   # Optional: For Live AI Citation Testing
AUTH_SECRET_KEY=your-secure-session-key
DB_PATH=seo_audits.db
PORT=8501
```

### Step 5: Launch Application
```bash
streamlit run app.py
```
Open your browser at `http://localhost:8501`.

---

## 4. User Roles & Authentication

The platform supports three access tiers:

```mermaid
graph TD
    A[Visitor / Public] -->|Free Gated Audit| B(Preview Report with Score Teaser)
    B -->|Click Full Report| C[Login / Register Page]
    C -->|Authenticated| D[User Dashboard]
    D -->|Run Full Audits| E[Full Report & PDF Export]
    D -->|Admin Role| F[Admin Dashboard: Users & Chat Leads]
```

1. **Public Visitor:**
   - Can run a **Free AI SEO Audit** from the landing page.
   - Receives a **Preview Report** with the high-level score and top critical issues.
   - Prompted to register/login to unlock the complete 30+ check breakdown and PDF export.

2. **Registered User (`user`):**
   - Unlimited full-site audits with live progress feedback.
   - Comprehensive issue diagnostics with exact code snippets.
   - Instant PDF report downloads and historical audit archives.

3. **Administrator (`admin`):**
   - Access to **Admin Dashboard**.
   - Manage user accounts (promote to admin, delete users).
   - View all **Captured AI Chat Leads** (Name, Email, Contact Address, Timestamp).
   - Export global audit leads to CSV.

> [!NOTE]
> Default Admin credentials seeded on first launch:
> - **Email:** `admin@admin.com`
> - **Password:** `admin123` *(Change this immediately in Profile / Settings)*

---

## 5. How to Run a Website Audit

1. **Navigate to the Dashboard / Home Page:** Enter the target URL in the **Website URL** input field (e.g., `https://example.com`).
2. **Provide Email:** Enter your email address to link and archive the report.
3. **Target Keyword (Optional):** Enter the primary keyword to evaluate keyword density, title tags, heading tags, and live ChatGPT recommendations (e.g., `"cloud payroll software"`).
4. **Select Audit Options:**
   - **🌐 Full Site Audit (Recommended):** Crawls ~10 primary pages and scans footer links for external authority verification.
   - **🔗 Broken Links:** Crawls all internal and external links to detect 404 dead ends.
   - **🤖 Live AI Test:** Connects to OpenAI to simulate live prompt queries to test if ChatGPT recommends your brand for your keyword *(Requires OpenAI API key)*.
5. **Click `Run GEO Audit →`:** Watch real-time multi-stage progress (Crawling ➔ Technical Health ➔ Entity Clarity ➔ External Profiles ➔ Score Computation).

---

## 6. Understanding the Audit Report & Scoring

The **GEO Readiness Score** ranges from **0 to 100** and is categorized into 3 health grades:

- 🟢 **80–100 (Excellent):** Highly optimized for generative search; strong entity footprint and crawler permissions.
- 🟡 **55–79 (Fair / Warning):** Moderate visibility with gaps in schema, external authority, or crawler configuration.
- 🔴 **0–54 (Critical):** High risk of AI bot invisibility (WAF block, no `robots.txt` AI allowance, or missing schema).

### The 5 Core Evaluation Modules

```mermaid
pie title Score Weightings
    "AI Crawlability & Permissions" : 25
    "Entity & Structured Schema" : 20
    "External Authority Profiles" : 20
    "Content Quality & Readability" : 20
    "Technical Health & Speed" : 15
```

1. **🤖 AI Crawlability (25%):**
   - AI bot allowances in `robots.txt` (`GPTBot`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`).
   - Presence and syntax of `/llms.txt` and `/llms-full.txt`.
   - Absence of aggressive Web Application Firewall (WAF / 403 Forbidden) blocking AI agents.
2. **🏛️ Entity & Schema Depth (20%):**
   - JSON-LD Structured Data: `Organization`, `WebSite`, `FAQPage`, `Product`, `Article`.
   - Entity clarity without duplicate or contradictory definitions.
3. **⭐ External Authority (20%):**
   - Verification across 9 primary authority directories (Trustpilot, G2, Clutch, Crunchbase, etc.).
4. **✍️ Content Clarity & Readability (20%):**
   - Flesch Reading Ease score, direct 1-sentence definition answers, FAQ structure, table extractability.
5. **⚡ Technical Health (15%):**
   - HTTPS security, Canonical URLs, valid `sitemap.xml`, OpenGraph tags, responsive layout.

### Effort vs. Impact Matrix
Each diagnostic check displays an **Effort badge** (`Quick Win`, `Medium Effort`, `Strategic Project`) and **Impact score** to help prioritize engineering fixes.

---

## 7. External Profile & Knowledge Graph Validation

Generative AI models cross-reference third-party knowledge bases to confirm brand authenticity. The audit checks:

- 🏢 **Reviews & B2B SaaS:** `Trustpilot`, `G2`, `Clutch`
- 💼 **Corporate Identity:** `Crunchbase`, `LinkedIn`, `Google Business Profile`
- 🌐 **Global Knowledge Graph:** `Wikipedia`, `Wikidata`, `YouTube`

The engine validates both link presence on the site and performs live HTTP requests to ensure the profile URLs are active and verified.

---

## 8. AI Support & Lead Capture Assistant

A floating chatbot is available in the bottom-right corner across all pages:

```mermaid
sequenceDiagram
    autonumber
    actor User as Website Visitor
    participant Bot as AI Assistant (Floating Widget)
    participant DB as SQLite DB (chat_leads)

    User->>Bot: Clicks 💬 AI Support
    Bot-->>User: "👋 What is your Name?"
    User->>Bot: "Jane Doe"
    Bot-->>User: "Nice to meet you! What is your Email Address?"
    User->>Bot: "jane@company.com"
    Bot-->>User: "Lastly, what is your Contact Address?"
    User->>Bot: "San Francisco, USA" (or Skip)
    Bot->>DB: save_chat_lead(Jane Doe, jane@company.com, San Francisco)
    Bot-->>User: "✅ Details saved! How can I help you today?"
    User->>Bot: "How do I fix Bot Protection 403 error?"
    Bot-->>User: Returns tailored step-by-step WAF guide
```

### Key Assistant Features:
- **Zero Configuration Fallback:** Uses an offline semantic Knowledge Base if no OpenAI API key is supplied (100% uptime guaranteed).
- **Interactive Assistance:** Explains all 40+ audit checks, `/llms.txt` creation, and Cloudflare WAF whitelisting.
- **Lead Capture:** Automatically saves captured prospect details directly to the `chat_leads` database.

---

## 9. Exporting Reports (PDF & CSV)

### Executive Branded PDF Report
- Click **⬇️ Download PDF Report** after running any audit.
- Generates a PDF containing:
  - Executive scorecards with color-coded grade badges.
  - Category-by-category pass/fail checklists.
  - Priority Action Items with copy-paste code snippets.

### CSV Export for Agencies & Admins
- In the sidebar or Admin Dashboard, click **⬇️ Export CSV** to download a spreadsheet of all historical audit submissions, domain scores, and prospect email leads.

---

## 10. REST API Service

The application includes an API service (`api.py`) for programmatic integrations:

### 1. Execute an Audit
```http
POST /api/audit
Content-Type: application/json

{
  "url": "https://example.com",
  "email": "client@example.com",
  "keyword": "b2b analytics software",
  "full_site": true,
  "check_broken_links": false
}
```

**Response:**
```json
{
  "status": "success",
  "audit_id": 42,
  "url": "https://example.com",
  "overall_score": 84,
  "overall_grade": "Strong",
  "pdf_download_url": "/api/reports/42/pdf"
}
```

### 2. Download Audit PDF
```http
GET /api/reports/42/pdf
```

---

## 11. Troubleshooting & Common Fixes

### 1. "Critical AI Crawlability Issue: Bot Protection Detected (403 Forbidden)"
- **Cause:** Cloudflare, Akamai, or strict server Web Application Firewall (WAF) blocks automated crawlers.
- **Solution:** 
  1. In Cloudflare / Firewall dashboard, add a **WAF Rule** allowing User-Agents: `GPTBot`, `ClaudeBot`, `PerplexityBot`.
  2. Ensure your server firewall allows requests with User-Agents containing `bot`.

### 2. "SPA Crawlability Issue: Only 1 Page Discovered"
- **Cause:** Client-Side Single Page Application (React/Vue/Angular) where `<a href>` links only render via JavaScript.
- **Solution:** 
  1. Implement Server-Side Rendering (SSR) via Next.js or Nuxt.js.
  2. Provide a canonical `sitemap.xml` listing all discoverable page URLs.

### 3. "Windows asyncio ConnectionResetError [WinError 10054]"
- **Cause:** Harmless Windows socket shutdown notification when browser tabs reload.
- **Solution:** Automatically suppressed via the built-in Windows Proactor exception handler in `app.py`.

---

*AI SEO & GEO Readiness Audit Tool — Documentation Version 2.0 (2026)*
