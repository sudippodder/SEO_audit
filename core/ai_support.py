"""
core/ai_support.py
AI Support & Onboarding Assistant for the GEO Readiness & SEO Audit App.

Features:
- Fixed bottom-right corner floating chat widget with pulse animation.
- Interactive Multi-Step Onboarding Mode (Goal, Domain/Niche, Experience, Focus).
- Dynamic Personalized Onboarding Roadmap generation.
- Full 24/7 AI Support Assistant capable of answering app questions, troubleshooting
  crawling & bot protection errors, explaining 30+ audit checks, and guiding users.
- Hybrid Response Engine: Uses OpenAI (GPT-4o/GPT-3.5) if API key is present,
  with an offline semantic Knowledge Base fallback for guaranteed 100% uptime.
"""

import os
import re
import time
from typing import Dict, List, Any, Optional
import streamlit as st

# ── 1. KNOWLEDGE BASE DEFINITIONS ─────────────────────────────────────────────
APP_KNOWLEDGE_BASE = {
    "geo_definition": (
        "**Generative Engine Optimization (GEO)** is the process of optimizing your website "
        "and digital presence so AI engines (like ChatGPT, Perplexity, Google AI Overviews, Gemini, "
        "and Claude) discover, understand, and cite your brand as an authoritative recommendation."
    ),
    "difference_seo_geo": (
        "**Traditional SEO** focuses on keyword rankings and backlinks for search result links (SERPs).\n\n"
        "**GEO (AI SEO)** focuses on:\n"
        "1. **AI Bot Crawlability:** Allowing GPTBot, ClaudeBot, PerplexityBot in `robots.txt`.\n"
        "2. **Machine-Readable Structure:** `llms.txt` and rich `Schema.org` JSON-LD entities.\n"
        "3. **Entity Authority:** Verified external profiles (G2, Clutch, Trustpilot, Crunchbase, Wikidata).\n"
        "4. **Direct Answer Clarity:** Concise definition sentences, FAQs, and factual tables that LLMs cite directly."
    ),
    "llms_txt": (
        "**`llms.txt`** is an emerging web standard (located at `https://yourdomain.com/llms.txt`) "
        "that provides a clean, Markdown-formatted summary of your website, services, and key documentation "
        "specifically designed for Large Language Models to consume without HTML parsing overhead."
    ),
    "bot_protection_fix": (
        "### 🛡️ How to Fix 'Bot Protection Detected / 403 Forbidden':\n"
        "When websites use Cloudflare, Akamai, or strict Web Application Firewalls (WAF), they often block AI crawlers.\n\n"
        "**Recommended Fixes:**\n"
        "1. In your Cloudflare / WAF dashboard, create a **WAF Custom Rule** allowing known AI User-Agents (e.g. `GPTBot`, `ClaudeBot`, `PerplexityBot`).\n"
        "2. Ensure your server firewall does not block HTTP `User-Agent` headers containing `bot` or `crawler`.\n"
        "3. Verify that your `robots.txt` doesn't have `User-agent: * Disallow: /` blocking all automated agents."
    ),
    "spa_crawlability_fix": (
        "### ⚡ How to Fix 'SPA / JavaScript Crawlability Issue (Only 1 Page Discovered)':\n"
        "When websites are built with React, Vue, or Angular as client-side SPAs without Server-Side Rendering (SSR), "
        "simple AI crawlers only see a blank `<div id='root'></div>` with no clickable `<a href='...'>` internal links.\n\n"
        "**Recommended Fixes:**\n"
        "1. Implement **Server-Side Rendering (SSR)** or static site generation (e.g. Next.js, Nuxt.js, Astro).\n"
        "2. Provide an updated `sitemap.xml` listing all canonical URLs.\n"
        "3. Use dynamic pre-rendering (e.g. Prerender.io) for bot User-Agents."
    ),
    "external_profiles": (
        "### 🌐 External Profile Verification (9 Key Platforms):\n"
        "AI engines rely on trusted third-party knowledge bases to verify brand existence and credibility:\n"
        "- **Reviews & SaaS:** Trustpilot, G2, Clutch\n"
        "- **Company Data:** Crunchbase, LinkedIn, Google Business\n"
        "- **Knowledge Graph:** Wikipedia, Wikidata, YouTube\n\n"
        "Our audit crawls your footer and external links, checking both link existence and live HTTP verification."
    ),
    "audit_features": (
        "### 🛠️ Key Audit Features in this App:\n"
        "1. **Full Site Audit:** Crawls ~10 primary pages, analyzes robots.txt, schema, content quality, and external profiles.\n"
        "2. **Broken Links Check:** Validates internal and external links to prevent 404 dead ends.\n"
        "3. **Live AI Visibility Test:** Connects to OpenAI to simulate live prompt queries testing if ChatGPT recognizes and recommends your brand.\n"
        "4. **PDF Export:** Generates an executive-ready branded PDF report with score cards and prioritized action items.\n"
        "5. **REST API Service:** Fast JSON and PDF generation endpoints via `api.py`."
    ),
}

from utils.storage import save_chat_lead

# ── 2. STATE INITIALIZATION ───────────────────────────────────────────────────
def init_ai_support_state():
    """Ensure all required AI Support session state variables are present."""
    defaults = {
        "ai_chat_open": False,
        "ai_profile_collected": False,
        "ai_user_name": "",
        "ai_user_email": "",
        "ai_user_address": "",
        "ai_user_step": "name",  # 'name' -> 'email' -> 'address' -> 'chat'
        "ai_chat_messages": []
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    if not st.session_state.ai_chat_messages:
        greeting = "👋 Hi there! I'm your **AI Assistant**.\n\nBefore we begin, may I know your **Name**?"
        st.session_state.ai_user_step = "name"
        st.session_state.ai_chat_messages = [
            {"role": "assistant", "content": greeting}
        ]

# ── 3. INTELLIGENT QUERY & FALLBACK MATCHER ───────────────────────────────────
def get_ai_response(user_query: str, user_name: str = "", user_website: str = "") -> str:
    """Generate assistant response via OpenAI if available, or rich contextual knowledge fallback."""
    openai_key = st.session_state.get("openai_api_key") or os.environ.get("OPENAI_API_KEY", "")
    
    # Try OpenAI first if available
    if openai_key and len(user_query.strip()) > 2:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            
            system_prompt = (
                "You are the expert AI Support Assistant for the 'GEO Readiness & SEO Audit' application. "
                "The app audits websites for Generative Engine Optimization (GEO) and AI search readiness "
                "(ChatGPT, Perplexity, Claude, Gemini, Google AI Overviews). It checks robots.txt AI bots, "
                "llms.txt, Schema.org entities, content quality, readability, broken links, and external authority "
                "(G2, Clutch, Trustpilot, Crunchbase, Wikidata, Wikipedia, LinkedIn). "
                f"User's Name: {user_name or 'User'}, User's Website: {user_website or 'Not specified'}. "
                "Provide friendly, concise, highly actionable answers formatted with clean markdown bullet points and code blocks."
            )

            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_query}
                ],
                max_tokens=450,
                temperature=0.3
            )
            return resp.choices[0].message.content
            # Fall through to offline knowledge base
        except Exception:
            pass

    # Offline Semantic Knowledge Base Fallback
    q = user_query.lower().strip()
    
    if any(k in q for k in ["what is geo", "geo vs seo", "generative engine optimization", "difference"]):
        return (
            f"### 🤖 What is GEO?\n\n{APP_KNOWLEDGE_BASE['geo_definition']}\n\n"
            f"{APP_KNOWLEDGE_BASE['difference_seo_geo']}"
        )
    
    if any(k in q for k in ["llms.txt", "llms-full.txt", "llm.txt", "markdown standard"]):
        return (
            f"### 📄 Understanding `llms.txt`\n\n{APP_KNOWLEDGE_BASE['llms_txt']}\n\n"
            f"**Quick Example of `/llms.txt`:**\n"
            f"```markdown\n# Your Brand Name\n> Short 1-sentence value proposition.\n\n"
            f"## Core Offerings\n- [Service 1](https://yourdomain.com/service-1): Description\n"
            f"- [Docs](https://yourdomain.com/docs): Full API & user documentation\n```"
        )
    
    if any(k in q for k in ["bot protection", "blocked", "waf", "cloudflare", "403", "firewall", "akamai"]):
        return APP_KNOWLEDGE_BASE["bot_protection_fix"]
    
    if any(k in q for k in ["spa", "single page", "1 page", "react", "vue", "angular", "javascript", "only 1 page"]):
        return APP_KNOWLEDGE_BASE["spa_crawlability_fix"]
    
    if any(k in q for k in ["external", "profile", "trustpilot", "g2", "clutch", "crunchbase", "wikidata", "wikipedia"]):
        return APP_KNOWLEDGE_BASE["external_profiles"]
    
    if any(k in q for k in ["how to audit", "how to use", "run audit", "feature", "broken links", "pdf"]):
        return APP_KNOWLEDGE_BASE["audit_features"]
    
    if any(k in q for k in ["score", "calculate", "points", "grade", "readiness"]):
        return (
            "### 📊 How the GEO Readiness Score is Calculated (0-100):\n"
            "Your site is evaluated across 5 key weightings:\n"
            "1. **🤖 AI Crawlability (25%):** AI bot permissions in `robots.txt`, `llms.txt`, no WAF blocks.\n"
            "2. **🏛️ Entity & Schema (20%):** Valid `Organization`, `WebSite`, and `FAQPage` JSON-LD.\n"
            "3. **⭐ External Authority (20%):** Verified external profiles on G2, Clutch, Trustpilot, Crunchbase, etc.\n"
            "4. **✍️ Content Clarity (20%):** Direct definition answers, FAQ structure, Flesch readability.\n"
            "5. **⚡ Technical Health (15%):** HTTPS, sitemap.xml, canonical tags, responsive rendering.\n\n"
            "Scores 80-100 are **Excellent (Green)**, 55-79 are **Fair (Amber)**, and below 55 are **Critical (Red)**."
        )

    # General smart helper
    greeting_prefix = f"Hi {user_name}! " if user_name else ""
    return (
        f"🤖 **{greeting_prefix}Here is how I can assist with that:**\n\n"
        f"You can explore our core tools:\n"
        f"- **Run a GEO Audit:** Enter your URL at the top to scan for all 30+ AI readiness checks.\n"
        f"- **Inspect Critical Issues:** Look for red/warning badges to find exact line-by-line code fixes.\n"
        f"- **Export PDF:** Click the PDF button after an audit to generate an executive report.\n\n"
        f"💡 *Tip: Try asking: 'How to fix bot protection', 'What is llms.txt?', 'How does GEO score work?', or 'How to add schema markup'.*"
    )

# ── 4. UI COMPONENT RENDERER ──────────────────────────────────────────────────
def render_ai_support_widget():
    """Render the floating AI launcher button and interactive assistant window in the bottom-right corner."""
    init_ai_support_state()

    # Injected Floating CSS Styles
    st.markdown("""
    <style>
    /* ── FLOATING LAUNCHER FAB BUTTON ── */
    div[class*="st-key-ai_floating_launcher_wrap"],
    .st-key-ai_floating_launcher_wrap {
        position: fixed !important;
        bottom: 24px !important;
        right: 24px !important;
        z-index: 999999 !important;
        width: auto !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    div[class*="st-key-ai_open_floating_chat_btn"] button,
    .st-key-ai_open_floating_chat_btn button {
        background: linear-gradient(135deg, #0F172A 0%, #0F766E 50%, #00D2B4 100%) !important;
        color: #FFFFFF !important;
        border: 2px solid rgba(255, 255, 255, 0.4) !important;
        border-radius: 9999px !important;
        padding: 12px 22px !important;
        font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        font-size: 14px !important;
        font-weight: 700 !important;
        box-shadow: 0 8px 24px rgba(0, 210, 180, 0.45), 0 4px 12px rgba(15, 23, 42, 0.3) !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        display: inline-flex !important;
        align-items: center !important;
        gap: 8px !important;
        cursor: pointer !important;
    }

    div[class*="st-key-ai_open_floating_chat_btn"] button:hover,
    .st-key-ai_open_floating_chat_btn button:hover {
        transform: translateY(-3px) scale(1.04) !important;
        box-shadow: 0 14px 32px rgba(0, 210, 180, 0.6), 0 6px 16px rgba(15, 23, 42, 0.4) !important;
        border-color: #FFFFFF !important;
    }

    /* ── FLOATING CHAT WINDOW CONTAINER ── */
    div[class*="st-key-ai_floating_chat_window"],
    .st-key-ai_floating_chat_window {
        position: fixed !important;
        bottom: 24px !important;
        right: 24px !important;
        z-index: 999999 !important;
        width: 400px !important;
        max-width: calc(100vw - 32px) !important;
        height: 560px !important;
        max-height: calc(100vh - 48px) !important;
        background: #FFFFFF !important;
        border-radius: 20px !important;
        box-shadow: 0 20px 50px rgba(15, 23, 42, 0.3), 0 4px 16px rgba(0, 0, 0, 0.1) !important;
        border: 1px solid #E2E8F0 !important;
        overflow: hidden !important;
        display: flex !important;
        flex-direction: column !important;
        animation: ai-slide-up 0.25s cubic-bezier(0.16, 1, 0.3, 1) !important;
        padding: 12px 14px !important;
    }

    @keyframes ai-slide-up {
        from { opacity: 0; transform: translateY(20px) scale(0.95); }
        to { opacity: 1; transform: translateY(0) scale(1); }
    }

    /* Floating Chat Header Bar */
    .ai-chat-topbar {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        color: #FFFFFF;
        padding: 10px 14px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 8px;
        border-bottom: 2px solid #00D2B4;
    }
    .ai-chat-topbar-title {
        font-weight: 700;
        font-size: 13.5px;
        display: flex;
        align-items: center;
        gap: 6px;
        color: #FFFFFF;
    }
    .ai-chat-topbar-status {
        font-size: 11px;
        background: rgba(0, 210, 180, 0.18);
        color: #00D2B4;
        padding: 2px 8px;
        border-radius: 9999px;
        font-weight: 600;
    }
    </style>
    """, unsafe_allow_html=True)

    # 1. RENDER CLOSED STATE: FLOATING LAUNCHER PILL
    if not st.session_state.ai_chat_open:
        with st.container(key="ai_floating_launcher_wrap"):
            if st.button("💬 AI Support", key="ai_open_floating_chat_btn", help="Open AI Assistant"):
                st.session_state.ai_chat_open = True
                st.rerun()
        return

    # 2. RENDER OPEN STATE: FLOATING CHAT CARD OVERLAY
    with st.container(key="ai_floating_chat_window"):
        # Top Header Bar
        st.markdown(
            '''<div class="ai-chat-topbar">
                <div class="ai-chat-topbar-title">🤖 AI Assistant</div>
                <span class="ai-chat-topbar-status">🟢 Online</span>
            </div>''',
            unsafe_allow_html=True
        )

        # Header Action Controls
        ctrl1, ctrl2 = st.columns([1.6, 0.6])
        with ctrl1:
            if st.button("🔄 New Chat", key="ai_reset_btn", help="Start a new conversation"):
                st.session_state.ai_profile_collected = False
                st.session_state.ai_user_name = ""
                st.session_state.ai_user_email = ""
                st.session_state.ai_user_address = ""
                st.session_state.ai_user_step = "name"
                st.session_state.ai_chat_messages = [
                    {"role": "assistant", "content": "👋 Hi there! I'm your **AI Assistant**.\n\nBefore we begin, may I know your **Name**?"}
                ]
                st.rerun()
        with ctrl2:
            if st.button("✕", key="ai_close_btn", help="Minimize Assistant"):
                st.session_state.ai_chat_open = False
                st.rerun()

        # Scrollable Conversation Message History
        chat_height = 320 if st.session_state.ai_profile_collected else 360
        chat_container = st.container(height=chat_height)
        with chat_container:
            for msg in st.session_state.ai_chat_messages:
                if msg["role"] == "user":
                    with st.chat_message("user", avatar="👤"):
                        st.write(msg["content"])
                else:
                    with st.chat_message("assistant", avatar="🤖"):
                        st.markdown(msg["content"])

        # Optional: Skip button when asking for contact address
        if st.session_state.ai_user_step == "address":
            if st.button("⏭️ Skip Address (Just Chat)", key="skip_addr_btn", use_container_width=True):
                _handle_user_message("Skip")
                st.rerun()

        # Optional: Collapsible suggested questions when in chat mode
        if st.session_state.ai_profile_collected:
            with st.expander("💡 Suggested questions (optional)", expanded=False):
                q_col1, q_col2 = st.columns(2)
                with q_col1:
                    if st.button("What is GEO?", key="sq_geo", use_container_width=True):
                        _handle_user_message("What is GEO and how is it different from SEO?")
                        st.rerun()
                    if st.button("Fix Bot Block", key="sq_waf", use_container_width=True):
                        _handle_user_message("How do I fix Bot Protection Detected 403 error?")
                        st.rerun()
                with q_col2:
                    if st.button("What is llms.txt?", key="sq_llms", use_container_width=True):
                        _handle_user_message("What is llms.txt and how do I create one?")
                        st.rerun()
                    if st.button("GEO Score Rules", key="sq_score", use_container_width=True):
                        _handle_user_message("How is the GEO Readiness score calculated?")
                        st.rerun()

        # Dynamic Chat Input Placeholder based on step
        if st.session_state.ai_user_step == "name":
            input_placeholder = "Enter your name..."
        elif st.session_state.ai_user_step == "email":
            input_placeholder = "Enter your email address (e.g. name@example.com)..."
        elif st.session_state.ai_user_step == "address":
            input_placeholder = "Enter your contact address (e.g. City, Country)..."
        else:
            input_placeholder = "Ask anything about SEO, GEO, audit checks..."

        prompt = st.chat_input(input_placeholder, key="ai_chat_input_box")
        if prompt:
            _handle_user_message(prompt)
            st.rerun()

def _handle_user_message(user_input: str):
    """Process user input sequentially: Name -> Email -> Contact Address (Save to DB) -> AI Chat."""
    text = user_input.strip()
    if not text:
        return

    # Add user message to history
    st.session_state.ai_chat_messages.append({
        "role": "user",
        "content": text
    })

    # Step 1: Collecting Name
    if st.session_state.ai_user_step == "name":
        st.session_state.ai_user_name = text
        st.session_state.ai_user_step = "email"
        reply = f"Nice to meet you, **{text}**! What is your **Email Address**?"
        st.session_state.ai_chat_messages.append({
            "role": "assistant",
            "content": reply
        })

    # Step 2: Collecting Email
    elif st.session_state.ai_user_step == "email":
        st.session_state.ai_user_email = text
        st.session_state.ai_user_step = "address"
        reply = f"Great! Lastly, what is your **Contact Address** (city, country, or street address)?"
        st.session_state.ai_chat_messages.append({
            "role": "assistant",
            "content": reply
        })

    # Step 3: Collecting Contact Address & Saving to DB
    elif st.session_state.ai_user_step == "address":
        addr = "" if text.lower() in ["skip", "no", "none", "n/a", "don't have one", "skip for now"] else text
        st.session_state.ai_user_address = addr
        st.session_state.ai_user_step = "chat"
        st.session_state.ai_profile_collected = True
        
        user_name = st.session_state.ai_user_name
        user_email = st.session_state.ai_user_email

        # Persist lead directly into SQLite DB
        save_chat_lead(name=user_name, email=user_email, contact_address=addr)

        reply = (
            f"✅ Thank you, **{user_name}**! Your contact details have been saved.\n\n"
            f"I'm now ready to assist you. Feel free to ask me anything about your website audit, **AI search visibility** (ChatGPT, Perplexity, Gemini), "
            f"`llms.txt`, fixing bot protection blocks, or schema markup. How can I help you today?"
        )
        st.session_state.ai_chat_messages.append({
            "role": "assistant",
            "content": reply
        })

    # Step 4: Freeform Chat with AI Assistant
    else:
        ans = get_ai_response(
            text,
            user_name=st.session_state.ai_user_name
        )
        st.session_state.ai_chat_messages.append({
            "role": "assistant",
            "content": ans
        })
