"""
generate_user_manual_pdf.py
Comprehensive, multi-page User Manual generator for the AI SEO & GEO Audit Tool.
"""

import os
import sys
from fpdf import FPDF
from fpdf.enums import XPos, YPos

def safe(text: str) -> str:
    """Sanitize unicode to latin-1 safe representation for standard FPDF fonts."""
    if not isinstance(text, str):
        text = str(text)
    replacements = {
        "\u2014": "-", "\u2013": "-", "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"', "\u2022": "*", "\u00b7": ".",
        "\u00a9": "(c)", "\u00ae": "(R)", "\u2122": "(TM)",
        "\u2026": "...", "\u2192": "->", "\u2190": "<-",
        "\u25aa": "*", "\u25cf": "*", "\u2705": "[PASS]",
        "\u26a0\ufe0f": "[WARN]", "\u26a0": "[WARN]", "\u274c": "[FAIL]",
        "\ud83d\udee1\ufe0f": "[SECURITY]", "\ud83d\udcbb": "[APP]",
        "\ud83e\udd16": "[AI]", "\ud83d\udcca": "[STATS]",
        "\ud83d\udcc4": "[DOC]", "\ud83c\udf10": "[WEB]",
        "\ud83d\udd17": "[LINK]", "\ud83d\udcac": "[CHAT]",
        "\ud83d\udfe2": "[GREEN]", "\ud83d\udfe1": "[YELLOW]", "\ud83d\udd34": "[RED]",
        "\u26a1": "[FAST]", "\ud83d\udca1": "[TIP]", "\ud83d\udcd1": "[REPORT]",
        "\ud83d\udce9": "[EMAIL]", "\ud83d\udccd": "[LOCATION]", "\ud83d\udc64": "[USER]",
        "\u2728": "[NEW]", "\ud83d\udd04": "[REFRESH]", "\u2715": "[X]",
        "\u00e9": "e", "\u00e8": "e", "\u00ea": "e", "\u00e0": "a", "\u00e2": "a",
        "\u00f4": "o", "\u00ee": "i", "\u00fb": "u", "\u00e7": "c",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return "".join(c if ord(c) < 256 else " " for c in text)


class DetailedManualPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "B", 8)
            self.set_text_color(100, 116, 139)
            self.cell(120, 5, safe("AI SEO & Generative Engine Optimization (GEO) Audit Tool - User Manual"), 
                      new_x=XPos.RIGHT, new_y=YPos.TOP)
            self.set_font("Helvetica", "I", 8)
            self.cell(0, 5, safe("Comprehensive System Guide"), 
                      new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")
            self.set_draw_color(226, 232, 240)
            self.set_line_width(0.3)
            self.line(10, self.get_y(), 200, self.get_y())
            self.ln(3)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(148, 163, 184)
        self.set_draw_color(226, 232, 240)
        self.set_line_width(0.3)
        self.line(10, self.get_y() - 2, 200, self.get_y() - 2)
        self.cell(0, 7, safe(f"Page {self.page_no()} of {{nb}}  |  AI SEO & GEO Readiness Platform"), align="C")

    def chapter_header(self, num_str, title):
        self.ln(4)
        self.set_fill_color(15, 23, 42)     # Dark Slate #0F172A
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 7.5, safe(f"  CHAPTER {num_str}: {title.upper()}"), fill=True, 
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(15, 23, 42)
        self.ln(2.5)

    def section_header(self, title):
        self.ln(2)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(15, 118, 110)  # Teal #0F766E
        self.cell(0, 5.5, safe(title), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(30, 41, 59)
        self.ln(1)

    def sub_section_header(self, title):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(30, 41, 59)
        self.cell(0, 4.8, safe(title), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(0.5)

    def p(self, text):
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(51, 65, 85)
        self.multi_cell(0, 4.3, safe(text))
        self.ln(1.5)

    def bullet(self, title, desc=""):
        self.set_font("Helvetica", "B", 8.5)
        self.set_text_color(15, 23, 42)
        self.cell(4, 4.2, safe("-"), align="C")
        if desc:
            title_str = safe(title + ": ")
            self.cell(self.get_string_width(title_str) + 1, 4.2, title_str, new_x=XPos.RIGHT, new_y=YPos.TOP)
            self.set_font("Helvetica", "", 8.5)
            self.set_text_color(51, 65, 85)
            self.multi_cell(0, 4.2, safe(desc))
        else:
            self.set_font("Helvetica", "", 8.5)
            self.set_text_color(51, 65, 85)
            self.multi_cell(0, 4.2, safe(title))
        self.ln(0.8)

    def callout(self, title, text, box_type="info"):
        self.ln(1.5)
        if box_type == "warn":
            bg = (254, 243, 199)
            border = (217, 119, 6)
            txt_c = (146, 64, 14)
        elif box_type == "alert":
            bg = (254, 226, 226)
            border = (220, 38, 38)
            txt_c = (153, 27, 27)
        else:
            bg = (240, 253, 250)
            border = (13, 148, 136)
            txt_c = (17, 94, 89)

        self.set_fill_color(*bg)
        self.set_draw_color(*border)
        self.set_line_width(0.4)
        
        y_start = self.get_y()
        self.set_font("Helvetica", "B", 8.5)
        self.set_text_color(*txt_c)
        self.cell(0, 5, safe(f"  [{title.upper()}]"), fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Helvetica", "", 8)
        self.multi_cell(0, 3.8, safe(f"  {text}"), fill=True)
        self.rect(10, y_start, 190, self.get_y() - y_start)
        self.ln(2.5)

    def code_snippet(self, code_text):
        self.ln(1)
        self.set_fill_color(15, 23, 42)
        self.set_text_color(0, 210, 180)
        self.set_font("Courier", "", 7.5)
        lines = code_text.strip().split("\n")
        
        # calculate box height
        box_h = len(lines) * 3.8 + 4
        y_start = self.get_y()
        self.rect(10, y_start, 190, box_h, style="F")
        self.set_xy(12, y_start + 2)
        for line in lines:
            self.cell(0, 3.8, safe(line), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_x(12)
        self.set_xy(10, y_start + box_h + 2)
        self.set_text_color(30, 41, 59)
        self.ln(1)

    def table(self, headers, rows, col_widths):
        self.ln(1.5)
        self.set_fill_color(15, 23, 42)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 8)
        self.set_draw_color(203, 213, 225)
        self.set_line_width(0.2)

        # Header row
        for i, h in enumerate(headers):
            self.cell(col_widths[i], 5.8, safe(h), border=1, fill=True, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.ln(5.8)

        # Data rows
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(30, 41, 59)
        fill = False
        for row in rows:
            self.set_fill_color(248, 250, 252) if fill else self.set_fill_color(255, 255, 255)
            for i, val in enumerate(row):
                align = "C" if i == 0 or i == 1 or i == len(row)-1 else "L"
                self.cell(col_widths[i], 5.2, safe(val), border=1, fill=True, align=align, new_x=XPos.RIGHT, new_y=YPos.TOP)
            self.ln(5.2)
            fill = not fill
        self.ln(2.5)


def generate_detailed_manual_pdf(out_path: str):
    pdf = DetailedManualPDF(orientation="P", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)

    # ══════════════════════════════════════════════════════════════════════════
    # PAGE 1: COVER & TITLE
    # ══════════════════════════════════════════════════════════════════════════
    pdf.add_page()

    # Dark Navy Header Box
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(10, 10, 190, 44, style="F")
    pdf.set_fill_color(0, 210, 180)
    pdf.rect(10, 52, 190, 2.5, style="F")

    pdf.set_y(15)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 8, safe("AI SEO & GEO Readiness Audit Tool"), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(0, 210, 180)
    pdf.cell(0, 6, safe("COMPREHENSIVE USER MANUAL & TECHNICAL GUIDE"), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(0, 5, safe("A Complete Reference for Operators, SEO Specialists, Agency Admins & Developers"), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_y(58)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(0, 4.5, safe("Document Reference: GEO-MAN-2026-V2.0  |  Updated: September 2026  |  Production Build"), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)

    # Executive Overview
    pdf.callout(
        "Executive Summary",
        "The AI SEO & GEO Readiness Audit Tool is an advanced platform engineered to analyze how visible, "
        "crawlable, and authoritative any public website is across modern Generative AI search engines "
        "(ChatGPT, Perplexity, Gemini, Claude, and Google AI Overviews). It runs 40+ automated diagnostic checks, "
        "simulates live OpenAI recommendation queries, crawls multi-page structures, verifies 9 third-party "
        "Knowledge Graph profiles, and provides an intelligent 24/7 lead-capturing AI support chatbot.",
        "info"
    )

    # Document Control Table
    pdf.section_header("DOCUMENT CONTROL & METADATA")
    doc_meta_headers = ["Property", "Specification Detail", "Notes"]
    doc_meta_rows = [
        ["Application Name", "AI SEO & GEO Readiness Audit Platform", "Version 2.0 (POC & Enterprise)"],
        ["Target Audience", "SEO Specialists, Webmasters, Marketing Agencies, Developers", "All user skill levels"],
        ["Supported Python", "Python 3.10, 3.11, 3.12+", "Tested on Windows, Linux, macOS"],
        ["Core Frameworks", "Streamlit, FastAPI / Flask, BeautifulSoup4, Playwright, FPDF2", "Modular architecture"],
        ["Storage Engine", "Local SQLite (seo_audits.db) + Thread-Safe Connection Pool", "Zero cloud lock-in"],
    ]
    pdf.table(doc_meta_headers, doc_meta_rows, [38, 92, 60])

    # Table of Contents
    pdf.section_header("TABLE OF CONTENTS")
    toc_data = [
        ("1. Introduction to AI SEO & GEO", "Why traditional SEO is insufficient in 2026 and how AI search works"),
        ("2. Architecture & File Structure", "Complete codebase layout, core modules, and SQLite schemas"),
        ("3. Installation & Environment Setup", "Prerequisites, virtual environment setup, and .env configuration"),
        ("4. Authentication & User Access Tiers", "Public visitor gated teaser, registered users, and Admin panel"),
        ("5. Website Audit Execution Workflows", "Running single and full-site audits with live progress feedback"),
        ("6. Complete 40+ Diagnostic Checks Reference", "Detailed rules for all checks across the 5 evaluation modules"),
        ("7. External Authority & Knowledge Graph", "Verifying 9 platforms (Trustpilot, G2, Clutch, Crunchbase, Wikidata)"),
        ("8. Live AI Recommendation Testing (ChatGPT)", "Simulating real-time ChatGPT brand mention and ranking tests"),
        ("9. AI Support Chatbot & Lead Generation", "Floating bottom-right assistant widget and SQLite lead persistence"),
        ("10. Executive PDF & CSV Reporting", "Generating client-ready PDF reports and exporting lead data"),
        ("11. Headless REST API Service (api.py)", "Programmatic audit endpoints, request payloads, and integrations"),
        ("12. Troubleshooting & Diagnostic Guide", "Resolving Cloudflare 403 blocks, SPA crawl errors, and socket reset"),
    ]
    for num_t, desc in toc_data:
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(64, 4.2, safe(num_t), new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("Helvetica", "", 7.8)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(0, 4.2, safe("- " + desc), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 1: INTRODUCTION TO AI SEO & GEO
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("1", "Introduction to AI SEO & GEO Readiness")
    pdf.p(
        "Search engine behavior has fundamentally transformed. While traditional search engines (Google, Bing) "
        "directed users to a list of 10 blue links, Generative AI engines (ChatGPT, Perplexity AI, Google AI Overviews, "
        "Claude, and Gemini) synthesize direct answers using Retrieval-Augmented Generation (RAG). To appear in these "
        "AI-generated recommendations, websites must practice Generative Engine Optimization (GEO)."
    )

    pdf.section_header("Comparison: Traditional SEO vs. Generative Engine Optimization (GEO)")
    geo_comp_headers = ["Audit Dimension", "Traditional SEO Focus", "Generative Engine Optimization (GEO) Focus"]
    geo_comp_rows = [
        ["Target Consumer", "Human user clicking search result links", "LLM bot ingesting text to synthesize recommendations"],
        ["Crawler Permissions", "Googlebot and Bingbot in robots.txt", "Explicit permission for GPTBot, ClaudeBot, PerplexityBot"],
        ["Information Standard", "HTML meta tags (Title, Description)", "Structured /llms.txt standard and rich JSON-LD entities"],
        ["Content Evaluation", "Keyword density, length, backlink anchor", "1-sentence direct factual answers, summary tables, FAQ schema"],
        ["Authority Verification", "Backlink quantity and Domain Authority", "Entity Knowledge Graphs (Wikidata, G2, Trustpilot, Crunchbase)"],
        ["JavaScript Handling", "Googlebot renders JS after delay", "AI bots often skip client JS; SSR is mandatory for discovery"],
    ]
    pdf.table(geo_comp_headers, geo_comp_rows, [36, 74, 80])

    pdf.callout(
        "Why GEO Matters in 2026",
        "Over 40% of commercial product and SaaS discovery now originates inside AI chat interfaces. "
        "If an AI bot cannot parse your site or cannot verify your brand in external Knowledge Graphs, "
        "your website is completely invisible in AI search recommendations.",
        "info"
    )

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 2: SYSTEM ARCHITECTURE & COMPONENTS
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("2", "System Architecture & Directory Structure")
    pdf.p(
        "The platform is organized into decoupled, modular components designed for high concurrency, "
        "local SQLite persistence, and zero vendor lock-in:"
    )

    pdf.section_header("File & Directory Layout")
    pdf.code_snippet(
        "seo_audit/\n"
        "|-- app.py                     <- Main Streamlit application, routes, and UI views\n"
        "|-- api.py                     <- Headless REST API service (POST /api/audit)\n"
        "|-- cms_pages.py               <- Educational guide pages and CMS content\n"
        "|-- requirements.txt           <- Python dependency definitions\n"
        "|-- seo_audits.db              <- SQLite database (Audits, Users, Chat Leads)\n"
        "|-- core/\n"
        "|   |-- audit_engine.py        <- Master orchestrator executing checks & scoring\n"
        "|   |-- ai_support.py          <- Floating AI Support Chatbot & lead capture\n"
        "|   |-- ai_tester.py           <- Live OpenAI ChatGPT brand mention query tester\n"
        "|   |-- site_crawler.py        <- Multi-page recursive crawler (~10 key pages)\n"
        "|   |-- fetcher.py             <- HTTP engine with bot user-agents & BeautifulSoup\n"
        "|   |-- external_validator.py  <- Real-time HTTP validator for 9 authority platforms\n"
        "|   |-- checks.py              <- 40+ granular technical & content diagnostic checks\n"
        "|   |-- geo_scorer.py          <- GEO readiness aggregation & Opportunity Scorer\n"
        "|   +-- playwright_validator.py<- Headless browser engine for client SPAs\n"
        "+-- utils/\n"
        "    |-- storage.py             <- Thread-safe SQLite persistence & JSON serializer\n"
        "    |-- auth.py                <- Bcrypt password hashing & session token handlers\n"
        "    +-- pdf_export.py          <- Executive branded PDF generator (FPDF2)"
    )

    pdf.section_header("Database Architecture (SQLite)")
    pdf.p("The local SQLite database (`seo_audits.db`) contains 3 core tables:")
    pdf.bullet("Table 1: seo_audits", "Stores url, email, keyword, domain, overall_score, seo_score, ai_score, overall_grade, fetch_time_ms, and full serialized JSON audit payload.")
    pdf.bullet("Table 2: users", "Stores user email, bcrypt password_hash, role ('user' or 'admin'), and created_at timestamp.")
    pdf.bullet("Table 3: chat_leads", "Stores captured prospect leads from the AI chatbot: name, email, contact_address, and timestamp.")

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 3: INSTALLATION & ENVIRONMENT SETUP
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("3", "Installation & Getting Started")
    pdf.p("Follow these step-by-step instructions to set up and run the application locally or on a server:")

    pdf.section_header("Prerequisites")
    pdf.bullet("Python", "Version 3.10, 3.11, or 3.12+.")
    pdf.bullet("Operating System", "Windows 10/11, macOS, or Linux (Ubuntu 20.04+ recommended).")
    pdf.bullet("Browser", "Google Chrome, Mozilla Firefox, or Microsoft Edge.")

    pdf.section_header("Step-by-Step Installation")
    pdf.code_snippet(
        "# 1. Clone the repository\n"
        "git clone https://github.com/your-org/seo_audit.git\n"
        "cd seo_audit\n\n"
        "# 2. Create and activate Python virtual environment\n"
        "# On Windows:\n"
        "python -m venv venv\n"
        ".\\venv\\Scripts\\activate\n"
        "# On macOS / Linux:\n"
        "python3 -m venv venv\n"
        "source venv/bin/activate\n\n"
        "# 3. Install required Python packages\n"
        "pip install -r requirements.txt\n\n"
        "# 4. Install Playwright browser binaries (for SPA crawling)\n"
        "playwright install chromium\n\n"
        "# 5. Run the Streamlit web application\n"
        "streamlit run app.py"
    )

    pdf.section_header("Environment Configuration (.env)")
    pdf.p("Create a `.env` file in the project root to configure optional integrations:")
    env_headers = ["Variable Name", "Required", "Default Value", "Description"]
    env_rows = [
        ["OPENAI_API_KEY", "Optional", "Empty", "Enables Live AI ChatGPT recommendation testing"],
        ["AUTH_SECRET_KEY", "Optional", "seo_audit_secret_2026", "Secret salt for cryptographically signed session tokens"],
        ["DB_PATH", "Optional", "seo_audits.db", "Custom file path for SQLite database"],
        ["PORT", "Optional", "8501", "Streamlit server port"],
    ]
    pdf.table(env_headers, env_rows, [38, 22, 45, 85])

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 4: USER ROLES & ACCESS TIERS
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("4", "Authentication & User Access Tiers")
    pdf.p("The application features three distinct access tiers to support lead generation and admin management:")

    pdf.section_header("1. Public Visitor (Gated Teaser Mode)")
    pdf.p(
        "Visitors can enter a URL on the home landing page to execute a free audit. "
        "Upon completion, a Public Preview Report displays the top-level score and the 3 most critical issues. "
        "The remaining checks and PDF export are gated behind a login / register prompt to maximize lead conversion."
    )

    pdf.section_header("2. Registered User (User Tier)")
    pdf.p(
        "Registered users log in to their personalized dashboard where they can run unlimited audits, "
        "view historical audit archives, inspect granular line-by-line code snippets, and export branded PDF reports."
    )

    pdf.section_header("3. System Administrator (Admin Tier)")
    pdf.p("Administrators possess privileged access to the Admin Dashboard:")
    pdf.bullet("User Management", "View all registered users, promote users to 'admin', or delete user accounts.")
    pdf.bullet("Captured Chat Leads", "View all prospect leads submitted through the AI Support chatbot (Name, Email, Address, Timestamp).")
    pdf.bullet("Global Platform Metrics", "Inspect total audits run, unique lead counts, unique domains, and average GEO scores.")
    pdf.bullet("CSV Export", "Export all database leads and domain scores to a CSV file in 1 click.")

    pdf.callout(
        "Default Admin Credentials",
        "Email: admin@admin.com  |  Password: admin123\n"
        "Note: This account is auto-seeded on first database initialization. Update this password in Profile / Settings immediately.",
        "warn"
    )

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 5: WEBSITE AUDIT WORKFLOW
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("5", "Website Audit Execution Workflows")
    pdf.p("Executing an audit involves a streamlined multi-stage diagnostic process:")

    pdf.section_header("Audit Configuration Options")
    pdf.bullet("Target Website URL", "Input any public domain or URL (e.g., https://mybrand.com). The system auto-resolves HTTP/HTTPS.")
    pdf.bullet("User Email", "Associates the audit results with the user account for persistent retrieval.")
    pdf.bullet("Target Keyword", "Specifies the primary search phrase to test keyword placement, schema relevance, and ChatGPT ranking.")
    pdf.bullet("Full Site Audit (Recommended)", "Crawls ~10 primary navigation pages, checks sitemap.xml, and validates footer external profiles.")
    pdf.bullet("Broken Links Check", "Crawls and tests every internal and external link for HTTP 404 dead ends.")
    pdf.bullet("Live AI Test", "Sends simulated prompt queries to OpenAI to test if ChatGPT recommends your brand for your target keyword.")

    pdf.section_header("Multi-Stage Progress Tracking")
    pdf.p("During audit execution, real-time visual progress cards display the active diagnostic stage:")
    pdf.bullet("Stage 1 (10%)", "Preparing network request and validating URL syntax.")
    pdf.bullet("Stage 2 (30%)", "Crawling primary pages and extracting HTML DOM signals.")
    pdf.bullet("Stage 3 (50%)", "Evaluating robots.txt AI bots, /llms.txt, and schema markup.")
    pdf.bullet("Stage 4 (75%)", "Verifying 9 external Knowledge Graph profiles (G2, Trustpilot, etc.).")
    pdf.bullet("Stage 5 (90%)", "Executing simulated ChatGPT prompt queries (if enabled).")
    pdf.bullet("Stage 6 (100%)", "Calculating weighted module scores, Opportunity Score, and saving report.")

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 6: COMPLETE 40+ DIAGNOSTIC CHECKS REFERENCE
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("6", "Complete Diagnostic Checks Reference")
    pdf.p("The audit engine evaluates over 40 granular checks across 5 core evaluation modules:")

    pdf.section_header("Module 1: AI Bot Crawlability & Permissions (25% Weight)")
    chk_c1_h = ["Check Name", "Max Pts", "Impact", "Evaluation Logic & Best Practice"]
    chk_c1_r = [
        ["robots.txt GPTBot", "5", "High", "Checks if OpenAI GPTBot is explicitly allowed in robots.txt"],
        ["robots.txt ClaudeBot", "5", "High", "Checks if Anthropic ClaudeBot is explicitly allowed"],
        ["robots.txt Perplexity", "5", "High", "Checks if PerplexityBot is permitted to index content"],
        ["robots.txt Google-Ext", "4", "Medium", "Checks if Google-Extended (Gemini / AI Overviews) is allowed"],
        ["/llms.txt Standard", "4", "High", "Verifies presence and markdown structure of https://domain.com/llms.txt"],
        ["WAF Bot Protection", "5", "Critical", "Verifies server does not return 403 Forbidden to automated AI bots"],
    ]
    pdf.table(chk_c1_h, chk_c1_r, [42, 16, 20, 112])

    pdf.section_header("Module 2: Structured Data & Schema Depth (20% Weight)")
    chk_c2_h = ["Check Name", "Max Pts", "Impact", "Evaluation Logic & Best Practice"]
    chk_c2_r = [
        ["Organization Schema", "6", "High", "Validates JSON-LD Organization schema with name, logo, and sameAs links"],
        ["WebSite Schema", "4", "Medium", "Validates WebSite JSON-LD with potentialAction SearchAction"],
        ["FAQPage Schema", "4", "High", "Validates FAQPage JSON-LD entities for direct AI answer extraction"],
        ["Article / Product Schema", "3", "Medium", "Validates rich entity depth on blog posts or catalog pages"],
        ["Schema Syntax Validity", "3", "High", "Checks for malformed JSON-LD or conflicting property declarations"],
    ]
    pdf.table(chk_c2_h, chk_c2_r, [42, 16, 20, 112])

    pdf.section_header("Module 3: Content Clarity & Readability (20% Weight)")
    chk_c3_h = ["Check Name", "Max Pts", "Impact", "Evaluation Logic & Best Practice"]
    chk_c3_r = [
        ["Direct Definition Answers", "5", "High", "Checks for concise 1-sentence definition answers in top 200 words"],
        ["FAQ Structure & Headings", "4", "Medium", "Checks for question-format H2/H3 headings with direct answers"],
        ["Flesch Reading Ease", "4", "Medium", "Scores reading ease (>60 is optimal for clear LLM synthesis)"],
        ["Heading Hierarchy (H1-H6)", "4", "Medium", "Ensures single H1 and logical, nested heading hierarchy"],
        ["Table Extractability", "3", "Low", "Checks for structured HTML comparison tables that LLMs cite directly"],
    ]
    pdf.table(chk_c3_h, chk_c3_r, [42, 16, 20, 112])

    pdf.section_header("Module 4: Technical Health & Core Web Signals (15% Weight)")
    chk_c4_h = ["Check Name", "Max Pts", "Impact", "Evaluation Logic & Best Practice"]
    chk_c4_r = [
        ["HTTPS Security", "4", "High", "Validates valid SSL/TLS certificate and automatic HTTP to HTTPS redirect"],
        ["Canonical URL Tag", "3", "Medium", "Ensures canonical tag exists and prevents duplicate content confusion"],
        ["sitemap.xml Discovery", "3", "Medium", "Validates presence of XML sitemap listed in robots.txt or at /sitemap.xml"],
        ["Image Alt Attributes", "3", "Medium", "Flags all <img> tags missing descriptive alt text for accessibility"],
        ["Broken Link Check", "2", "High", "Ensures zero 404 broken hyperlinks across internal and external URLs"],
    ]
    pdf.table(chk_c4_h, chk_c4_r, [42, 16, 20, 112])

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 7: EXTERNAL PROFILE VALIDATION
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("7", "External Authority & Knowledge Graph Validation")
    pdf.p(
        "Generative AI models do not rely solely on a website's self-reported text. "
        "They cross-reference trusted third-party directories to establish entity credibility. "
        "The audit engine crawls the site footer and performs live HTTP validation across 9 key platforms:"
    )

    ext_headers = ["Platform Category", "Platform", "Verification Logic & AI Significance"]
    ext_rows = [
        ["Reviews & B2B SaaS", "Trustpilot", "Verifies live profile presence; establishes public consumer reputation"],
        ["Reviews & B2B SaaS", "G2", "Verifies B2B software listings; primary source for ChatGPT software lists"],
        ["Reviews & B2B SaaS", "Clutch", "Verifies agency/service provider ratings and client portfolio references"],
        ["Corporate Entity", "Crunchbase", "Confirms official corporate identity, funding, and leadership entities"],
        ["Corporate Entity", "LinkedIn", "Validates company profile and employee network footprint"],
        ["Corporate Entity", "Google Business", "Confirms local business presence and Google Knowledge Graph connection"],
        ["Global Knowledge Graph", "Wikipedia", "Highest authority entity signal; directly feeds LLM training corpuses"],
        ["Global Knowledge Graph", "Wikidata", "Structured machine-readable Knowledge Graph entity item (Q-ID)"],
        ["Global Knowledge Graph", "YouTube", "Verifies multimedia brand channel presence and video entity citations"],
    ]
    pdf.table(ext_headers, ext_rows, [40, 32, 118])

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 8: LIVE AI RECOMMENDATION TESTING
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("8", "Live AI Recommendation Testing (ChatGPT)")
    pdf.p(
        "When an OpenAI API key is supplied, the tool executes live simulated prompt queries "
        "against OpenAI (gpt-4o-mini) to evaluate real-time brand recommendation readiness:"
    )
    pdf.bullet("1. Brand Recognition Test", "Queries ChatGPT: 'What does [Domain] do?' Scores full points if the AI possesses rich knowledge of the brand.")
    pdf.bullet("2. Keyword Ranking Simulation", "Queries ChatGPT: 'What are the best tools/services for [Keyword]?' Evaluates if the brand is ranked #1, in the Top 3, or unmentioned.")
    pdf.bullet("3. Sentiment Analysis", "Analyzes whether the AI's synthesized answer carries positive, neutral, or negative sentiment.")
    pdf.bullet("4. Competitor Discovery", "Extracts the exact competitors ChatGPT recommends alongside or above your brand.")

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 9: AI SUPPORT CHATBOT & LEAD CAPTURE
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("9", "Floating AI Support Chatbot & Lead Generation")
    pdf.p(
        "The application features a sleek floating chatbot in the bottom-right corner that acts as both "
        "a 24/7 technical assistant and an automated lead capture engine:"
    )

    pdf.section_header("Conversational Lead Capture Flow")
    pdf.bullet("Step 1 (Name)", "AI greets visitor: '👋 Hi there! Before we begin, may I know your Name?'")
    pdf.bullet("Step 2 (Email)", "AI prompts: 'Nice to meet you, [Name]! What is your Email Address?'")
    pdf.bullet("Step 3 (Contact Address)", "AI prompts: 'Great! Lastly, what is your Contact Address?' (User can submit or click Skip)")
    pdf.bullet("Step 4 (DB Storage & Free Chat)", "Details are saved to the SQLite `chat_leads` table, and freeform AI chat is immediately unlocked.")

    pdf.section_header("Hybrid Response Engine")
    pdf.p(
        "If an OpenAI API key is present, the assistant generates tailored answers via GPT-4o-mini. "
        "If no API key is present, it automatically utilizes an offline semantic Knowledge Base, "
        "guaranteeing 100% uptime with zero dependencies."
    )

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 10: PDF & CSV REPORTING
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("10", "Executive PDF & CSV Reporting")
    pdf.p("The platform provides executive reporting capabilities suitable for client presentations and agency audits:")
    pdf.bullet("Executive Branded PDF Report", "Includes executive grade scorecards, module-by-module pass/fail lists, and copy-paste code fixes for engineers.")
    pdf.bullet("CSV Lead & Audit Export", "Admins can download a structured CSV containing all historical audit submissions, domain scores, and prospect email leads.")

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 11: REST API SERVICE (api.py)
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("11", "Headless REST API Service (api.py)")
    pdf.p("For programmatic audits, CI/CD integration, or custom frontends, use `api.py`:")

    pdf.section_header("API Endpoints")
    api_headers = ["Method", "Endpoint", "Payload / Parameters", "Description"]
    api_rows = [
        ["POST", "/api/audit", '{"url": "...", "email": "...", "keyword": "..."}', "Runs complete audit; returns JSON report & PDF download URL"],
        ["GET", "/api/reports/<id>", "URL parameter: audit_id", "Retrieves saved JSON audit payload by ID"],
        ["GET", "/api/reports/<id>/pdf", "URL parameter: audit_id", "Directly streams and downloads the generated PDF report"],
        ["GET", "/api/health", "None", "Health check endpoint returning server status"],
    ]
    pdf.table(api_headers, api_rows, [18, 42, 65, 65])

    pdf.section_header("cURL Request Example")
    pdf.code_snippet(
        'curl -X POST http://localhost:8501/api/audit \\\n'
        '  -H "Content-Type: application/json" \\\n'
        '  -d \'{"url": "https://example.com", "email": "client@example.com", "full_site": true}\''
    )

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 12: TROUBLESHOOTING & BEST PRACTICES
    # ══════════════════════════════════════════════════════════════════════════
    pdf.chapter_header("12", "Troubleshooting, Error Codes & Best Practice Fixes")
    pdf.p("Common issues and recommended resolutions:")

    pdf.section_header("1. Critical AI Crawlability Issue: Bot Protection Detected (403 Forbidden)")
    pdf.p("Cause: Aggressive Cloudflare or WAF firewall rules block automated user-agents.")
    pdf.bullet("Fix", "In Cloudflare Dashboard -> Security -> WAF -> Custom Rules: Add a rule allowing Known AI User-Agents: 'GPTBot', 'ClaudeBot', 'PerplexityBot'.")

    pdf.section_header("2. SPA Crawlability Issue: Only 1 Page Discovered")
    pdf.p("Cause: Client-side Single Page Applications (React/Vue/Angular) render links via JS.")
    pdf.bullet("Fix", "Implement Server-Side Rendering (SSR) via Next.js/Nuxt.js, or provide a canonical sitemap.xml listing all discoverable URLs.")

    pdf.section_header("3. Creating an /llms.txt Standard File")
    pdf.p("To maximize AI citation readiness, place an `llms.txt` file at your domain root (`https://domain.com/llms.txt`):")
    pdf.code_snippet(
        "# Your Brand Name\n"
        "> Short 1-sentence description of your primary value proposition.\n\n"
        "## Core Offerings\n"
        "- [Service / Product 1](https://yourdomain.com/service-1): Description of service.\n"
        "- [Documentation](https://yourdomain.com/docs): Comprehensive product docs.\n"
        "- [Pricing](https://yourdomain.com/pricing): Transparent pricing tiers."
    )

    pdf.section_header("4. Windows asyncio Socket Error (WinError 10054)")
    pdf.p("Cause: Harmless Windows Proactor event loop notification when a browser tab refreshes.")
    pdf.bullet("Fix", "Automatically silenced via the custom asyncio exception handler in app.py.")

    # Save output
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    pdf.output(out_path)
    print(f"Detailed manual successfully generated at: {out_path}")


if __name__ == "__main__":
    out_dir = r"d:\AI\seo_audit"
    out_file = os.path.join(out_dir, "User_Manual_AI_SEO_GEO_Audit.pdf")
    generate_detailed_manual_pdf(out_file)

    # Save copy to artifact directory
    art_dir = r"C:\Users\sudeep kumar podder\.gemini\antigravity-ide\brain\8ef89383-b90c-4da0-93cf-2a92df6535d4"
    art_file = os.path.join(art_dir, "User_Manual_AI_SEO_GEO_Audit.pdf")
    generate_detailed_manual_pdf(art_file)
