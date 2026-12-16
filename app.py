import os, time, json, validators, sys, asyncio, html as _html
import streamlit as st
from dotenv import load_dotenv
from urllib.parse import urlparse, quote
load_dotenv()

# Suppress harmless Windows asyncio ConnectionResetError (WinError 10054) on client disconnect/refresh
if sys.platform == "win32":
    try:
        from asyncio.proactor_events import _ProactorBasePipeTransport
        _orig_call_connection_lost = _ProactorBasePipeTransport._call_connection_lost

        def _silenced_call_connection_lost(self, exc=None):
            try:
                _orig_call_connection_lost(self, exc)
            except Exception:
                pass

        _ProactorBasePipeTransport._call_connection_lost = _silenced_call_connection_lost
    except Exception:
        pass

    try:
        def _silence_win_asyncio_err(loop, context):
            exc = context.get("exception")
            msg = str(context.get("message", ""))
            if isinstance(exc, (ConnectionResetError, BrokenPipeError, ConnectionAbortedError, OSError)):
                return
            if "10054" in str(exc) or "10054" in msg or "_call_connection_lost" in msg:
                return
            loop.default_exception_handler(context)

        try:
            _loop = asyncio.get_event_loop_policy().get_event_loop()
            if _loop and not _loop.is_closed():
                _loop.set_exception_handler(_silence_win_asyncio_err)
        except Exception:
            pass
    except Exception:
        pass


from core import run_audit
from utils.storage import save_audit, get_recent_audits, get_audit_by_id, get_stats, export_csv, _report_to_dict
from utils.storage import create_user, get_user_by_email, update_user_password, get_all_users, update_user_role, delete_user, get_chat_leads
from utils.auth import hash_password, verify_password, generate_temp_password, send_forgot_password_email
from utils.pdf_export import generate_pdf
from itsdangerous import URLSafeTimedSerializer
from cms_pages import CMS_PAGES_DATA
from core.ai_support import render_ai_support_widget, init_ai_support_state

AUTH_SECRET_KEY = os.environ.get("AUTH_SECRET_KEY", "seo_audit_secure_session_secret_2026")
_serializer = URLSafeTimedSerializer(AUTH_SECRET_KEY)

def make_session_token(email: str) -> str:
    """Generate a cryptographically signed session token for persistent login."""
    return _serializer.dumps({"email": email})

def decode_session_token(token: str, max_age_days: int = 30):
    """Decode and verify session token. Returns payload dict or None if invalid/expired."""
    if not token:
        return None
    try:
        return _serializer.loads(token, max_age=max_age_days * 86400)
    except Exception:
        return None


def _get_active_session_token() -> str:
    """Return active signed session token for the logged-in user, or empty string."""
    user = st.session_state.get("user")
    if not user:
        return ""
    tok = st.session_state.get("session_token") or st.query_params.get("session") or ""
    if not tok or not decode_session_token(tok):
        tok = make_session_token(user["email"])
    st.session_state["session_token"] = tok
    return tok


def _nav_href(page_slug: str) -> str:
    """Build internal navigation href that preserves the logged-in session token."""
    tok = _get_active_session_token()
    if tok:
        return f"?page={page_slug}&session={quote(tok, safe='')}"
    return f"?page={page_slug}"

st.set_page_config(page_title="GEO Readiness Audit", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

@st.cache_resource
def install_playwright():
    """Ensure Playwright browsers are installed on Streamlit Cloud."""
    import subprocess
    try:
        subprocess.run(["playwright", "install", "chromium"], check=True)
    except Exception as e:
        print(f"Failed to install Playwright chromium: {e}")

install_playwright()

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,100..1000;1,9..40,100..1000&family=Syne:wght@400;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;}
#MainMenu,footer[data-testid="stFooter"],header,[data-testid="stHeader"],[data-testid="stToolbar"],.stAppHeader{visibility:hidden;display:none!important;height:0!important;min-height:0!important;margin:0!important;padding:0!important;}

/* Remove style containers from layout flow so they don't introduce flexbox gaps */
div[data-testid="stElementContainer"]:has(style),
div[data-testid="element-container"]:has(style),
.element-container:has(style),
.stMarkdown:has(style) {
    display: none !important;
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
}

/* Hide default Streamlit Sidebar completely so Header and Footer are 100% full width */
[data-testid="stSidebar"],
section[data-testid="stSidebar"],
[data-testid="collapsedControl"] {
    display: none !important;
    width: 0 !important;
    height: 0 !important;
    visibility: hidden !important;
}

/* Remove all Streamlit default 5rem/6rem padding & spacing */
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
.main,
section.main {
    padding: 0 !important;
    margin: 0 !important;
}

.stMainBlockContainer,
[data-testid="stMainBlockContainer"],
.block-container,
div[data-testid="stAppViewBlockContainer"],
[data-testid="stAppViewContainer"] > .main .block-container,
.main .block-container {
    max-width: 100% !important;
    width: 100% !important;
    padding: 0 !important;
    padding-top: 0 !important;
    padding-bottom: 0 !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
    margin: 0 !important;
}

/* Eliminate gap on landing page vertical containers */
[data-testid="stVerticalBlock"]:has(.lp-page),
[data-testid="stVerticalBlockBorderWrapper"]:has(.lp-page) {
    gap: 0 !important;
}

@media (min-width: 576px) {
    .stMainBlockContainer,
    [data-testid="stMainBlockContainer"],
    .block-container,
    div[data-testid="stAppViewBlockContainer"] {
        padding-left: 0 !important;
        padding-right: 0 !important;
        padding-top: 0 !important;
        padding-bottom: 0 !important;
    }
}

/* Hero */
.hero-badge{display:inline-block;font-family:'Syne',sans-serif;font-size:10px;font-weight:700;
 letter-spacing:.2em;text-transform:uppercase;color:#c84b2f;border:1.5px solid #c84b2f;
 padding:4px 12px;border-radius:2px;margin-bottom:14px;}
.hero-title{font-family:'Syne',sans-serif;font-size:2.4rem;font-weight:800;line-height:1.08;
 letter-spacing:-.02em;color:#0d0d0d;margin-bottom:8px;}
.hero-title em{font-style:italic;color:#c84b2f;}
.hero-sub{font-size:.95rem;color:#6b6660;line-height:1.65;max-width:560px;}

/* Score banner */
.score-banner{background:#0d0d0d;color:#fff;border-radius:10px;padding:1.6rem 2rem;
 display:flex;align-items:center;gap:2rem;margin-bottom:1.5rem;flex-wrap:wrap;}
.score-big{font-family:'Syne',sans-serif;font-size:4rem;font-weight:800;line-height:1;}
.score-right{display:flex;flex-direction:column;gap:4px;}
.score-eye{font-size:10px;letter-spacing:.15em;text-transform:uppercase;opacity:.5;}
.sg-r{font-family:'Syne',sans-serif;font-size:1.25rem;font-weight:700;color:#e07060;}
.sg-a{font-family:'Syne',sans-serif;font-size:1.25rem;font-weight:700;color:#e0b860;}
.sg-g{font-family:'Syne',sans-serif;font-size:1.25rem;font-weight:700;color:#60c890;}
.score-sub{font-size:.82rem;opacity:.5;margin-top:2px;}
/* Two score pills */
.score-pair{display:flex;gap:12px;flex-wrap:wrap;}
.score-pill-box{background:rgba(255,255,255,.08);border-radius:8px;padding:.8rem 1.2rem;text-align:center;min-width:100px;}
.pill-num{font-family:'Syne',sans-serif;font-size:1.8rem;font-weight:800;line-height:1;}
.pill-label{font-size:10px;letter-spacing:.1em;text-transform:uppercase;opacity:.55;margin-top:2px;}

/* Section label */
.sec-label{font-family:'Syne',sans-serif;font-size:10px;font-weight:700;letter-spacing:.15em;
 text-transform:uppercase;color:#9a9285;border-bottom:1px solid rgba(13,13,13,.1);
 padding-bottom:8px;margin:1.6rem 0 .9rem;}

/* Insight card */
.ins-card{background:#fff;border:1.5px solid rgba(13,13,13,.1);border-radius:8px;
 padding:1rem 1.2rem;margin-bottom:9px;display:flex;gap:12px;align-items:flex-start;}
.ins-title{font-weight:500;font-size:.88rem;color:#0d0d0d;margin-bottom:3px;}
.ins-found{font-size:.82rem;color:#4a4540;line-height:1.55;margin-bottom:4px;}
.ins-impact{font-size:.78rem;color:#9a9285;line-height:1.5;font-style:italic;}

/* Check card */
.chk-card{background:#fff;border:1.5px solid rgba(13,13,13,.08);border-radius:8px;
 padding:1.1rem 1.3rem;margin-bottom:10px;border-left:4px solid var(--cc,#ccc);}
.chk-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;}
.chk-name{font-family:'Syne',sans-serif;font-size:.87rem;font-weight:700;color:#0d0d0d;}
.chk-badge{font-family:'Syne',sans-serif;font-size:11px;font-weight:700;
 padding:2px 10px;border-radius:3px;background:var(--cc-bg,#f0f0f0);color:var(--cc,#555);}
.chip{font-size:10px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;padding:2px 8px;border-radius:2px;}
.chip-f{background:#fde8e5;color:#c84b2f;}.chip-w{background:#fdf3e0;color:#b07010;}.chip-p{background:#e4f5ec;color:#1a7a45;}
.found-box{font-size:.83rem;color:#3a3530;line-height:1.6;padding:8px 10px;background:#f5f2ec;border-radius:4px;margin-bottom:8px;}
.impact-box{font-size:.8rem;color:#6b6660;line-height:1.55;margin-bottom:8px;}
.fix-box{border:1.5px solid rgba(42,138,94,.25);background:#f0faf5;border-radius:6px;padding:10px 12px;}
.fix-lbl{font-family:'Syne',sans-serif;font-size:9px;font-weight:700;letter-spacing:.15em;
 text-transform:uppercase;color:#2a8a5e;margin-bottom:5px;}
.fix-txt{font-size:.81rem;color:#1a4a35;line-height:1.6;}
/* Effort badges */
.effort-q{background:#e8f4ff;color:#1a5fa8;font-size:9px;font-weight:700;letter-spacing:.08em;
 padding:2px 7px;border-radius:2px;text-transform:uppercase;}
.effort-m{background:#fff3e0;color:#8a5a00;font-size:9px;font-weight:700;letter-spacing:.08em;
 padding:2px 7px;border-radius:2px;text-transform:uppercase;}
.effort-c{background:#fce8f3;color:#8a0060;font-size:9px;font-weight:700;letter-spacing:.08em;
 padding:2px 7px;border-radius:2px;text-transform:uppercase;}

/* Stats row */
.stat-box{background:#fff;border:1.5px solid rgba(13,13,13,.08);border-radius:6px;
 padding:9px 12px;margin-bottom:7px;display:flex;justify-content:space-between;align-items:center;}
.stat-val{font-family:'Syne',sans-serif;font-size:1.1rem;font-weight:800;}

/* CTA */
.cta-block{background:#0d0d0d;border-radius:10px;padding:2.2rem 2rem;text-align:center;color:#fff;margin-top:2rem;}
.cta-eye{font-size:10px;letter-spacing:.18em;text-transform:uppercase;opacity:.45;margin-bottom:8px;font-family:'Syne',sans-serif;}
.cta-h{font-family:'Syne',sans-serif;font-size:1.5rem;font-weight:800;margin-bottom:7px;}
.cta-s{font-size:.88rem;opacity:.6;line-height:1.65;max-width:420px;margin:0 auto 1.6rem;}

/* Buttons */
div.stButton>button{font-family:'Syne',sans-serif!important;font-weight:700!important;
 letter-spacing:.06em!important;text-transform:uppercase!important;border-radius:4px!important;}
div.stButton>button[kind="primary"]{background:#0d0d0d!important;color:#fff!important;border:none!important;}
div.stButton>button[kind="primary"]:hover{background:#c84b2f!important;}
div.stButton>button[kind="secondary"]{background:transparent!important;color:#0d0d0d!important;border:1.5px solid rgba(13,13,13,.25)!important;}
.stProgress>div>div>div{background-color:#c84b2f!important;}
/* ── Landing Page (Figma Exact Match) ─────────────────────────────────────── */
.lp-page{background:#ffffff;width:100%;margin:0;padding-bottom:0;box-sizing:border-box;font-family:'DM Sans',sans-serif;}

/* Nav */
.lp-nav{display:flex!important;visibility:visible!important;align-items:center;justify-content:space-between;padding:14px 44px;background:#ffffff!important;border-bottom:1px solid #E5E7EB;position:sticky;top:0;z-index:9999;width:100%;box-sizing:border-box;}
.lp-nav a, .lp-nav a:visited, .lp-nav a:hover, .lp-nav a:active{text-decoration:none!important;}
.lp-brand{display:flex;align-items:center;gap:10px;text-decoration:none!important;}
.ve-logo-text-block{display:flex;flex-direction:column;line-height:1.05;}
.ve-logo-title{font-family:'DM Sans',sans-serif;font-size:14.5px;font-weight:800;color:#111827!important;letter-spacing:-0.01em;}
.ve-reg{font-size:9.5px;vertical-align:super;font-weight:700;margin-left:1px;}
.ve-logo-tagline{font-family:'DM Sans',sans-serif;font-size:8px;font-weight:600;color:#6B7280!important;letter-spacing:0.04em;text-transform:uppercase;margin-top:2px;}
.ve-logo-badge{width:34px;height:34px;background:#00D2B4;border-radius:8px;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 6px rgba(0,210,180,0.25);}

.lp-nav-menu{display:flex;align-items:center;gap:22px;}
.lp-nav-item{font-family:'DM Sans',sans-serif;font-size:13.5px;font-weight:600;color:#1F2937!important;text-decoration:none!important;transition:color .2s;white-space:nowrap;}
.lp-nav-item:hover{color:#00D2B4!important;}

.lp-get-started-btn{display:inline-flex;align-items:center;justify-content:center;background:#4DEEEA;color:#0B2320!important;font-family:'DM Sans',sans-serif;font-weight:700;font-size:13.5px;padding:7px 20px;border-radius:9999px;text-decoration:none!important;border:none;cursor:pointer;transition:all .2s ease;box-shadow:0 2px 8px rgba(77,238,234,0.3);white-space:nowrap;margin-left:4px;}
.lp-get-started-btn:hover{background:#38DEC8;transform:translateY(-1px);box-shadow:0 4px 12px rgba(77,238,234,0.4);color:#0B2320!important;}

.lp-nav-right{display:flex;align-items:center;gap:10px;}
.lp-nav-btn{display:inline-flex;align-items:center;gap:7px;background:#ffffff;border:1.5px solid #1E293B;border-radius:9999px;padding:6.5px 16px;font-family:'DM Sans',sans-serif;font-weight:600;font-size:13px;color:#0F172A!important;text-decoration:none!important;transition:all .2s ease;white-space:nowrap;}
.lp-nav-btn svg{width:14px;height:14px;color:#0F172A;flex-shrink:0;transition:transform .2s ease;}
.lp-nav-btn:hover{background:#0F172A;color:#FFFFFF!important;border-color:#0F172A;transform:translateY(-1px);box-shadow:0 2px 8px rgba(15,23,42,0.15);}
.lp-nav-btn:hover svg{color:#FFFFFF;transform:scale(1.08);}

/* Hero round frame */
.lp-hero-card-top{background:#F1F1F1;border-top-left-radius:28px;border-top-right-radius:28px;width:calc(100% - 48px);max-width:1360px;margin:20px auto 0;padding:76px 30px 0;text-align:center;box-sizing:border-box;}
.lp-hero-card-top h1{font-family:'DM Sans',sans-serif;font-size:2.75rem;font-weight:700;color:#111827;line-height:1.15;margin:0 0 16px;letter-spacing:-0.02em;}
.lp-hero-card-top .lp-hero-desc{font-family:'DM Sans',sans-serif;font-size:0.98rem;color:#4B5563;line-height:1.65;max-width:620px;margin:0 auto 28px;}

.lp-hero-form{background:#F1F1F1;width:calc(100% - 48px);max-width:1360px;margin:0 auto;padding:0 30px;text-align:center;box-sizing:border-box;}
.lp-hero-form-inner{max-width:660px;margin:0 auto;}

div[data-testid="stForm"],
form[data-testid="stForm"],
.stForm{background:transparent!important;border:none!important;box-shadow:none!important;padding:0!important;max-width:660px!important;margin:0 auto!important;width:100%!important;}

.lp-hero-form div[data-baseweb="input"],
.lp-hero-form .stTextInput > div > div,
div[data-testid="stForm"] div[data-baseweb="input"],
div[data-testid="stForm"] .stTextInput > div > div{background:#ffffff!important;border:1px solid #E2E8F0!important;border-radius:9999px!important;height:48px!important;box-shadow:none!important;}

.lp-hero-form input,
div[data-testid="stForm"] input{font-family:'DM Sans',sans-serif!important;font-size:14.5px!important;color:#1E293B!important;padding-right:16px!important;}

div[data-testid="stForm"] div[data-testid="stHorizontalBlock"]:first-of-type div[data-testid="column"]:first-child input{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%2394A3B8' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='10'/%3E%3Cline x1='2' y1='12' x2='22' y2='12'/%3E%3Cpath d='M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1 4-10z'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:16px center!important;padding-left:44px!important;}

div[data-testid="stForm"] div[data-testid="stHorizontalBlock"]:first-of-type div[data-testid="column"]:last-child input{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%2394A3B8' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='20' height='16' x='2' y='4' rx='2'/%3E%3Cpath d='m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:16px center!important;padding-left:44px!important;}

.lp-keyword-row input,
div[data-testid="stForm"] div[data-testid="stHorizontalBlock"]:nth-of-type(2) input,
div[data-testid="stForm"] input[placeholder*="Keyword"],
div[data-testid="stForm"] input[placeholder*="keyword"]{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%2394A3B8' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cline x1='21' y1='21' x2='16.65' y2='16.65'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:16px center!important;padding-left:44px!important;}

.lp-options-box{background:#ffffff;border:1px solid #E2E8F0;border-radius:18px;padding:8px 18px;margin:8px auto 10px;display:flex;justify-content:center;align-items:center;flex-wrap:wrap;gap:16px;}
.lp-options-box .stCheckbox label span{font-family:'DM Sans',sans-serif!important;font-size:0.83rem!important;color:#4B5563!important;font-weight:500!important;}

.lp-input-err{font-family:'DM Sans',sans-serif;font-size:12px;color:#DC2626;text-align:left;padding-left:14px;margin-top:4px;margin-bottom:2px;font-weight:500;line-height:1.3;}

div[data-testid="stForm"] button[kind="primaryFormSubmit"],
div[data-testid="stForm"] button[kind="secondaryFormSubmit"],
div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] button{background:#D9DCE1!important;color:#4A5568!important;font-family:'DM Sans',sans-serif!important;font-weight:600!important;font-size:0.95rem!important;border-radius:9999px!important;border:none!important;height:48px!important;width:100%!important;max-width:660px!important;margin:8px auto 0!important;display:flex!important;align-items:center!important;justify-content:center!important;transition:all .2s ease!important;}

div[data-testid="stForm"] button[kind="primaryFormSubmit"]:hover,
div[data-testid="stForm"] button[kind="secondaryFormSubmit"]:hover,
div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] button:hover{background:#4DEEEA!important;color:#0B2320!important;box-shadow:0 4px 14px rgba(77,238,234,0.35)!important;transform:translateY(-1px)!important;}

.lp-hero-card-bot{background:#F1F1F1;border-bottom-left-radius:28px;border-bottom-right-radius:28px;width:calc(100% - 48px);max-width:1360px;margin:0 auto;padding:16px 30px 64px;text-align:center;box-sizing:border-box;}

/* Platforms row */
.lp-platforms{display:flex;align-items:center;justify-content:center;gap:20px;flex-wrap:wrap;padding:0;border-top:none;}
.lp-platforms-label{font-family:'DM Sans',sans-serif;font-size:0.84rem;color:#6B7280;font-weight:500;}
.lp-platform{display:inline-flex;align-items:center;gap:6px;font-family:'DM Sans',sans-serif;font-size:0.86rem;color:#374151;font-weight:600;}
.lp-platform-icon{width:16px;height:16px;display:inline-flex;align-items:center;justify-content:center;}

/* How it works */
.lp-how{max-width:1120px;margin:90px auto;padding:0 30px;text-align:center;}
.lp-how h2{font-family:'DM Sans',sans-serif;font-size:2.5rem;font-weight:800;color:#111827;margin:0 0 12px;letter-spacing:-0.02em;text-align:center!important;}
.lp-how-desc{font-family:'DM Sans',sans-serif;font-size:1rem;color:#4B5563;line-height:1.65;max-width:680px;margin:0 auto 52px!important;text-align:center!important;}
.lp-steps-row{display:flex;gap:16px;position:relative;justify-content:center;flex-wrap:wrap;}
.lp-steps-line{position:absolute;top:22px;left:calc(12.5% + 22px);right:calc(12.5% + 22px);height:2px;background:#CBD5E1;z-index:0;}
.lp-step-item{flex:1;min-width:220px;max-width:260px;position:relative;z-index:1;}
.lp-step-circle{width:44px;height:44px;border-radius:50%;background:#ffffff;border:2px solid #94A3B8;display:flex;align-items:center;justify-content:center;font-family:'DM Sans',sans-serif;font-size:.88rem;font-weight:700;color:#334155;margin:0 auto 20px;box-shadow:0 2px 5px rgba(0,0,0,0.06);}
.lp-step-card{background:#F1F5F9;border:1.5px solid #E2E8F0;border-radius:18px;padding:26px 22px;text-align:center!important;min-height:150px;}
.lp-step-card h3{font-family:'DM Sans',sans-serif;font-size:1.02rem;font-weight:700;color:#111827;margin:0 0 8px;text-align:center!important;}
.lp-step-card p{font-family:'DM Sans',sans-serif;font-size:.86rem;color:#4B5563;line-height:1.55;margin:0;text-align:center!important;}

/* FAQ Accordion */
.lp-faq{max-width:880px;margin:90px auto;padding:0 30px;text-align:center;}
.lp-faq h2{font-family:'DM Sans',sans-serif;font-size:2.5rem;font-weight:800;color:#111827;margin:0 0 12px;letter-spacing:-0.02em;}
.lp-faq-desc{font-family:'DM Sans',sans-serif;font-size:1rem;color:#4B5563;line-height:1.65;margin:0 auto 44px;}
details.lp-faq-item{border:1.5px solid #E2E8F0;border-radius:14px;margin-bottom:12px;background:#F8FAFC;text-align:left;overflow:hidden;transition:all .2s ease;cursor:pointer;}
details.lp-faq-item[open]{background:#ffffff;border-color:#CBD5E1;box-shadow:0 4px 16px rgba(0,0,0,0.04);}
summary.lp-faq-q{display:flex;align-items:center;justify-content:space-between;padding:18px 24px;font-family:'DM Sans',sans-serif;font-size:1.02rem;font-weight:600;color:#111827;cursor:pointer;list-style:none;user-select:none;}
summary.lp-faq-q::-webkit-details-marker{display:none;}
summary.lp-faq-q::marker{display:none;}
.lp-faq-chevron{display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;color:#94A3B8;transition:transform .25s ease;}
details.lp-faq-item[open] .lp-faq-chevron{transform:rotate(180deg);color:#1E293B;}
.lp-faq-a{padding:0 24px 20px;font-family:'DM Sans',sans-serif;font-size:.93rem;color:#4B5563;line-height:1.65;border-top:1px solid #F1F5F9;padding-top:14px;animation:lp-faq-fade .3s ease;}
@keyframes lp-faq-fade{from{opacity:0;transform:translateY(-6px);}to{opacity:1;transform:translateY(0);}}

/* CTA block (Matching Figma frame) */
.lp-cta-block{background:#F1F1F1;border-radius:28px;width:calc(100% - 48px);max-width:1360px;margin:60px auto 90px;padding:80px 30px 70px;text-align:center;position:relative;border:none;box-shadow:none;box-sizing:border-box;}
.lp-cta-block h2{font-family:'DM Sans',sans-serif;font-size:2.6rem;font-weight:700;color:#111827;margin:0 0 16px;letter-spacing:-0.02em;}
.lp-cta-block p{font-family:'DM Sans',sans-serif;font-size:1.02rem;color:#4B5563;line-height:1.65;max-width:660px;margin:0 auto 36px;}
.lp-cta-btn{display:inline-flex;align-items:center;justify-content:center;background:#4DEEEA;color:#0B2320!important;font-family:'DM Sans',sans-serif;font-weight:700;font-size:14px;padding:12px 36px;border-radius:9999px;text-decoration:none!important;border:none;cursor:pointer;transition:all .2s ease;box-shadow:0 2px 8px rgba(77,238,234,0.3);}
.lp-cta-btn:hover{background:#38DEC8;transform:translateY(-1px);box-shadow:0 4px 12px rgba(77,238,234,0.4);color:#0B2320!important;}

/* Footer (Matching Figma dark footer) */
.lp-footer-dark{display:block!important;visibility:visible!important;background:#0B0D13;padding:80px 44px 40px;margin-top:0;width:100%;box-sizing:border-box;}
.lp-footer-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));max-width:1280px;margin:0 auto;gap:36px;}
@media (min-width: 992px) {
  .lp-footer-grid{grid-template-columns:1fr 1.2fr 1fr 1fr 1.4fr;}
}
.lp-footer-col h4{font-family:'DM Sans',sans-serif;font-size:.95rem;font-weight:700;color:#FFFFFF;margin:0 0 20px;letter-spacing:0.01em;}
.lp-footer-col a{display:block;font-family:'DM Sans',sans-serif;font-size:.88rem;color:#94A3B8;text-decoration:none!important;margin-bottom:11px;transition:color .2s;}
.lp-footer-col a:hover{color:#4DEEEA;}
.lp-footer-social{display:flex;gap:10px;margin-top:12px;margin-bottom:24px;flex-wrap:wrap;}
.lp-footer-social a{width:34px;height:34px;border-radius:50%;border:1px solid rgba(255,255,255,0.25);display:flex;align-items:center;justify-content:center;color:#FFFFFF;font-size:.85rem;text-decoration:none!important;transition:all .2s ease;}
.lp-footer-social a:hover{border-color:#4DEEEA;color:#4DEEEA;transform:translateY(-1px);}
.lp-footer-badges{display:flex;flex-direction:column;gap:10px;margin-top:12px;}
.lp-badges-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap;}
.lp-badge-item{display:inline-flex;align-items:center;justify-content:center;border-radius:4px;font-family:'DM Sans',sans-serif;font-weight:700;font-size:10px;text-align:center;box-sizing:border-box;}
.lp-badge-gdpr{background:#FFFFFF;color:#1E293B;padding:4px 8px;border:1px solid #CBD5E1;font-size:9.5px;}
.lp-badge-iso-blue{background:#005EA6;color:#FFFFFF;padding:4px 8px;font-size:9.5px;}
.lp-badge-iso-red{background:#D92D20;color:#FFFFFF;padding:4px 8px;font-size:9.5px;}
.lp-badge-cmmi{background:#111827;border:1px solid rgba(255,255,255,0.15);color:#E2E8F0;padding:6px 14px;border-radius:4px;font-size:10.5px;letter-spacing:0.04em;}
.lp-footer-copy{text-align:center;padding:32px 40px 0;border-top:1px solid #1E293B;margin-top:60px;max-width:1280px;margin-left:auto;margin-right:auto;}
.lp-footer-copy p{font-family:'DM Sans',sans-serif;font-size:.78rem;color:#64748B;line-height:1.6;margin:0 0 6px;}

/* Streamlit Hero Form & Inputs (Figma node 126-907) */
.lp-hero-form{background:#F1F1F1;width:calc(100% - 48px);max-width:1360px;margin:0 auto;padding:0 30px;text-align:center;box-sizing:border-box;}
.lp-hero-form-inner{max-width:680px;margin:0 auto;}
div[data-testid="stForm"],
.stForm,
div[data-testid="stForm"] > div{background:transparent!important;border:none!important;box-shadow:none!important;padding:0!important;}
.lp-hero-form div[data-baseweb="input"],
.lp-hero-form .stTextInput > div > div{background:#ffffff!important;border:1px solid #E2E8F0!important;border-radius:9999px!important;height:52px!important;box-shadow:none!important;}
.lp-hero-form input{font-family:'DM Sans',sans-serif!important;font-size:14.5px!important;color:#1E293B!important;}
.lp-hero-form div[data-testid="column"]:first-child input{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%2394A3B8' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='10'/%3E%3Cline x1='2' y1='12' x2='22' y2='12'/%3E%3Cpath d='M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:18px center!important;padding-left:46px!important;}
.lp-hero-form div[data-testid="column"]:last-child input{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%2394A3B8' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='20' height='16' x='2' y='4' rx='2'/%3E%3Cpath d='m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:18px center!important;padding-left:46px!important;}
.lp-hero-form button[kind="primaryFormSubmit"],
.lp-hero-form div[data-testid="stFormSubmitButton"] button{background:#D9DCE1!important;color:#4A5568!important;font-family:'DM Sans',sans-serif!important;font-weight:600!important;font-size:0.95rem!important;border-radius:9999px!important;border:none!important;height:50px!important;width:100%!important;max-width:680px!important;margin:8px auto 0!important;display:flex!important;align-items:center!important;justify-content:center!important;transition:all .2s ease!important;}
.lp-hero-form button[kind="primaryFormSubmit"]:hover,
.lp-hero-form div[data-testid="stFormSubmitButton"] button:hover{background:#4DEEEA!important;color:#0B2320!important;box-shadow:0 4px 14px rgba(77,238,234,0.35)!important;transform:translateY(-1px)!important;}

/* Hero Result Card Layout (Figma node 126-983) */
.lp-hero-result-card{background:#F1F1F1;border-radius:32px;width:calc(100% - 48px);max-width:1360px;margin:0 auto 40px;padding:36px 40px;box-sizing:border-box;}
.lp-hero-result-top{display:grid;grid-template-columns:300px 1fr 180px;gap:28px;align-items:center;background:#FFFFFF;border-radius:20px;padding:24px 28px;box-shadow:0 2px 8px rgba(0,0,0,0.03);}
@media(max-width:960px){.lp-hero-result-top{grid-template-columns:1fr;}}
.lp-preview-thumb{width:100%;height:175px;border-radius:12px;background:linear-gradient(135deg, #1E293B, #0F172A);overflow:hidden;position:relative;border:1px solid #E2E8F0;display:flex;flex-direction:column;justify-content:center;align-items:center;color:#FFFFFF;text-align:center;padding:16px;box-sizing:border-box;}
.lp-preview-thumb-tag{background:#4DEEEA;color:#0B2320;font-size:11px;font-weight:700;padding:4px 10px;border-radius:9999px;margin-bottom:8px;}
.lp-preview-thumb-domain{font-size:14px;font-weight:700;color:#FFFFFF;}
.lp-result-info h3{font-family:'DM Sans',sans-serif;font-size:1.55rem;font-weight:800;color:#111827;margin:0 0 4px;letter-spacing:-0.01em;}
.lp-result-domain{font-family:'DM Sans',sans-serif;font-size:0.92rem;color:#64748B;margin-bottom:12px;}
.lp-result-summary{font-family:'DM Sans',sans-serif;font-size:0.95rem;color:#4B5563;line-height:1.55;margin-bottom:18px;}
.lp-result-actions{display:flex;align-items:center;gap:10px;flex-wrap:wrap;}
.lp-icon-btn{width:40px;height:40px;border-radius:50%;border:1px solid #E2E8F0;background:#FFFFFF;display:inline-flex;align-items:center;justify-content:center;color:#475569;cursor:pointer;transition:all 0.2s ease;text-decoration:none!important;}
.lp-icon-btn:hover{border-color:#0284C7;color:#0284C7;transform:translateY(-1px);}
.lp-btn-new-analysis{background:#111827;color:#FFFFFF!important;font-family:'DM Sans',sans-serif;font-weight:700;font-size:0.9rem;padding:9px 20px;border-radius:9999px;border:none;display:inline-flex;align-items:center;gap:8px;cursor:pointer;text-decoration:none!important;transition:all 0.2s ease;}
.lp-btn-new-analysis:hover{background:#0284C7;transform:translateY(-1px);}
.lp-donut-wrap{text-align:center;}
.lp-donut-circle{position:relative;width:120px;height:120px;margin:0 auto 8px;}
.lp-donut-val{position:absolute;top:50%;left:50%;transform:translate(-50%, -50%);font-family:'DM Sans',sans-serif;font-size:2rem;font-weight:800;color:#111827;}
.lp-donut-label{font-family:'DM Sans',sans-serif;font-size:0.88rem;color:#64748B;font-weight:500;}
.lp-subscores-grid{display:grid;grid-template-columns:repeat(5, 1fr);gap:16px;margin-top:20px;}
@media(max-width:800px){.lp-subscores-grid{grid-template-columns:repeat(2, 1fr);}}
.lp-subscore-card{background:#FFFFFF;border-radius:16px;padding:22px 20px;text-align:left;box-shadow:0 1px 3px rgba(0,0,0,0.03);}
.lp-subscore-val{font-family:'DM Sans',sans-serif;font-size:1.85rem;font-weight:800;color:#111827;line-height:1.1;margin-bottom:6px;}
.lp-subscore-lbl{font-family:'DM Sans',sans-serif;font-size:0.9rem;color:#64748B;font-weight:500;}
.lp-crawl-box{background:#FFFFFF;border-radius:20px;padding:26px 28px;margin-top:20px;text-align:left;box-shadow:0 1px 3px rgba(0,0,0,0.03);}
.lp-crawl-hdr{display:flex;align-items:center;justify-content:space-between;margin-bottom:18px;}
.lp-crawl-hdr h4{font-family:'DM Sans',sans-serif;font-size:1.2rem;font-weight:800;color:#111827;margin:0;}
.lp-crawl-hdr a{font-family:'DM Sans',sans-serif;font-size:0.92rem;font-weight:600;color:#0284C7;text-decoration:underline;}
.lp-crawl-stats-row{display:grid;grid-template-columns:repeat(3, 1fr);gap:16px;margin-bottom:20px;}
@media(max-width:700px){.lp-crawl-stats-row{grid-template-columns:1fr;}}
.lp-crawl-stat-item{background:#F8FAFC;border-radius:14px;padding:18px 20px;}
.lp-crawl-stat-val{font-family:'DM Sans',sans-serif;font-size:1.65rem;font-weight:800;color:#111827;margin-bottom:4px;}
.lp-crawl-stat-lbl{font-family:'DM Sans',sans-serif;font-size:0.88rem;color:#64748B;}
.lp-crawl-tags-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;}
.lp-crawl-pill{display:inline-flex;align-items:center;gap:6px;background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:9999px;padding:6px 14px;font-family:'DM Sans',sans-serif;font-size:0.88rem;font-weight:600;color:#1E293B;}
.lp-crawl-pill.ok{border-color:#6EE7B7;color:#065F46;background:#ECFDF5;}
.lp-crawl-pill.fail{border-color:#FDA4AF;color:#9F1239;background:#FFF1F2;}

/* Auth Page Card (matching Home page aesthetic) */
.lp-auth-wrap{min-height:calc(100vh - 220px);display:flex;align-items:center;justify-content:center;padding:50px 20px;background:#ffffff;}
.lp-auth-card{background:#F1F1F1;border-radius:28px;width:100%;max-width:580px;margin:20px auto 40px;padding:48px 40px;box-sizing:border-box;text-align:center;}
.lp-auth-card h2{font-family:'DM Sans',sans-serif;font-size:2.2rem;font-weight:800;color:#111827;margin:0 0 10px;letter-spacing:-0.02em;}
.lp-auth-card p{font-family:'DM Sans',sans-serif;font-size:.95rem;color:#4B5563;line-height:1.55;margin:0 auto 28px;}
.lp-auth-card div[data-baseweb="input"],
.lp-auth-card .stTextInput > div > div{background:#ffffff!important;border:1px solid #E2E8F0!important;border-radius:12px!important;height:48px!important;padding:0 14px!important;}
.lp-auth-card input{font-family:'DM Sans',sans-serif!important;font-size:14.5px!important;color:#1E293B!important;}
.lp-auth-card button[kind="primary"],
.lp-auth-card div.stButton > button[kind="primary"]{background:#4DEEEA!important;color:#0B2320!important;font-family:'DM Sans',sans-serif!important;font-weight:700!important;font-size:.95rem!important;border-radius:9999px!important;border:none!important;height:46px!important;box-shadow:0 2px 8px rgba(77,238,234,0.3)!important;}
.lp-auth-card button[kind="primary"]:hover{background:#38DEC8!important;transform:translateY(-1px)!important;}

/* Progressing Card (Image 1) */
.lp-prog-card{background:#FFFFFF;border-radius:24px;padding:32px 36px;max-width:580px;margin:20px auto 40px;box-shadow:0 4px 24px rgba(0,0,0,0.04);box-sizing:border-box;}
.lp-prog-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:4px;}
.lp-prog-brand{display:flex;align-items:center;gap:12px;}
.lp-prog-badge{width:38px;height:38px;border-radius:10px;background:#00C2CB;display:flex;align-items:center;justify-content:center;}
.lp-prog-sub{font-family:'DM Sans',sans-serif;font-size:11px;font-weight:700;color:#94A3B8;letter-spacing:0.06em;}
.lp-prog-domain{font-family:'DM Sans',sans-serif;font-size:16px;font-weight:700;color:#111827;}
.lp-prog-pct{font-family:'DM Sans',sans-serif;font-size:32px;font-weight:800;color:#111827;display:flex;align-items:baseline;gap:2px;}
.lp-prog-pct-sym{font-size:18px;font-weight:600;color:#94A3B8;}
.lp-prog-track{height:8px;background:#EEF2F6;border-radius:9999px;margin:22px 0 24px;overflow:hidden;position:relative;}
.lp-prog-fill{height:100%;background:#111827;border-radius:9999px;transition:width 0.35s ease;}
.lp-prog-steps-list{display:flex;flex-direction:column;gap:12px;text-align:left;}
.lp-prog-step-item{display:flex;align-items:center;gap:14px;font-family:'DM Sans',sans-serif;font-size:14px;color:#64748B;transition:color 0.2s ease;}
.lp-prog-step-item.done{color:#111827;font-weight:600;}
.lp-prog-step-item.active{color:#111827;font-weight:700;}
.lp-step-chk{width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;flex-shrink:0;}
.lp-step-chk.done{background:#111827;color:#FFFFFF;}
.lp-step-chk.active{background:#E6FFFA;border:1.5px solid #00C2CB;color:#0284C7;position:relative;}
.lp-step-chk.idle{background:#FFFFFF;border:1.5px solid #E2E8F0;color:#94A3B8;}
@keyframes lpSpin{to{transform:rotate(360deg);}}
.lp-step-spin{width:12px;height:12px;border:2px solid #BAE6FD;border-top-color:#00C2CB;border-radius:50%;animation:lpSpin 0.8s linear infinite;}
.lp-prog-step-txt{flex:1;}
.lp-prog-step-sub{font-size:12px;font-weight:500;color:#0284C7;margin-top:2px;word-break:break-word;}
.lp-step-chev{color:#94A3B8;font-size:12px;}
.lp-prog-live-banner{display:flex;align-items:center;justify-content:space-between;gap:10px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:10px 14px;margin-bottom:16px;text-align:left;}
.lp-prog-live-msg{font-family:'DM Sans',sans-serif;font-size:13px;font-weight:600;color:#0F172A;display:flex;align-items:center;gap:8px;min-width:0;word-break:break-word;}
.lp-prog-live-dot{width:8px;height:8px;border-radius:50%;background:#00C2CB;flex-shrink:0;box-shadow:0 0 0 3px rgba(0,194,203,0.2);}
.lp-prog-elapsed{font-family:'DM Sans',sans-serif;font-size:11.5px;font-weight:700;color:#64748B;white-space:nowrap;flex-shrink:0;}
.lp-prog-log-wrap{margin-top:18px;border-top:1px solid #F1F5F9;padding-top:14px;text-align:left;}
.lp-prog-log-hdr{display:flex;align-items:center;justify-content:space-between;font-family:'DM Sans',sans-serif;font-size:11px;font-weight:700;color:#64748B;letter-spacing:0.05em;text-transform:uppercase;margin-bottom:8px;}
.lp-prog-log-box{background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:8px 12px;max-height:175px;overflow-y:auto;display:flex;flex-direction:column;gap:6px;}
.lp-prog-log-row{display:flex;align-items:flex-start;gap:8px;font-family:'DM Sans',sans-serif;font-size:12px;line-height:1.4;color:#475569;}
.lp-prog-log-row.latest{color:#0F172A;font-weight:600;}
.lp-prog-log-time{font-family:monospace;font-size:11px;color:#94A3B8;flex-shrink:0;margin-top:1px;}
.lp-prog-log-badge{font-size:10.5px;font-weight:700;color:#0284C7;background:#E0F2FE;padding:1px 6px;border-radius:9999px;flex-shrink:0;}
.lp-prog-log-text{flex:1;word-break:break-word;}

/* Dashboard 2-column Layout & Left Side Panel (Solid White Background) */
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="column"]:first-child,
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="stColumn"]:first-child {
    background: #FFFFFF !important;
    border: 1.5px solid #E2E8F0 !important;
    border-radius: 24px !important;
    padding: 24px 20px !important;
    box-shadow: 0 4px 20px rgba(0,0,0,0.03) !important;
    height: fit-content !important;
}
.lp-user-box{display:flex;align-items:center;gap:12px;margin-bottom:16px;padding-bottom:16px;border-bottom:1px solid #F1F5F9;}
.lp-user-avatar{width:42px;height:42px;border-radius:50%;background:#00D2B4;color:#FFFFFF;display:flex;align-items:center;justify-content:center;font-family:'DM Sans',sans-serif;font-weight:800;font-size:16px;box-shadow:0 2px 6px rgba(0,210,180,0.25);flex-shrink:0;}
.lp-user-info-text{overflow:hidden;}
.lp-user-email-txt{font-family:'DM Sans',sans-serif;font-size:13.5px;font-weight:700;color:#111827;word-break:break-all;line-height:1.2;}
.lp-user-role-badge{display:inline-block;font-family:'DM Sans',sans-serif;font-size:10px;font-weight:700;color:#0284C7;background:#E0F2FE;padding:2px 8px;border-radius:9999px;text-transform:uppercase;margin-top:4px;}
.lp-side-stats{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:14px;}
.lp-side-stat-item{background:#F8FAFC;border:1px solid #F1F5F9;border-radius:12px;padding:10px 12px;}
.lp-side-stat-val{font-family:'DM Sans',sans-serif;font-size:1.2rem;font-weight:800;color:#111827;line-height:1;}
.lp-side-stat-lbl{font-family:'DM Sans',sans-serif;font-size:10px;color:#64748B;font-weight:600;text-transform:uppercase;margin-top:4px;}
.lp-side-sec-title{font-family:'DM Sans',sans-serif;font-size:13px;font-weight:700;color:#1E293B;margin:16px 0 10px;display:flex;align-items:center;gap:6px;}
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="column"]:first-child .stExpander,
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="stColumn"]:first-child .stExpander {
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    margin-bottom: 14px !important;
    background: #F8FAFC !important;
}
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="column"]:first-child div.stButton > button,
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="stColumn"]:first-child div.stButton > button {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    color: #1E293B !important;
    border-radius: 10px !important;
    text-transform: none !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 600 !important;
    font-size: 12.5px !important;
    padding: 6px 12px !important;
    margin-bottom: 4px !important;
    transition: all 0.2s ease !important;
}
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="column"]:first-child div.stButton > button:hover,
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="stColumn"]:first-child div.stButton > button:hover {
    border-color: #00D2B4 !important;
    color: #00D2B4 !important;
    background: #F0FDF4 !important;
    transform: translateY(-1px) !important;
}
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="column"]:first-child div.stButton > button[kind="primary"],
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="stColumn"]:first-child div.stButton > button[kind="primary"] {
    background: #111827 !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9999px !important;
    font-weight: 700 !important;
    font-size: 13px !important;
    padding: 8px 16px !important;
}
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="column"]:first-child div.stButton > button[kind="primary"]:hover,
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="stColumn"]:first-child div.stButton > button[kind="primary"]:hover {
    background: #00D2B4 !important;
    color: #0B2320 !important;
}
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="column"]:first-child div.stDownloadButton > button,
[data-testid="stHorizontalBlock"]:has(.lp-user-box) > [data-testid="stColumn"]:first-child div.stDownloadButton > button {
    background: #F8FAFC !important;
    border: 1px solid #CBD5E1 !important;
    color: #334155 !important;
    border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 600 !important;
    font-size: 12px !important;
    text-transform: none !important;
    margin-top: 6px !important;
}

/* Gated Two Column Report & Blurred Card (Image 2) */
.lp-gated-preview-wrap{max-width:1240px;margin:40px auto 70px;padding:0 24px;box-sizing:border-box;}
.lp-gated-grid{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-bottom:24px;}
@media(max-width:900px){.lp-gated-grid{grid-template-columns:1fr;}}
.lp-gmod-card{background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:20px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,0.03);}
.lp-gmod-hdr{padding:22px 24px 16px;border-bottom:1px solid #F1F5F9;}
.lp-gmod-title-row{display:flex;align-items:center;gap:10px;margin-bottom:12px;}
.lp-gmod-icon-badge{width:28px;height:28px;border-radius:6px;display:flex;align-items:center;justify-content:center;}
.lp-gmod-icon-badge.green{background:#10B981;color:#FFFFFF;}
.lp-gmod-icon-badge.cyan{background:#00C2CB;color:#FFFFFF;}
.lp-gmod-icon-badge.purple{background:#8B5CF6;color:#FFFFFF;}
.lp-gmod-icon-badge.blue{background:#3B82F6;color:#FFFFFF;}
.lp-gmod-icon-badge.amber{background:#F59E0B;color:#FFFFFF;}
.lp-gmod-icon-badge.rose{background:#F43F5E;color:#FFFFFF;}
.lp-gmod-icon-badge.indigo{background:#6366F1;color:#FFFFFF;}
.lp-gmod-icon-badge.teal{background:#0D9488;color:#FFFFFF;}
.lp-gmod-name{font-family:'DM Sans',sans-serif;font-size:1.15rem;font-weight:700;color:#111827;}
.lp-gmod-score-row{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:8px;}
.lp-gmod-score-val{font-family:'DM Sans',sans-serif;font-size:2rem;font-weight:800;color:#111827;line-height:1;}
.lp-gmod-score-grade{font-family:'DM Sans',sans-serif;font-size:0.88rem;font-weight:600;color:#64748B;}
.lp-gmod-bar{height:4px;border-radius:9999px;background:#F1F5F9;overflow:hidden;margin-bottom:16px;}
.lp-gmod-bar.green > div{background:#10B981;height:100%;}
.lp-gmod-bar.cyan > div{background:#00C2CB;height:100%;}
.lp-gmod-bar.purple > div{background:#8B5CF6;height:100%;}
.lp-gmod-bar.blue > div{background:#3B82F6;height:100%;}
.lp-gmod-bar.amber > div{background:#F59E0B;height:100%;}
.lp-gmod-bar.rose > div{background:#F43F5E;height:100%;}
.lp-gmod-bar.indigo > div{background:#6366F1;height:100%;}
.lp-gmod-bar.teal > div{background:#0D9488;height:100%;}
.lp-gmod-tabs{display:flex;gap:8px;}
.lp-gtab{font-family:'DM Sans',sans-serif;font-size:11px;font-weight:600;padding:4px 12px;border-radius:9999px;background:#F1F5F9;color:#64748B;cursor:pointer;}
.lp-gtab.active{background:#111827;color:#FFFFFF;}
.lp-gmod-body{padding:18px 24px;display:flex;flex-direction:column;gap:14px;}
.lp-gcheck-item{background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:14px 16px;text-align:left;}
.lp-gcheck-hdr{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;}
.lp-gcheck-title{font-family:'DM Sans',sans-serif;font-size:0.94rem;font-weight:700;color:#111827;}
.lp-gcheck-right{display:flex;align-items:center;gap:8px;}
.lp-gcheck-pts{font-family:'DM Sans',sans-serif;font-size:11px;color:#94A3B8;font-weight:500;}
.lp-gcheck-badge{font-family:'DM Sans',sans-serif;font-size:11px;font-weight:700;padding:2px 8px;border-radius:4px;}
.lp-gcheck-badge.fail{background:#FEE2E2;color:#DC2626;}
.lp-gcheck-badge.warn{background:#FEF3C7;color:#D97706;}
.lp-gcheck-badge.pass{background:#D1FAE5;color:#059669;}
.lp-gcheck-row{font-family:'DM Sans',sans-serif;font-size:12px;color:#4B5563;line-height:1.45;margin-bottom:4px;}
.lp-gcheck-lbl{font-weight:600;color:#1F2937;}

/* Blurred rest with centered Lock Overlay */
.lp-gated-blurred-container{position:relative;border-radius:20px;overflow:hidden;margin-top:10px;padding:40px 20px;}
.lp-blurred-cards-backdrop{display:grid;grid-template-columns:1fr 1fr;gap:24px;filter:blur(6px);opacity:0.45;pointer-events:none;user-select:none;}
.lp-fake-blur-card{background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:20px;padding:24px;}
.lp-lock-overlay-box{position:absolute;top:50%;left:50%;transform:translate(-50%, -50%);text-align:center;z-index:10;display:flex;flex-direction:column;align-items:center;}
.lp-lock-icon-btn{width:44px;height:44px;border-radius:10px;background:#111827;display:flex;align-items:center;justify-content:center;margin-bottom:12px;box-shadow:0 4px 12px rgba(0,0,0,0.15);}
.lp-lock-overlay-title{font-family:'DM Sans',sans-serif;font-size:1.15rem;font-weight:700;color:#111827;line-height:1.4;margin-bottom:16px;}
.lp-lock-overlay-btn{display:inline-flex;align-items:center;gap:8px;background:#111827;color:#FFFFFF!important;font-family:'DM Sans',sans-serif;font-weight:700;font-size:0.95rem;padding:12px 28px;border-radius:9999px;text-decoration:none!important;transition:all 0.2s ease;box-shadow:0 4px 14px rgba(17,24,39,0.25);}
.lp-lock-overlay-btn:hover{background:#0284C7;transform:translateY(-1px);}

/* CMS Page Layout Styles */
.lp-cms-wrapper{max-width:1240px;margin:30px auto 60px;padding:0 24px;box-sizing:border-box;}
.lp-cms-breadcrumb{font-family:'DM Sans',sans-serif;font-size:13px;color:#64748B;margin-bottom:20px;display:flex;align-items:center;gap:8px;}
.lp-cms-breadcrumb a{color:#0284C7;text-decoration:none;font-weight:600;}
.lp-cms-breadcrumb a:hover{text-decoration:underline;}
.lp-cms-hero{background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:24px;padding:40px 36px;margin-bottom:28px;box-shadow:0 2px 12px rgba(0,0,0,0.03);text-align:left;}
.lp-cms-badge{display:inline-block;background:#E0F2FE;color:#0284C7;font-family:'DM Sans',sans-serif;font-size:11.5px;font-weight:700;padding:5px 14px;border-radius:9999px;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:14px;}
.lp-cms-title{font-family:'DM Sans',sans-serif;font-size:2.3rem;font-weight:800;color:#0F172A!important;margin:0 0 12px;line-height:1.2;}
.lp-cms-subtitle{font-family:'DM Sans',sans-serif;font-size:1.05rem;color:#334155!important;max-width:780px;line-height:1.6;margin:0;}
.lp-cms-stats-grid{display:grid;grid-template-columns:repeat(auto-fit, minmax(200px, 1fr));gap:16px;margin-top:28px;padding-top:24px;border-top:1px solid #F1F5F9;}
.lp-cms-stat-box{background:#F8FAFC;border:1px solid #E2E8F0;border-radius:16px;padding:16px 20px;text-align:center;}
.lp-cms-stat-val{font-family:'DM Sans',sans-serif;font-size:1.6rem;font-weight:800;color:#0F172A!important;line-height:1.1;}
.lp-cms-stat-lbl{font-family:'DM Sans',sans-serif;font-size:12px;color:#64748B!important;font-weight:600;margin-top:4px;}
.lp-cms-card{background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:20px;padding:26px 28px;margin-bottom:18px;box-shadow:0 2px 10px rgba(0,0,0,0.02);text-align:left;}
.lp-cms-card h3{font-family:'DM Sans',sans-serif;font-size:1.25rem;font-weight:700;color:#0F172A!important;margin:0 0 10px;}
.lp-cms-card div, .lp-cms-card p{font-family:'DM Sans',sans-serif;font-size:14.5px;color:#334155!important;line-height:1.65;margin:0;}
.lp-cms-cta-banner{background:linear-gradient(135deg, #111827 0%, #1E293B 100%);border-radius:24px;padding:44px 36px;text-align:center;color:#FFFFFF;margin-top:36px;}
.lp-cms-cta-banner h2{font-family:'DM Sans',sans-serif;font-size:1.8rem;font-weight:800;color:#FFFFFF!important;margin:0 0 10px;}
.lp-cms-cta-banner p{font-family:'DM Sans',sans-serif;font-size:1rem;color:#94A3B8!important;max-width:600px;margin:0 auto 24px;line-height:1.5;}
.lp-cms-cta-btn{display:inline-block;background:#00D2B4;color:#0B2320!important;font-family:'DM Sans',sans-serif;font-weight:700;font-size:15px;padding:12px 30px;border-radius:9999px;text-decoration:none!important;box-shadow:0 4px 14px rgba(0,210,180,0.3);transition:all 0.2s ease;}
.lp-cms-cta-btn:hover{background:#38DEC8;transform:translateY(-2px);}

/* Contact Page Specific */
.lp-contact-info-card{background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:24px;padding:32px 28px;box-shadow:0 2px 10px rgba(0,0,0,0.03);text-align:left;height:100%;box-sizing:border-box;}
.lp-contact-item{display:flex;align-items:flex-start;gap:14px;margin-bottom:20px;}
.lp-contact-icon-badge{width:40px;height:40px;border-radius:12px;background:#F0FDF4;border:1px solid #DCFCE7;color:#059669;display:flex;align-items:center;justify-content:center;font-size:18px;flex-shrink:0;}
.lp-contact-label{font-family:'DM Sans',sans-serif;font-size:11.5px;font-weight:700;color:#64748B;text-transform:uppercase;margin-bottom:2px;}
.lp-contact-val{font-family:'DM Sans',sans-serif;font-size:15px;font-weight:700;color:#111827;}
.lp-contact-val a{color:#111827;text-decoration:none;transition:color 0.2s;}
.lp-contact-val a:hover{color:#00D2B4;}
.lp-contact-form-card{background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:24px;padding:32px 28px;box-shadow:0 2px 10px rgba(0,0,0,0.03);text-align:left;}
.lp-contact-form-card .stTextInput > div > div,
.lp-contact-form-card .stTextArea > div > div,
.lp-contact-form-card .stSelectbox > div > div{background:#FFFFFF!important;border:1px solid #CBD5E1!important;border-radius:12px!important;}
.lp-contact-form-card button[kind="primary"]{background:#00D2B4!important;color:#0B2320!important;font-weight:700!important;font-size:15px!important;border-radius:9999px!important;height:48px!important;box-shadow:0 4px 14px rgba(0,210,180,0.25)!important;}

/* Animations */
@keyframes lp-fade-in{from{opacity:0;transform:translateY(16px);}to{opacity:1;transform:translateY(0);}}
.lp-fade{animation:lp-fade-in .6s ease-out both;}
.lp-fd1{animation-delay:.08s;}.lp-fd2{animation-delay:.16s;}.lp-fd3{animation-delay:.24s;}.lp-fd4{animation-delay:.32s;}
</style>""", unsafe_allow_html=True)


# ── Modular Navigation & Footer ──────────────────────────────────────────────
def render_navbar(active_page="home"):
    auth_btn = (
        f'<a href="{_nav_href("auth")}" target="_self" class="lp-get-started-btn">Get Started</a>'
        if not st.session_state.get("user")
        else f'<a href="{_nav_href("dashboard")}" target="_self" class="lp-get-started-btn">Dashboard</a>'
    )
    return f'''
    <!-- ── NAVBAR ─────────────────────────────────────────── -->
    <div class="lp-nav">
      <!-- Logo: Virtual Employee ® with Future of Work subtitle + Teal Badge -->
      <a href="{_nav_href("landing")}" target="_self" class="lp-brand">
        <div class="ve-logo-text-block">
          <div class="ve-logo-title">Virtual<br>Employee<span class="ve-reg">&reg;</span></div>
          <div class="ve-logo-tagline">Future of Work</div>
        </div>
        <div class="ve-logo-badge">
          <svg width="22" height="22" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="14" cy="7" r="2.6" fill="white"/>
            <path d="M5.5 12C7 15.5 10.5 21.5 14 21.5C17.5 21.5 21 15.5 22.5 12" stroke="white" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
      </a>

      <!-- Menu links + Get Started button from Figma design -->
      <nav class="lp-nav-menu">
        <a href="{_nav_href("landing")}" target="_self" class="lp-nav-item {'active' if active_page in ('home', 'landing') else ''}">Home</a>
        <a href="{_nav_href("how-it-works")}" target="_self" class="lp-nav-item {'active' if active_page=='how-it-works' else ''}">How it works</a>
        <a href="{_nav_href("faq")}" target="_self" class="lp-nav-item {'active' if active_page=='faq' else ''}">FAQ</a>
        <a href="{_nav_href("testimonials")}" target="_self" class="lp-nav-item {'active' if active_page=='testimonials' else ''}">700+ Testimonials</a>
        <a href="{_nav_href("one-click-hire")}" target="_self" class="lp-nav-item {'active' if active_page=='one-click-hire' else ''}">1-Click Hire</a>
        <a href="{_nav_href("case-studies")}" target="_self" class="lp-nav-item {'active' if active_page=='case-studies' else ''}">200+ Case Studies</a>
        <a href="{_nav_href("contact")}" target="_self" class="lp-nav-item {'active' if active_page=='contact' else ''}">Contact Us</a>
        {auth_btn}
      </nav>

      <!-- Right area buttons from Figma: Call Us, Email Us -->
      <div class="lp-nav-right">
        <a href="tel:+18776978006" class="lp-nav-btn" title="Toll-Free Call: +1 (877) 697-8006">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path>
          </svg>
          <span>Call Us</span>
        </a>
        <a href="mailto:sales@virtualemployee.com" class="lp-nav-btn" title="Email: sales@virtualemployee.com">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <rect width="20" height="16" x="2" y="4" rx="2"></rect>
            <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"></path>
          </svg>
          <span>Email Us</span>
        </a>
      </div>
    </div>
    '''

def render_footer():
    return f'''
    <!-- ── FOOTER ───────────────────────────────────────────────── -->
    <div class="lp-footer-dark">
      <div class="lp-footer-grid">
        <div class="lp-footer-col">
          <h4>Company</h4>
          <a href="{_nav_href("about-us")}" target="_self">About Us</a>
          <a href="{_nav_href("outsource-to-india")}" target="_self">Outsource to India</a>
          <a href="{_nav_href("offshore-staffing")}" target="_self">Offshore Staffing</a>
          <a href="{_nav_href("awards-recognition")}" target="_self">Awards and Recognition</a>
          <a href="{_nav_href("your-cloud-company")}" target="_self">Your Cloud Company</a>
          <a href="{_nav_href("infrastructure")}" target="_self">Infrastructure</a>
          <a href="{_nav_href("contact")}" target="_self">Contact Us</a>
          <a href="{_nav_href("sitemap")}" target="_self">Sitemap</a>
        </div>
        <div class="lp-footer-col">
          <h4>Why VE</h4>
          <a href="{_nav_href("why-virtual-employee")}" target="_self">Why Virtual Employee</a>
          <a href="{_nav_href("how-ve-works")}" target="_self">How Does VE Work</a>
          <a href="{_nav_href("offshore-office-india")}" target="_self">Your Offshore Office in India</a>
          <a href="{_nav_href("working-remotely")}" target="_self">Working Remotely</a>
          <a href="{_nav_href("ve-advantage")}" target="_self">VE Advantage</a>
          <a href="{_nav_href("data-security")}" target="_self">Data Security at VE</a>
          <a href="{_nav_href("cost-pricing")}" target="_self">More About Cost</a>
          <a href="{_nav_href("freelancers-vs-ve")}" target="_self">Freelancers Vs Virtual Employees</a>
          <a href="{_nav_href("outsourcing-pain-points")}" target="_self">Outsourcing Pain Points</a>
        </div>
        <div class="lp-footer-col">
          <h4>Resources</h4>
          <a href="{_nav_href("case-studies")}" target="_self">Case Studies</a>
          <a href="{_nav_href("domain-faqs")}" target="_self">Domain FAQs</a>
          <a href="{_nav_href("articles")}" target="_self">Articles</a>
          <a href="{_nav_href("blogs")}" target="_self">Blogs</a>
          <a href="{_nav_href("videos")}" target="_self">Videos</a>
          <a href="{_nav_href("faq")}" target="_self">VE FAQs</a>
          <a href="{_nav_href("guides")}" target="_self">Guides</a>
          <a href="{_nav_href("ebooks")}" target="_self">eBooks</a>
        </div>
        <div class="lp-footer-col">
          <h4>Policy</h4>
          <a href="{_nav_href("refund-policy")}" target="_self">Refund Policy</a>
          <a href="{_nav_href("privacy-policy")}" target="_self">Privacy Policy</a>
          <a href="{_nav_href("cookie-policy")}" target="_self">Cookie Policy</a>
          <a href="{_nav_href("user-agreement")}" target="_self">User Agreement</a>
        </div>
        <div class="lp-footer-col">
          <h4>Discover us on social</h4>
          <div class="lp-footer-social">
            <a href="https://twitter.com/VirtualEmployee" target="_blank" title="X">𝕏</a>
            <a href="https://facebook.com/VirtualEmployee" target="_blank" title="Facebook">f</a>
            <a href="https://linkedin.com/company/virtual-employee-pvt-ltd" target="_blank" title="LinkedIn">in</a>
            <a href="https://youtube.com/user/virtualemployeepvtltd" target="_blank" title="YouTube">▶</a>
            <a href="https://pinterest.com/virtualemployee" target="_blank" title="Pinterest">P</a>
          </div>
          <div class="lp-footer-badges">
            <div class="lp-badges-row">
              <span class="lp-badge-item lp-badge-gdpr">GDPR COMPLIANT</span>
              <span class="lp-badge-item lp-badge-iso-blue">ISO 9001:2015</span>
              <span class="lp-badge-item lp-badge-iso-red">ISO 27001:2022</span>
            </div>
            <div class="lp-badges-row">
              <span class="lp-badge-item lp-badge-cmmi">&#9670; CMMISVC / 3&#8480;</span>
            </div>
          </div>
        </div>
      </div>
      <div class="lp-footer-copy">
        <p>Copyright 2009-2025. All Rights Reserved | All content on this website belongs to Virtual Employee Private Limited &amp; TeckValley LLC and is copyright protected.</p>
        <p>All client agreements shall be through Virtual Employee Pvt. Ltd., India / TeckValley LLC, USA</p>
      </div>
    </div>
    '''

# ── Progressing Area Card (Image 1) ──────────────────────────────────────────
def render_audit_progress_card(pct, status_msg, domain, activity_log=None, elapsed_s=0.0):
    """Render the white progressing card with live status banner and detailed activity log."""
    pct_val = max(5, min(100, int(pct)))
    safe_status = _html.escape(str(status_msg or "Working..."))

    s1_done = pct_val >= 20
    s2_done = pct_val >= 45
    s3_done = pct_val >= 70
    s4_done = pct_val >= 90
    s5_done = pct_val >= 100

    def _step(done, active, icon, label, sub_msg="", has_chev=False):
        if done:
            ico = '<div class="lp-step-chk done"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></div>'
            cls = "done"
        elif active:
            ico = '<div class="lp-step-chk active"><div class="lp-step-spin"></div></div>'
            cls = "active"
        else:
            ico = f'<div class="lp-step-chk idle">{icon}</div>'
            cls = "idle"

        sub_html = f'<div class="lp-prog-step-sub">{sub_msg}</div>' if (active and sub_msg) else ''
        chev = '<div class="lp-step-chev"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg></div>' if has_chev else ''
        return f'<div class="lp-prog-step-item {cls}">{ico}<div class="lp-prog-step-txt"><div>{label}</div>{sub_html}</div>{chev}</div>'

    step1 = _step(s1_done, pct_val < 20, "⚙️", "Preparing analysis...", safe_status)
    step2 = _step(s2_done, 20 <= pct_val < 45, '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1 4-10z"/></svg>', "Crawling website...", safe_status, True)
    step3 = _step(s3_done, 45 <= pct_val < 70, '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>', "Processing data...", safe_status, True)
    step4 = _step(s4_done, 70 <= pct_val < 90, '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>', "Analyzing report...", safe_status)
    step5 = _step(s5_done, 90 <= pct_val < 100, '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>', "Finalizing report...", safe_status)

    clean_dom = _html.escape(domain.replace("https://", "").replace("http://", "").rstrip("/"))
    elapsed_txt = f"{elapsed_s:.1f}s elapsed" if elapsed_s else "Starting..."

    log_items = activity_log or []
    log_rows_html = ""
    if log_items:
        # Show newest entries first so latest activity is always visible without scrolling
        reversed_items = list(reversed(log_items[-30:]))
        rows = []
        for idx, entry in enumerate(reversed_items):
            t_str = _html.escape(str(entry.get("time", "00:00")))
            p_str = int(entry.get("pct", pct_val))
            m_str = _html.escape(str(entry.get("msg", "")))
            latest_cls = " latest" if idx == 0 else ""
            rows.append(
                f'<div class="lp-prog-log-row{latest_cls}">'
                f'<span class="lp-prog-log-time">{t_str}</span>'
                f'<span class="lp-prog-log-badge">{p_str}%</span>'
                f'<span class="lp-prog-log-text">{m_str}</span>'
                f'</div>'
            )
        log_rows_html = (
            f'<div class="lp-prog-log-wrap">'
            f'<div class="lp-prog-log-hdr"><span>Live Activity Log</span><span>{len(log_items)} step(s)</span></div>'
            f'<div class="lp-prog-log-box">{"".join(rows)}</div>'
            f'</div>'
        )

    return f'''<div class="lp-prog-card lp-fade">
<div class="lp-prog-top">
<div class="lp-prog-brand">
<div class="lp-prog-badge">
<svg width="20" height="20" viewBox="0 0 28 28" fill="none">
<circle cx="14" cy="7" r="2.6" fill="white"/>
<path d="M5.5 12C7 15.5 10.5 21.5 14 21.5C17.5 21.5 21 15.5 22.5 12" stroke="white" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
</div>
<div style="text-align:left;">
<div class="lp-prog-sub">ANALYZING</div>
<div class="lp-prog-domain">{clean_dom}</div>
</div>
</div>
<div class="lp-prog-pct">{pct_val}<span class="lp-prog-pct-sym">%</span></div>
</div>

<div class="lp-prog-track">
<div class="lp-prog-fill" style="width:{pct_val}%;"></div>
</div>

<div class="lp-prog-live-banner">
<div class="lp-prog-live-msg"><span class="lp-prog-live-dot"></span><span>{safe_status}</span></div>
<div class="lp-prog-elapsed">{elapsed_txt}</div>
</div>

<div class="lp-prog-steps-list">
{step1}
{step2}
{step3}
{step4}
{step5}
</div>
{log_rows_html}
</div>'''


def render_audit_error_card(error_msg: str, error_details: dict = None, url: str = "", fetch_time_ms: int = 0):
    """Render a detailed diagnostic card explaining why an audit failed and how to resolve it."""
    details = error_details or {}
    safe_err = _html.escape(str(error_msg or "Unknown audit error"))
    safe_url = _html.escape(str(details.get("requested_url") or url or "—"))
    safe_final = _html.escape(str(details.get("final_url") or url or "—"))
    status_code = details.get("status_code")
    reason_phrase = details.get("reason_phrase", "")
    status_txt = f"HTTP {status_code}" + (f" ({reason_phrase})" if reason_phrase else "") if status_code else "Connection / Timeout"
    server_txt = _html.escape(str(details.get("server") or "Unknown"))
    waf_txt = _html.escape(str(details.get("waf_provider") or "None detected"))
    title_txt = _html.escape(str(details.get("page_title") or "—"))
    retry_txt = _html.escape(str(details.get("retry_after") or "Not specified"))
    actual_reason = _html.escape(str(details.get("actual_reason") or error_msg or "The target site could not be fetched."))
    geo_impact = _html.escape(str(details.get("geo_impact") or "Search and AI crawlers cannot index this URL when automated requests are blocked or fail."))
    how_to_fix = _html.escape(str(details.get("how_to_fix") or "Verify the URL is publicly accessible and does not block automated HTTP clients.")).replace("\n", "<br>")
    snippet = _html.escape(str(details.get("snippet") or ""))

    snippet_html = ""
    if snippet:
        snippet_html = (
            f'<div style="margin-top:12px;">'
            f'<div style="font-size:12px;font-weight:700;color:#475569;text-transform:uppercase;letter-spacing:0.04em;margin-bottom:4px;">Server Response Preview</div>'
            f'<div style="background:#0F172A;color:#E2E8F0;font-family:monospace;font-size:11.5px;padding:10px 12px;border-radius:10px;overflow-x:auto;word-break:break-word;">{snippet}</div>'
            f'</div>'
        )

    st.markdown(f'''<div class="lp-fade" style="background:#FFFFFF;border:1.5px solid #FECACA;border-radius:20px;padding:24px 28px;max-width:900px;margin:16px auto 20px;box-shadow:0 4px 20px rgba(220,38,38,0.06);text-align:left;font-family:'DM Sans',sans-serif;">
  <div style="display:flex;align-items:flex-start;gap:14px;margin-bottom:16px;">
    <div style="width:42px;height:42px;border-radius:12px;background:#FEF2F2;border:1px solid #FECACA;display:flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0;">⛔</div>
    <div>
      <div style="font-size:11px;font-weight:800;color:#DC2626;letter-spacing:0.06em;text-transform:uppercase;">Audit Blocked / Fetch Failed</div>
      <div style="font-size:18px;font-weight:800;color:#111827;margin-top:2px;">{safe_err}</div>
      <div style="font-size:13px;color:#64748B;margin-top:2px;">Target: <code>{safe_url}</code></div>
    </div>
  </div>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:12px 14px;margin-bottom:16px;">
    <div><div style="font-size:10.5px;font-weight:700;color:#64748B;text-transform:uppercase;">HTTP Status</div><div style="font-size:13px;font-weight:700;color:#B91C1C;margin-top:2px;">{_html.escape(status_txt)}</div></div>
    <div><div style="font-size:10.5px;font-weight:700;color:#64748B;text-transform:uppercase;">Server / CDN</div><div style="font-size:13px;font-weight:700;color:#0F172A;margin-top:2px;">{server_txt}</div></div>
    <div><div style="font-size:10.5px;font-weight:700;color:#64748B;text-transform:uppercase;">Protection / Gate</div><div style="font-size:13px;font-weight:700;color:#0F172A;margin-top:2px;">{waf_txt}</div></div>
    <div><div style="font-size:10.5px;font-weight:700;color:#64748B;text-transform:uppercase;">Response Title</div><div style="font-size:13px;font-weight:700;color:#0F172A;margin-top:2px;">{title_txt}</div></div>
    <div><div style="font-size:10.5px;font-weight:700;color:#64748B;text-transform:uppercase;">Final URL</div><div style="font-size:12px;font-weight:600;color:#334155;margin-top:2px;word-break:break-all;">{safe_final}</div></div>
    <div><div style="font-size:10.5px;font-weight:700;color:#64748B;text-transform:uppercase;">Retry-After</div><div style="font-size:13px;font-weight:600;color:#334155;margin-top:2px;">{retry_txt}</div></div>
  </div>

  <div style="background:#FFFBEB;border:1px solid #FDE68A;border-radius:12px;padding:12px 14px;margin-bottom:12px;">
    <div style="font-size:12px;font-weight:800;color:#92400E;margin-bottom:4px;">🔍 Actual Reason</div>
    <div style="font-size:13.5px;color:#78350F;line-height:1.5;">{actual_reason}</div>
  </div>

  <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:12px;padding:12px 14px;margin-bottom:12px;">
    <div style="font-size:12px;font-weight:800;color:#991B1B;margin-bottom:4px;">💥 SEO &amp; GEO Impact</div>
    <div style="font-size:13.5px;color:#7F1D1D;line-height:1.5;">{geo_impact}</div>
  </div>

  <div style="background:#ECFDF5;border:1px solid #A7F3D0;border-radius:12px;padding:12px 14px;">
    <div style="font-size:12px;font-weight:800;color:#065F46;margin-bottom:4px;">🛠️ How to Fix / Next Steps</div>
    <div style="font-size:13.5px;color:#064E3B;line-height:1.55;">{how_to_fix}</div>
  </div>
  {snippet_html}
</div>''', unsafe_allow_html=True)


def _make_progress_callback(slot, domain: str):
    """Create a live progress callback that records timestamped activities and updates the card."""
    start_ts = time.time()
    activity_log = []

    def _callback(pct: int, msg: str):
        elapsed = time.time() - start_ts
        mins, secs = divmod(int(elapsed), 60)
        t_str = f"{mins:02d}:{secs:02d}"
        if not activity_log or activity_log[-1]["msg"] != msg:
            activity_log.append({"time": t_str, "pct": pct, "msg": msg})
        slot.markdown(
            render_audit_progress_card(pct, msg, domain, activity_log=activity_log, elapsed_s=elapsed),
            unsafe_allow_html=True,
        )

    return _callback


# ── Dimension Card Helper (Unified Image 2 Design) ───────────────────────────
def render_dimension_card_html(title, icon_svg, score, checks, color_cls="cyan"):
    """Render a single modern dimension card matching Image 2."""
    if score is None:
        score = 0
    grade = "Strong" if score >= 75 else ("Good" if score >= 60 else ("Needs Work" if score >= 40 else "Critical"))
    
    items_html = ""
    for c in checks:
        name = c.get("name", "")
        pts = f"{c.get('score', 0)}/{c.get('max_score', 10)} pts"
        st_val = c.get("status", "pass")
        badge_cls = "fail" if st_val == "fail" else ("warn" if st_val == "warn" else "pass")
        badge_lbl = "Fail" if st_val == "fail" else ("Warn" if st_val == "warn" else "Pass")
        found = c.get("found", "")
        impact = c.get("impact", "")
        fix = c.get("how_to_fix", "")
        fix_html = f'<div class="lp-gcheck-row"><span class="lp-gcheck-lbl">How to fix:</span> {fix}</div>' if fix else ''
        
        items_html += f'''<div class="lp-gcheck-item">
<div class="lp-gcheck-hdr">
<span class="lp-gcheck-title">{name}</span>
<div class="lp-gcheck-right">
<span class="lp-gcheck-pts">{pts}</span>
<span class="lp-gcheck-badge {badge_cls}">{badge_lbl}</span>
</div>
</div>
<div class="lp-gcheck-row"><span class="lp-gcheck-lbl">What we found:</span> {found}</div>
<div class="lp-gcheck-row"><span class="lp-gcheck-lbl">Impact:</span> {impact}</div>
{fix_html}
</div>'''

    return f'''<div class="lp-gmod-card">
<div class="lp-gmod-hdr">
<div class="lp-gmod-title-row">
<span class="lp-gmod-icon-badge {color_cls}">{icon_svg}</span>
<span class="lp-gmod-name">{title}</span>
</div>
<div class="lp-gmod-score-row">
<span class="lp-gmod-score-val">{score}</span>
<span class="lp-gmod-score-grade">{grade}</span>
</div>
<div class="lp-gmod-bar {color_cls}"><div style="width:{max(5, min(100, score))}%;"></div></div>
<div class="lp-gmod-tabs">
<span class="lp-gtab active">All</span>
<span class="lp-gtab">Failed</span>
<span class="lp-gtab">Warnings</span>
<span class="lp-gtab">Passed</span>
</div>
</div>
<div class="lp-gmod-body">
{items_html}
</div>
</div>'''


# ── Hero Result Card (Image 2) ───────────────────────────────────────────────
def render_hero_result_card(data, domain, new_analysis_href=None):
    """Render the hero audit complete card matching Image 2."""
    overall = data.get("overall_score", 76)
    geo = data.get("geo_report") or {}
    geo_s = geo.get("geo_score", data.get("geo_score", 75))
    ai_s = data.get("ai_score", 70)
    seo_s = data.get("seo_score", 88)
    grade = data.get("overall_grade", "Strong")
    if grade == "Error" or not grade:
        grade = "Poor" if overall <= 40 else ("Average" if overall <= 70 else "Strong")

    summary = data.get("summary") or "This audit evaluates your site's readiness for AI search engines like ChatGPT, Gemini, and Claude with actionable recommendations to improve discoverability, authority, and citation readiness."

    # SVG circle calculation (circumference for radius 50 = 314.159)
    circ = 314.16
    dashoffset = circ - (circ * (max(0, min(100, overall)) / 100))
    donut_color = "#00C2CB"

    clean_dom = domain.replace("https://", "").replace("http://", "").rstrip("/")
    if not new_analysis_href:
        new_analysis_href = _nav_href("dashboard") if st.session_state.get("user") else _nav_href("landing")

    html = f'''<div class="lp-hero-result-card lp-fade">
<div class="lp-hero-result-top">
<div class="lp-preview-thumb">
<span class="lp-preview-thumb-tag">LIVE AUDIT</span>
<span class="lp-preview-thumb-domain">{clean_dom}</span>
<span style="font-size:11px;color:#94A3B8;margin-top:6px;">Verified AI Snapshot</span>
</div>
<div class="lp-result-info">
<h3>AI SEO Audit Complete</h3>
<div class="lp-result-domain">{clean_dom}</div>
<div class="lp-result-summary">{summary}</div>
<div class="lp-result-actions">
<a href="{new_analysis_href}" target="_self" class="lp-btn-new-analysis">
<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
New Analysis
</a>
</div>
</div>
<div class="lp-donut-wrap">
<div class="lp-donut-circle">
<svg width="120" height="120" viewBox="0 0 120 120">
<circle cx="60" cy="60" r="50" fill="none" stroke="#EEF2F6" stroke-width="10"/>
<circle cx="60" cy="60" r="50" fill="none" stroke="{donut_color}" stroke-width="10"
stroke-dasharray="{circ}" stroke-dashoffset="{dashoffset}"
stroke-linecap="round" transform="rotate(-90 60 60)"/>
</svg>
<div class="lp-donut-val">{overall}</div>
</div>
<div class="lp-donut-label">Overall Score</div>
</div>
</div>

<div class="lp-subscores-grid" style="grid-template-columns: repeat(4, 1fr);">
<div class="lp-subscore-card">
<div class="lp-subscore-val">{geo_s}</div>
<div class="lp-subscore-lbl">GEO Score</div>
</div>
<div class="lp-subscore-card">
<div class="lp-subscore-val">{ai_s}</div>
<div class="lp-subscore-lbl">AI Score</div>
</div>
<div class="lp-subscore-card">
<div class="lp-subscore-val">{seo_s}</div>
<div class="lp-subscore-lbl">SEO Score</div>
</div>
<div class="lp-subscore-card">
<div class="lp-subscore-val" style="font-size:1.55rem;">{grade}</div>
<div class="lp-subscore-lbl">Overall Grade</div>
</div>
</div>
</div>'''
    return html


# ── Gated 2-Column Detailed Report (Landing Page Preview) ─────────────────────
def render_gated_two_column_report(data, domain):
    """Render the 2-column dimension cards and frosted lock overlay matching Image 2."""
    geo = data.get("geo_report") or {}
    citation_mod = geo.get("citation_readiness") or {}
    entity_mod = geo.get("entity_clarity") or {}

    citation_score = citation_mod.get("score", 65)
    entity_score = entity_mod.get("score", 75)

    default_cit_checks = [
        {"name": "Summary / TL;DR block", "score": 0, "max_score": 10, "status": "fail", "found": "No summary, TL;DR, or key takeaways block found.", "impact": "AI engines use summary blocks for fast content extraction and citation.", "how_to_fix": "Add a 2-key takeaway or TL;DR summary at the top of core long pages (About, Services)."},
        {"name": "FAQ presence (citation)", "score": 5, "max_score": 10, "status": "warn", "found": "FAQ section found, but answers lack direct conversational summaries.", "impact": "Without concise answers, AI crawlers skip FAQ items for citation.", "how_to_fix": "Structure your FAQ answers into concise, extractable direct response paragraphs."},
        {"name": "Structured formatting", "score": 3, "max_score": 5, "status": "warn", "found": "Basic content used, but lacks definition lists or semantic table markups.", "impact": "Poor structure makes key facts harder for AI to parse.", "how_to_fix": "Use HTML tables & definition lists for key specs and features."},
        {"name": "Extractable answer-style content", "score": 3, "max_score": 5, "status": "warn", "found": "Only 2 direct answer structures found.", "impact": "Direct definitions enable AI snapshots to feature your content.", "how_to_fix": "Start main topic sections with direct 1-2 sentence core definitions."},
        {"name": "Clear service definitions", "score": 5, "max_score": 5, "status": "pass", "found": "Found clear service definition blocks across pages.", "impact": "Assists AI systems in accurately classifying business services."}
    ]

    default_ent_checks = [
        {"name": "Brand positioning consistency", "score": 5, "max_score": 10, "status": "warn", "found": "Brand entity naming varies across sub-pages.", "impact": "Ambiguity can dilute brand authority across AI knowledge graphs.", "how_to_fix": "Include your brand name consistently in opening paragraphs and meta headers."},
        {"name": "Business identity clarity", "score": 5, "max_score": 5, "status": "pass", "found": "Main business identity explicitly defined in header and schema.", "impact": "Entity clarity helps AI systems build a structured representation of your content."},
        {"name": "Services / offerings listed", "score": 5, "max_score": 5, "status": "pass", "found": "Core service categories clearly listed with dedicated pages.", "impact": "Correct classification helps AI match user queries to your services."},
        {"name": "Industry / category clarity", "score": 5, "max_score": 5, "status": "pass", "found": "Primary industry tags and categories aligned.", "impact": "Ensures accurate categorization in AI knowledge graphs."}
    ]

    cit_checks = citation_mod.get("checks") or default_cit_checks
    ent_checks = entity_mod.get("checks") or default_ent_checks

    icon_cit = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>'
    icon_ent = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1 4-10z"/></svg>'

    card1 = render_dimension_card_html("AI Citation Readiness", icon_cit, citation_score, cit_checks, "green")
    card2 = render_dimension_card_html("Brand / Entity Clarity", icon_ent, entity_score, ent_checks, "cyan")

    return f'''<div class="lp-gated-preview-wrap lp-fade">
<div class="lp-gated-grid">
{card1}
{card2}
</div>

<!-- Blurred Rest of Dimensions with Lock Card Overlay -->
<div class="lp-gated-blurred-container">
<div class="lp-blurred-cards-backdrop">
<div class="lp-fake-blur-card">
<div style="font-weight:700;font-size:15px;color:#94A3B8;margin-bottom:8px;">AI Extractability &amp; Structure</div>
<div style="height:8px;background:#E2E8F0;border-radius:4px;width:70%;margin-bottom:14px;"></div>
<div style="height:50px;background:#F1F5F9;border-radius:8px;margin-bottom:8px;"></div>
<div style="height:50px;background:#F1F5F9;border-radius:8px;"></div>
</div>
<div class="lp-fake-blur-card">
<div style="font-weight:700;font-size:15px;color:#94A3B8;margin-bottom:8px;">Information Gain &amp; Uniqueness</div>
<div style="height:8px;background:#E2E8F0;border-radius:4px;width:80%;margin-bottom:14px;"></div>
<div style="height:50px;background:#F1F5F9;border-radius:8px;margin-bottom:8px;"></div>
<div style="height:50px;background:#F1F5F9;border-radius:8px;"></div>
</div>
</div>

<div class="lp-lock-overlay-box">
<div class="lp-lock-icon-btn">
<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.5"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
</div>
<div class="lp-lock-overlay-title">Sign up free to see your full audit<br>across all 6 dimensions</div>
<a href="?page=auth" target="_self" class="lp-lock-overlay-btn">
<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
Unlock my full report
</a>
</div>
</div>
</div>'''


# ── Full Logged-In Audit Report (Image 2 Full Design) ─────────────────────────
def render_full_dashboard_report(data, domain):
    """Render the full unlocked multi-dimensional report in the modern Image 2 design."""
    clean_dom = domain.replace("https://", "").replace("http://", "").replace("/", "").replace(".", "_") or "report"
    # 1. Hero Result Card
    st.markdown(render_hero_result_card(data, domain, new_analysis_href=_nav_href("dashboard")), unsafe_allow_html=True)

    # 2. Site Crawl Box (if full-site crawl was performed)
    crawl = data.get("site_crawl_result")
    if crawl:
        pages_c = crawl.get("pages_crawled", 0)
        pages_d = crawl.get("pages_discovered", 0)
        ctime = crawl.get("crawl_time_ms", 0)
        pages = crawl.get("pages", [])
        found_types = {p.get("page_type") for p in pages}
        expected = ["homepage", "about", "contact", "services", "blog", "case_study", "team", "reviews"]
        type_icons = {"homepage": "🏠", "about": "ℹ️", "contact": "📞", "services": "⚙️",
                      "blog": "📝", "case_study": "📊", "team": "👥", "reviews": "⭐"}
        pills_html = ""
        for pt in expected:
            icon = type_icons.get(pt, "📄")
            if pt in found_types:
                pills_html += f'<span class="lp-crawl-pill ok">{icon} {pt.replace("_"," ").title()} ✓</span>'
            else:
                pills_html += f'<span class="lp-crawl-pill fail">{icon} {pt.replace("_"," ").title()} ✗</span>'

        st.markdown(f'''<div class="lp-crawl-box lp-fade" style="max-width:1240px;margin:20px auto 30px;">
<div class="lp-crawl-hdr">
<h4>🌐 Full Site AI Crawl Analysis</h4>
<span style="font-family:'DM Sans',sans-serif;font-size:0.85rem;color:#64748B;">Comprehensive multi-page sweep</span>
</div>
<div class="lp-crawl-stats-row">
<div class="lp-crawl-stat-item">
<div class="lp-crawl-stat-val">{pages_c}</div>
<div class="lp-crawl-stat-lbl">Pages Crawled</div>
</div>
<div class="lp-crawl-stat-item">
<div class="lp-crawl-stat-val">{pages_d}</div>
<div class="lp-crawl-stat-lbl">Pages Discovered</div>
</div>
<div class="lp-crawl-stat-item">
<div class="lp-crawl-stat-val">{ctime}ms</div>
<div class="lp-crawl-stat-lbl">Sweep Latency</div>
</div>
</div>
<div class="lp-crawl-tags-row">
{pills_html}
</div>
</div>''', unsafe_allow_html=True)

        if crawl.get("bot_protection_detected", False):
            st.markdown('''<div style="background:#FFFBEB;border:1.5px solid #FDE68A;border-radius:14px;padding:16px 20px;margin:10px auto 20px;max-width:1240px;color:#92400E;font-family:'DM Sans',sans-serif;font-size:0.9rem;">
<strong>⚠️ Bot Protection / WAF Detected:</strong> Your server blocked or challenged automated requests. Make sure AI crawlers (like GPTBot, ClaudeBot, PerplexityBot) are whitelisted in your Cloudflare/WAF settings.
</div>''', unsafe_allow_html=True)

    # 3. Fix Roadmap & Insights Tabs
    st.markdown('<div style="max-width:1240px;margin:0 auto 20px;">', unsafe_allow_html=True)
    tab_road, tab_ins, tab_raw = st.tabs(["📋 Prioritized Fix Roadmap", "💡 Key Insights & Opportunities", "📊 Raw Stats"])
    with tab_road:
        render_fix_roadmap(data)
    with tab_ins:
        for ins in data.get("insights", []):
            effort = ins.get("effort", "medium")
            st.markdown(f'''<div class="ins-card">
<span style="font-size:16px;margin-top:2px;">{ins.get("icon", "💡")}</span>
<div>
<div class="ins-title">{ins.get("title", "")} <span class="{EFFORT_CLS.get(effort,'effort-m')}">{EFFORT_LBL.get(effort,'')}</span></div>
<div class="ins-found">{ins.get("found", "")}</div>
<div class="ins-impact">{ins.get("impact", "")}</div>
</div>
</div>''', unsafe_allow_html=True)
    with tab_raw:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Overall Score", f"{data.get('overall_score', 0)}/100")
        c2.metric("GEO Score", f"{data.get('geo_score', 0)}/100")
        c3.metric("AI Score", f"{data.get('ai_score', 0)}/100")
        c4.metric("SEO Score", f"{data.get('seo_score', 0)}/100")
    st.markdown('</div>', unsafe_allow_html=True)

    # 4. Full 2-Column Grid of ALL Audit Dimensions
    geo = data.get("geo_report") or {}
    cit_mod = geo.get("citation_readiness") or {}
    ent_mod = geo.get("entity_clarity") or {}
    ext_mod = geo.get("extractability") or {}
    tru_mod = geo.get("trust_signals") or {}
    ove_mod = geo.get("overview_readiness") or {}
    inf_mod = geo.get("information_gain") or {}

    crawl_mod = (data.get("crawlability_report") or {}).get("crawlability") or {}
    schema_mod = (data.get("crawlability_report") or {}).get("schema_depth") or {}
    kg_mod = (data.get("entity_report") or {}).get("entity_kg") or {}
    cont_mod = (data.get("content_quality_report") or {}).get("content_quality") or {}
    off_mod = (data.get("content_quality_report") or {}).get("off_page") or {}
    auth_mod = (data.get("external_authority_report") or {}).get("external_authority") or {}
    ai_v_mod = (data.get("ai_visibility_report") or {}).get("ai_visibility") or {}
    seo_mod = data.get("seo_module") or {}

    # SVG Icons
    i_cit = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>'
    i_ent = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1 4-10z"/></svg>'
    i_ext = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg>'
    i_tru = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
    i_ove = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>'
    i_inf = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="9" y1="18" x2="15" y2="18"/><line x1="10" y1="22" x2="14" y2="22"/><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14"/></svg>'
    i_cra = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>'
    i_sch = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>'
    i_kg  = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>'
    i_con = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>'
    i_off = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>'
    i_aut = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="8" r="7"/><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"/></svg>'
    i_aiv = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'
    i_seo = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>'

    cards = [
        render_dimension_card_html("AI Citation Readiness", i_cit, cit_mod.get("score", 70), cit_mod.get("checks", []), "green"),
        render_dimension_card_html("Brand / Entity Clarity", i_ent, ent_mod.get("score", 75), ent_mod.get("checks", []), "cyan"),
        render_dimension_card_html("AI Extractability & Structure", i_ext, ext_mod.get("score", 65), ext_mod.get("checks", []), "purple"),
        render_dimension_card_html("AI Trust Signals", i_tru, tru_mod.get("score", 80), tru_mod.get("checks", []), "blue"),
        render_dimension_card_html("AI Overview Readiness", i_ove, ove_mod.get("score", 60), ove_mod.get("checks", []), "amber"),
        render_dimension_card_html("Information Gain & Originality", i_inf, inf_mod.get("score", 70), inf_mod.get("checks", []), "indigo"),
        render_dimension_card_html("Technical AI Crawlability", i_cra, crawl_mod.get("score", 85), crawl_mod.get("checks", []), "rose"),
        render_dimension_card_html("Schema Markup Depth", i_sch, schema_mod.get("score", 65), schema_mod.get("checks", []), "teal"),
        render_dimension_card_html("Entity & Knowledge Graph", i_kg, kg_mod.get("score", 70), kg_mod.get("checks", []), "cyan"),
        render_dimension_card_html("Content Quality & Readability", i_con, cont_mod.get("score", 80), cont_mod.get("checks", []), "green"),
        render_dimension_card_html("Off-Page Citation Authority", i_off, off_mod.get("score", 65), off_mod.get("checks", []), "blue"),
        render_dimension_card_html("External Profile Validation", i_aut, auth_mod.get("score", 75), auth_mod.get("checks", []), "purple"),
        render_dimension_card_html("Live AI Visibility (ChatGPT)", i_aiv, ai_v_mod.get("score", 70), ai_v_mod.get("checks", []), "amber"),
        render_dimension_card_html("Traditional SEO Signals", i_seo, seo_mod.get("score", 85), seo_mod.get("checks", []), "teal"),
    ]

    grid_cards_html = "\n".join(cards)

    st.markdown(f'''<div class="lp-gated-preview-wrap lp-fade" style="margin-top:20px;">
<div class="lp-gated-grid">
{grid_cards_html}
</div>
</div>''', unsafe_allow_html=True)

    # 5. External Profile Validation Details (if available)
    if data.get("external_validation"):
        _render_external_profiles(data)

    # 6. Live AI Visibility Details (if available)
    if data.get("ai_visibility_report"):
        _render_ai_test_results(data)

    # 7. Action Buttons & Export Downloads
    st.markdown('''<div class="cta-block" style="max-width:1240px;margin:30px auto 20px;text-align:center;">
<div class="cta-eye">Complete Analysis Export</div>
<div class="cta-h">Save or Export Your Full GEO Report</div>
<div class="cta-s">Download a print-ready executive PDF report or export raw audit data in JSON or CSV format.</div>
</div>''', unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 1, 1])
    with c1:
        try:
            pdf_bytes = generate_pdf(data)
            st.download_button("📄  Download PDF Report", data=pdf_bytes, file_name=f"geo_audit_{clean_dom}.pdf", mime="application/pdf", use_container_width=True)
        except Exception as e:
            st.button("📄 Download PDF Report", disabled=True, use_container_width=True)
    with c2:
        st.download_button("⬇️  Download JSON Data", data=json.dumps(data, indent=2), file_name=f"geo_audit_{clean_dom}.json", mime="application/json", use_container_width=True)
    with c3:
        csv_data = export_csv()
        if csv_data:
            st.download_button("📊  Export All Leads CSV", data=csv_data, file_name="seo_audit_leads.csv", mime="text/csv", use_container_width=True)



# ── Landing Page ──────────────────────────────────────────────────────────────
def render_landing_page():
    """Render landing page with public audit form and matching Figma design."""

    st.markdown(render_navbar("home"), unsafe_allow_html=True)

    # Hero top title & description (always shown on Hero)
    st.markdown('''
    <div class="lp-hero-card-top lp-fade">
      <h1>Free AI SEO Audit</h1>
      <p class="lp-hero-desc">
        Analyze how visible your website is across AI search engines and generative
        platforms. Get an instant audit report with actionable recommendations to improve
        discoverability, authority, and AI citation readiness.
      </p>
    </div>
    ''', unsafe_allow_html=True)

    hero_slot = st.empty()

    # If an audit was completed, show the Hero Result Card and Gated 2-Column Report (Image 2)
    if st.session_state.get("public_report"):
        rep = st.session_state.public_report
        data = rep if isinstance(rep, dict) else _report_to_dict(rep)
        url = rep.get("url", "") if isinstance(rep, dict) else getattr(rep, "url", "")
        err = data.get("error")
        if err:
            hero_slot.empty()
            render_audit_error_card(err, data.get("error_details"), url=url, fetch_time_ms=data.get("fetch_time_ms", 0))
            c_e1, c_e2, c_e3 = st.columns([1.2, 1, 1.2])
            with c_e2:
                if st.button("← Try Another Website", type="primary", use_container_width=True, key="pub_err_retry"):
                    st.session_state.public_report = None
                    st.rerun()
        else:
            domain = urlparse(url).netloc.replace("www.", "") or url
            hero_slot.markdown(render_hero_result_card(data, domain), unsafe_allow_html=True)
            st.markdown(render_gated_two_column_report(data, domain), unsafe_allow_html=True)

    else:
        form_errs = st.session_state.get("hero_form_errors", {})
        url_err = form_errs.get("url")
        email_err = form_errs.get("email")

        with hero_slot.container():
            # Hero Interactive Input Form (Figma node 126-907)
            st.markdown('<div class="lp-hero-form">', unsafe_allow_html=True)
            col_sp1, col_form, col_sp2 = st.columns([1, 2.3, 1])
            with col_form:
                with st.form("hero_public_audit_form", clear_on_submit=False):
                    c_u, c_e = st.columns(2)
                    with c_u:
                        hero_url = st.text_input("Website URL", placeholder="https://yourwebsite.com", label_visibility="collapsed", key="hero_input_url")
                        if url_err:
                            st.markdown(f'<div class="lp-input-err">{url_err}</div>', unsafe_allow_html=True)
                    with c_e:
                        hero_email = st.text_input("Your Email", placeholder="Your Email (Required)", label_visibility="collapsed", key="hero_input_email")
                        if email_err:
                            st.markdown(f'<div class="lp-input-err">{email_err}</div>', unsafe_allow_html=True)
                    
                    hero_submit = st.form_submit_button("Run GEO Audit  →", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

            # Hero bottom platforms
            st.markdown('''
            <div class="lp-hero-card-bot lp-fade">
              <div class="lp-platforms">
                <span class="lp-platforms-label">Checks visibility across</span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M22.2819 9.8211a5.9847 5.9847 0 0 0-.5157-4.9108 6.0462 6.0462 0 0 0-6.5098-2.9A6.0651 6.0651 0 0 0 4.9807 4.1818a5.9847 5.9847 0 0 0-3.9977 2.9 6.0462 6.0462 0 0 0 .7427 7.0966 5.98 5.98 0 0 0 .511 4.9107 6.051 6.051 0 0 0 6.5146 2.9001A5.9847 5.9847 0 0 0 13.259 24a6.0557 6.0557 0 0 0 5.7718-4.2058 5.9894 5.9894 0 0 0 3.9977-2.9001 6.0557 6.0557 0 0 0-.7466-7.0729zm-9.022 12.6081a4.4755 4.4755 0 0 1-2.8764-1.0408l.1419-.0804 4.7783-2.7582a.7948.7948 0 0 0 .3927-.6813v-6.7369l2.02 1.1683a.071.071 0 0 1 .038.052v5.5826a4.504 4.504 0 0 1-4.4945 4.4947zm-9.6647-4.1254a4.4708 4.4708 0 0 1-.5346-3.0137l.142.0852 4.783 2.7582a.7712.7712 0 0 0 .7806 0l5.8428-3.3685v2.3324a.0804.0804 0 0 1-.0332.0615L9.74 19.9502a4.4992 4.4992 0 0 1-6.1448-1.6464zM2.3408 7.8956a4.485 4.485 0 0 1 2.3655-1.9728V11.6a.7664.7664 0 0 0 .3879.6765l5.8144 3.3543-2.0201 1.1683a.0757.0757 0 0 1-.071 0l-4.8303-2.7866A4.504 4.504 0 0 1 2.3408 7.872zm16.597 3.8558L13.1038 8.364 15.1192 7.2a.0757.0757 0 0 1 .071 0l4.8303 2.7913a4.4944 4.4944 0 0 1-.6765 8.1042v-5.6772a.79.79 0 0 0-.407-.6666zm2.0107-3.0231l-.142-.0852-4.7735-2.7818a.7759.7759 0 0 0-.7854 0L9.409 9.2297V6.8974a.0662.0662 0 0 1 .0284-.0615l4.8303-2.7866a4.4992 4.4992 0 0 1 6.6802 4.664zM8.3065 12.863l-2.02-1.1636a.0804.0804 0 0 1-.038-.0567V6.0748a4.4992 4.4992 0 0 1 7.3757-3.4537l-.142.0805L8.704 5.4598a.7948.7948 0 0 0-.3927.6813v6.7219h-.0048zm1.093 1.2587l2.6026-1.5002 2.6026 1.5002v2.9957L12 20.1176l-2.6005-1.4955v-3.0004z"/></svg>
                  </span> ChatGPT
                </span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M12 0C12 6.627 6.627 12 0 12c6.627 0 12 5.373 12 12 0-6.627 5.373-12 12-12-6.627 0-12-5.373-12-12z"/></svg>
                  </span> Gemini
                </span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a1 1 0 0 1 1 1v6.586l4.657-4.657a1 1 0 1 1 1.414 1.414L14.414 11H21a1 1 0 1 1 0 2h-6.586l4.657 4.657a1 1 0 0 1-1.414 1.414L13 14.414V21a1 1 0 1 1-2 0v-6.586l-4.657 4.657a1 1 0 0 1-1.414-1.414L9.586 13H3a1 1 0 1 1 0-2h6.586L4.929 6.343a1 1 0 0 1 1.414-1.414L11 9.586V3a1 1 0 0 1 1-1z"/></svg>
                  </span> Claude
                </span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18M3 12h18M6 6l12 12M18 6L6 18"/></svg>
                  </span> Perplexity
                </span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/></svg>
                  </span> Google AI
                </span>
              </div>
            </div>
            ''', unsafe_allow_html=True)

        # Process submission with live progress bar (Image 1)
        if hero_submit:
            errs = validate(hero_url, hero_email)
            if errs:
                st.session_state.hero_form_errors = errs
                st.rerun()
            else:
                st.session_state.hero_form_errors = {}
                norm_url = hero_url if hero_url.startswith("http") else "https://" + hero_url
                st.session_state.public_url = norm_url
                st.session_state.public_email = hero_email
                dom = urlparse(norm_url).netloc.replace("www.", "") or norm_url

                _cb = _make_progress_callback(hero_slot, dom)

                _cb(5, "Preparing analysis...")
                report = run_audit(
                    norm_url, hero_email,
                    full_site=True,
                    progress_callback=_cb
                )
                _cb(98, "Saving audit report to database...")
                save_audit(report)
                _cb(100, "Audit complete!")
                time.sleep(0.4)

                hero_slot.empty()
                st.session_state.public_report = report
                st.session_state.page = "landing"
                st.query_params["page"] = "landing"
                st.rerun()

    # How it works, FAQ, CTA block, Footer
    st.markdown('''
    <!-- ── HOW IT WORKS ─────────────────────────────────────────── -->
    <div class="lp-how" id="how-it-works">
      <h2>How it works</h2>
      <p class="lp-how-desc" style="text-align: center; margin-left: auto; margin-right: auto;">Our AI SEO audit scans your website across key AI search and content-readiness signals, then generates a detailed report with improvement opportunities in minutes.</p>

      <div class="lp-steps-row">
        <div class="lp-steps-line"></div>
        <div class="lp-step-item lp-fade lp-fd1">
          <div class="lp-step-circle">01</div>
          <div class="lp-step-card">
            <h3>Enter your website URL</h3>
            <p>Paste your website link to begin the audit. No signup required.</p>
          </div>
        </div>
        <div class="lp-step-item lp-fade lp-fd2">
          <div class="lp-step-circle">02</div>
          <div class="lp-step-card">
            <h3>We scan and analyze</h3>
            <p>The tool checks your content structure, technical SEO, AI readability, authority signals, and discoverability factors.</p>
          </div>
        </div>
        <div class="lp-step-item lp-fade lp-fd3">
          <div class="lp-step-circle">03</div>
          <div class="lp-step-card">
            <h3>Get your AI SEO score</h3>
            <p>See how AI platforms and search engines interpret, trust, and surface your website.</p>
          </div>
        </div>
        <div class="lp-step-item lp-fade lp-fd4">
          <div class="lp-step-circle">04</div>
          <div class="lp-step-card">
            <h3>Improve what matters</h3>
            <p>Receive prioritized recommendations to strengthen visibility, citations, and AI search performance.</p>
          </div>
        </div>
      </div>
    </div>

    <!-- ── FAQ ───────────────────────────────────────────────────── -->
    <div class="lp-faq" id="faq">
      <h2>Frequently Asked Questions</h2>
      <p class="lp-faq-desc">Everything you need to know about AI SEO audits and optimizing for AI-powered search.</p>

      <details class="lp-faq-item" open>
        <summary class="lp-faq-q">
          <span>What is an AI SEO audit?</span>
          <span class="lp-faq-chevron">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
          </span>
        </summary>
        <div class="lp-faq-a">An AI SEO audit evaluates how well your website is optimized for AI-driven search engines and generative platforms like ChatGPT, Perplexity, Gemini, and Claude. It analyzes factors like content clarity, entity authority, structured data, technical performance, and AI citation readiness.</div>
      </details>

      <details class="lp-faq-item">
        <summary class="lp-faq-q">
          <span>How does the audit analyze my website?</span>
          <span class="lp-faq-chevron">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
          </span>
        </summary>
        <div class="lp-faq-a">Our tool scans your website across key AI search and content-readiness signals—inspecting internal structure, metadata, robots.txt crawler policies, structured schema, external trust profiles (Trustpilot, G2, Crunchbase, Wikipedia), and content depth to generate a comprehensive audit score in minutes.</div>
      </details>

      <details class="lp-faq-item">
        <summary class="lp-faq-q">
          <span>What metrics does the audit check?</span>
          <span class="lp-faq-chevron">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
          </span>
        </summary>
        <div class="lp-faq-a">The audit evaluates 30+ critical parameters divided into AI Readiness and Technical SEO categories: AI crawler accessibility (GPTBot, ClaudeBot), Schema &amp; JSON-LD markup, domain authority, semantic topic depth, internal/external entity linking, page speed, mobile responsiveness, and trust validations.</div>
      </details>

      <details class="lp-faq-item">
        <summary class="lp-faq-q">
          <span>Why is AI SEO important?</span>
          <span class="lp-faq-chevron">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
          </span>
        </summary>
        <div class="lp-faq-a">Generative AI search engines and AI assistants are rapidly changing how users find solutions and products. If your website is not optimized for AI discovery, citations, and crawler access, your business risks becoming invisible to millions of AI-driven queries.</div>
      </details>

      <details class="lp-faq-item">
        <summary class="lp-faq-q">
          <span>How can I improve my AI SEO score?</span>
          <span class="lp-faq-chevron">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
          </span>
        </summary>
        <div class="lp-faq-a">You can improve your score by resolving technical crawl blocks in robots.txt, implementing structured schema types, establishing verified profiles on third-party authority networks, formatting content into direct answer-friendly structures (lists, definitions, tables), and providing clear semantic context.</div>
      </details>
    </div>

    <!-- ── FAQ END ───────────────────────────────────────────────── -->
    ''', unsafe_allow_html=True)
    cta_href = _nav_href("dashboard") if st.session_state.get("user") else _nav_href("auth")
    cta_lbl = "Go to Dashboard" if st.session_state.get("user") else "Get Started"
    st.markdown(f'''
    <!-- ── CTA BLOCK ────────────────────────────────────────────── -->
    <div class="lp-cta-block">
      <h2>Want Continuous AI SEO Monitoring?</h2>
      <p>Track your AI search visibility over time, identify optimization opportunities, monitor performance changes, and stay ahead as AI search evolves.</p>
      <a href="{cta_href}" target="_self" class="lp-cta-btn">{cta_lbl}</a>
    </div>
    ''', unsafe_allow_html=True)
    st.markdown(render_footer(), unsafe_allow_html=True)


# ── Public Gated Preview Report ───────────────────────────────────────────────
def render_public_preview_report(report):
    """Render the gated partial report with overall score and login CTA gate."""
    if isinstance(report, dict):
        data = report
        url = data.get("url", "")
    else:
        url = getattr(report, "url", "")
        data = _report_to_dict(report)

    domain = urlparse(url).netloc.replace("www.","") or url

    st.markdown(render_navbar("report"), unsafe_allow_html=True)
    st.markdown('<div style="max-width:1280px;margin:0 auto;padding:24px 30px;">', unsafe_allow_html=True)

    # Top Action Bar
    c_btn1, c_btn2 = st.columns([3, 1])
    with c_btn1:
        st.markdown(f'<div style="font-family:\'DM Sans\',sans-serif;font-size:1.5rem;font-weight:800;color:#111827;margin-top:10px;">AI SEO Audit Preview &mdash; <span style="color:#0284C7;">{domain}</span></div>', unsafe_allow_html=True)
    with c_btn2:
        if st.button("← New Audit", use_container_width=True, key="preview_new_audit_btn"):
            st.session_state.public_report = None
            st.session_state.page = "landing"
            st.query_params["page"] = "landing"
            st.rerun()

    # Score Banner
    render_banner(data, domain)

    # Executive Summary Box
    summary_txt = data.get("summary") or "This audit preview evaluates your site's readiness for AI search engines like ChatGPT, Gemini, and Claude. Log in to unlock all 30+ check breakdowns, entity analysis, and code fixes."
    st.markdown(f'<div class="sum-box">{summary_txt}</div>', unsafe_allow_html=True)

    # Stats Overview Row
    geo = data.get("geo_report",{})
    seo_mod = data.get("seo_module",{})
    all_checks = []
    for rkey, mkey, _, _ in NEW_MODULES:
        mod = (data.get(rkey) or {}).get(mkey, {})
        if mod: all_checks.extend(mod.get("checks", []))
    if geo:
        for gkey in ["citation_readiness","entity_clarity","extractability","trust_signals","overview_readiness","information_gain"]:
            mod = geo.get(gkey, {})
            if mod: all_checks.extend(mod.get("checks", []))
    if seo_mod:
        all_checks.extend(seo_mod.get("checks", []))

    fails  = sum(1 for c in all_checks if c.get("status")=="fail")
    warns  = sum(1 for c in all_checks if c.get("status")=="warn")
    passes = sum(1 for c in all_checks if c.get("status")=="pass")

    sc1, sc2, sc3, sc4 = st.columns(4)
    with sc1: st.markdown(f'<div class="stat-box"><span style="font-size:.83rem;color:#4a4540;">Total Checks</span><span class="stat-val" style="color:#0d0d0d;">{len(all_checks)}</span></div>', unsafe_allow_html=True)
    with sc2: st.markdown(f'<div class="stat-box"><span style="font-size:.83rem;color:#4a4540;">❌ Failed</span><span class="stat-val" style="color:#c84b2f;">{fails}</span></div>', unsafe_allow_html=True)
    with sc3: st.markdown(f'<div class="stat-box"><span style="font-size:.83rem;color:#4a4540;">⚠️ Warnings</span><span class="stat-val" style="color:#c8962f;">{warns}</span></div>', unsafe_allow_html=True)
    with sc4: st.markdown(f'<div class="stat-box"><span style="font-size:.83rem;color:#4a4540;">✅ Passed</span><span class="stat-val" style="color:#2a8a5e;">{passes}</span></div>', unsafe_allow_html=True)

    # Preview Top Critical Checks
    st.markdown('<div class="sec-label">Sample Critical Module Findings</div>', unsafe_allow_html=True)
    for rkey, mkey, label, is_crit in NEW_MODULES[:2]:
        render_new_module(rkey, mkey, label, is_crit, data)

    # ── GATED LOCK CARD ──────────────────────────────────────────────
    st.markdown('''
    <div class="lp-gated-lock-card">
      <div class="lp-lock-badge">🔒</div>
      <h3>Unlock Complete AI SEO Audit &amp; Fix Roadmap</h3>
      <p>Log in or create a free account to access all 30+ in-depth checks, step-by-step code fixes, external authority audits (Trustpilot, G2, Crunchbase, Wikipedia), downloadable PDF report, and continuous AI monitoring.</p>
    </div>
    ''', unsafe_allow_html=True)

    c_g1, c_g2, c_g3 = st.columns([1, 1, 1])
    with c_g1:
        if st.button("🔑 Log In to View Full Report", type="primary", use_container_width=True, key="g_login"):
            st.session_state.page = "auth"
            st.session_state.auth_tab = "Login"
            st.query_params["page"] = "auth"
            st.rerun()
    with c_g2:
        if st.button("✨ Create Free Account", use_container_width=True, key="g_reg"):
            st.session_state.page = "auth"
            st.session_state.auth_tab = "Register"
            st.query_params["page"] = "auth"
            st.rerun()
    with c_g3:
        if st.button("← Audit Another Site", use_container_width=True, key="g_another"):
            st.session_state.public_report = None
            st.session_state.page = "landing"
            st.query_params["page"] = "landing"
            st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown(render_footer(), unsafe_allow_html=True)


# ── Unified Auth Page ─────────────────────────────────────────────────────────
def render_auth_page():
    """Render login, registration, and forgot password with consistent header & footer."""
    st.markdown(render_navbar("auth"), unsafe_allow_html=True)
    
    col_l, col_m, col_r = st.columns([1, 1.4, 1])
    with col_m:
        st.markdown('''
        <div class="lp-auth-card">
          <h2>AI GEO Audit Access</h2>
          <p>Login or create a free account to unlock full reports, export PDFs, and access continuous tracking.</p>
        </div>
        ''', unsafe_allow_html=True)

        prefill = st.session_state.get("public_email", "")
        tab1, tab2, tab3 = st.tabs(["Login", "Register", "Forgot Password"])

        with tab1:
            st.markdown('<div style="text-align:left;margin-top:12px;">', unsafe_allow_html=True)
            l_email = st.text_input("Email", value=prefill, key="auth_l_email")
            l_pwd = st.text_input("Password", type="password", key="auth_l_pwd")
            st.markdown('</div>', unsafe_allow_html=True)
            if st.button("Login", type="primary", use_container_width=True, key="auth_btn_l"):
                user = get_user_by_email(l_email)
                if user and verify_password(l_pwd, user["password_hash"]):
                    token = make_session_token(user["email"])
                    st.session_state.user = user
                    st.session_state.session_token = token
                    st.query_params["session"] = token
                    st.query_params["page"] = "dashboard"
                    st.success("Logged in successfully!")
                    if st.session_state.get("public_report"):
                        st.session_state.report = st.session_state.public_report
                        st.session_state.show_results = True
                    st.session_state.page = "dashboard"
                    st.rerun()
                else:
                    st.error("Invalid email or password.")

        with tab2:
            st.markdown('<div style="text-align:left;margin-top:12px;">', unsafe_allow_html=True)
            r_email = st.text_input("Email", value=prefill, key="auth_r_email")
            r_pwd = st.text_input("Password", type="password", key="auth_r_pwd")
            r_pwd2 = st.text_input("Confirm Password", type="password", key="auth_r_pwd2")
            st.markdown('</div>', unsafe_allow_html=True)
            if st.button("Create Account", type="primary", use_container_width=True, key="auth_btn_r"):
                if r_pwd != r_pwd2:
                    st.error("Passwords do not match.")
                elif not validators.email(r_email):
                    st.error("Invalid email address.")
                elif len(r_pwd) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    uid = create_user(r_email, hash_password(r_pwd))
                    if uid:
                        user = get_user_by_email(r_email)
                        token = make_session_token(user["email"])
                        st.session_state.user = user
                        st.session_state.session_token = token
                        st.query_params["session"] = token
                        st.query_params["page"] = "dashboard"
                        st.success("Account created successfully!")
                        if st.session_state.get("public_report"):
                            st.session_state.report = st.session_state.public_report
                            st.session_state.show_results = True
                        st.session_state.page = "dashboard"
                        st.rerun()
                    else:
                        st.error("Email already exists. Please log in.")

        with tab3:
            st.markdown('<div style="text-align:left;margin-top:12px;">', unsafe_allow_html=True)
            f_email = st.text_input("Email", value=prefill, key="auth_f_email")
            st.markdown('</div>', unsafe_allow_html=True)
            if st.button("Reset Password", use_container_width=True, key="auth_btn_f"):
                user = get_user_by_email(f_email)
                if user:
                    temp_pwd = generate_temp_password()
                    update_user_password(f_email, hash_password(temp_pwd))
                    if send_forgot_password_email(f_email, temp_pwd):
                        st.success("A temporary password has been sent to your email.")
                    else:
                        st.error("Failed to send email.")
                else:
                    st.error("Email not found.")

        st.markdown('<div style="margin-bottom:60px;"></div>', unsafe_allow_html=True)

    st.markdown(render_footer(), unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────
def gc(s):
    return "red" if s<=40 else ("amber" if s<=70 else "green")

def grade_label(s):
    return "Poor" if s<=40 else ("Average" if s<=70 else "Strong")

STATUS_C  = {"fail":"#c84b2f","warn":"#c8962f","pass":"#2a8a5e"}
STATUS_BG = {"fail":"#fde8e5","warn":"#fdf3e0","pass":"#e4f5ec"}
STATUS_IC = {"fail":"❌","warn":"⚠️","pass":"✅"}
CHIP_CLS  = {"fail":"chip-f","warn":"chip-w","pass":"chip-p"}

def validate(url, email):
    e = {}
    if not url.strip(): e["url"] = "Please enter a website URL."
    else:
        test = url if url.startswith("http") else "https://"+url
        if not validators.url(test): e["url"] = "Please enter a valid URL."
    if not email.strip(): e["email"] = "Email is required."
    elif not validators.email(email): e["email"] = "Please enter a valid email address."
    return e

def render_banner(data, domain):
    s = data["overall_score"]; sc = data.get("seo_score",0); ai = data.get("ai_score",0)
    geo = data.get("geo_report",{}); geo_score = geo.get("geo_score",0) if geo else 0
    ext_auth_score = (data.get("external_authority_report") or {}).get("external_authority_score", 0)
    ai_vis_score = (data.get("ai_visibility_report") or {}).get("ai_visibility_score", 0)
    grade = data["overall_grade"]; color = gc(s)
    saved = f" · Saved {data['saved_at']}" if data.get("saved_at") else ""
    kw_tag = f" · Keyword: <em>{data.get('keyword','')}</em>" if data.get("keyword") else ""
    st.markdown(f"""
    <div class="score-banner">
      <div>
        <div class="score-eye">Overall Score</div>
        <div class="score-big">{s}</div>
        <div class="score-eye">out of 100</div>
      </div>
      <div class="score-pair">
        <div class="score-pill-box">
          <div class="pill-num sg-{'r' if geo_score<=40 else 'a' if geo_score<=70 else 'g'}">{geo_score}</div>
          <div class="pill-label">GEO Score</div>
        </div>
        <div class="score-pill-box">
          <div class="pill-num sg-{'r' if ai<=40 else 'a' if ai<=70 else 'g'}">{ai}</div>
          <div class="pill-label">AI Score</div>
        </div>
        <div class="score-pill-box">
          <div class="pill-num sg-{'r' if ext_auth_score<=40 else 'a' if ext_auth_score<=70 else 'g'}">{ext_auth_score}</div>
          <div class="pill-label">Ext Authority</div>
        </div>
        <div class="score-pill-box">
          <div class="pill-num sg-{'r' if ai_vis_score<=40 else 'a' if ai_vis_score<=70 else 'g'}">{ai_vis_score}</div>
          <div class="pill-label">AI Visibility</div>
        </div>
        <div class="score-pill-box">
          <div class="pill-num sg-{'r' if sc<=40 else 'a' if sc<=70 else 'g'}">{sc}</div>
          <div class="pill-label">SEO Score</div>
        </div>
      </div>
      <div class="score-right">
        <span class="score-eye">Overall Grade</span>
        <span class="sg-{color[0]}">{grade}</span>
        <span class="score-sub">{domain}{saved}</span>
        <span class="score-sub" style="color:rgba(255,255,255,.4)">{kw_tag}</span>
      </div>
    </div>""", unsafe_allow_html=True)

EFFORT_CLS = {"quick": "effort-q", "medium": "effort-m", "complex": "effort-c"}
EFFORT_LBL = {"quick": "⚡ Quick Win", "medium": "🔧 Medium", "complex": "🏗️ Complex"}

def render_check_cards(checks):
    for c in checks:
        st_c = STATUS_C.get(c["status"],"#888")
        st_bg = STATUS_BG.get(c["status"],"#f5f5f5")
        chip = CHIP_CLS.get(c["status"],"")
        effort = c.get("effort", "medium")
        effort_html = f'<span class="{EFFORT_CLS.get(effort,"effort-m")}">{EFFORT_LBL.get(effort,"🔧 Medium")}</span>'
        fix_html = (f'<div class="fix-box"><div class="fix-lbl">🔧 How to fix</div>'
                    f'<div class="fix-txt">{c.get("how_to_fix","")}</div></div>'
                    if c["status"] in ("fail","warn") else "")
        details_html = ""
        if c.get("details"):
            d_items = "".join([f'<li style="margin-bottom:6px;">{d}</li>' for d in c["details"]])
            details_html = f'<div style="margin-top:10px;padding:10px;background:var(--cc-bg,#f9f9f9);border:1px solid rgba(13,13,13,0.05);border-radius:6px;font-size:0.82rem;max-height:220px;overflow-y:auto;color:#3a3530;"><strong style="font-family:\'Syne\',sans-serif;font-size:0.85rem;">Detailed Issues ({len(c["details"])}):</strong><ul style="margin-top:6px;padding-left:20px;">{d_items}</ul></div>'
        st.markdown(f"""
        <div class="chk-card" style="--cc:{st_c};--cc-bg:{st_bg};">
          <div class="chk-header">
            <div style="display:flex;align-items:center;gap:8px;">
              <span class="chip {chip}">{c['status'].upper()}</span>
              {effort_html}
              <span class="chk-name">{c['name']}</span>
            </div>
            <span class="chk-badge">{c['score']}/{c['max_score']} pts</span>
          </div>
          <div class="found-box">🔍 <strong>What we found:</strong> {c['found']}</div>
          <div class="impact-box">💥 <strong>Impact:</strong> {c['impact']}</div>
          {fix_html}
          {details_html}
        </div>""", unsafe_allow_html=True)

NEW_MODULES = [
    ("crawlability_report", "crawlability",   "🕷️ Technical AI Crawlability",      True),
    ("crawlability_report", "schema_depth",   "🗂️ Schema Markup Depth",            True),
    ("entity_report",       "entity_kg",      "🕸️ Entity & Knowledge Graph",        True),
    ("content_quality_report", "content_quality", "📖 Content Quality & LLM Readability", False),
    ("content_quality_report", "off_page",    "🔗 Off-Page & Citation Authority",   False),
    ("external_authority_report", "external_authority", "🌐 External Authority",     True),
    ("ai_visibility_report", "ai_visibility",  "🤖 AI Visibility",                  True),
]

def render_new_module(report_key, mod_key, label, is_critical, data):
    """Render a module from the new crawlability/entity/content_quality reports."""
    report = data.get(report_key, {})
    if not report:
        return
    mod = report.get(mod_key, {})
    if not mod:
        return
    checks = mod.get("checks", [])
    score  = mod.get("score", 0)
    fails  = sum(1 for c in checks if c["status"] == "fail")
    warns  = sum(1 for c in checks if c["status"] == "warn")
    passes = sum(1 for c in checks if c["status"] == "pass")
    crit_badge = '🚨 CRITICAL' if is_critical else ''
    sorted_c = sorted(checks, key=lambda c:(0 if c["status"]=="fail" else 1 if c["status"]=="warn" else 2))
    header = f"{label}{crit_badge}: {score}/100  ·  ❌ {fails}  ·  ⚠️ {warns}  ·  ✅ {passes}"
    with st.expander(header, expanded=(fails > 0)):
        t_all, t_fail, t_warn, t_pass = st.tabs(["All", "Failed", "Warnings", "Passed"])
        with t_all:  render_check_cards(sorted_c)
        with t_fail: render_check_cards([c for c in sorted_c if c["status"]=="fail"])
        with t_warn: render_check_cards([c for c in sorted_c if c["status"]=="warn"])
        with t_pass: render_check_cards([c for c in sorted_c if c["status"]=="pass"])


def render_fix_roadmap(data):
    """Fix Roadmap: all fail/warn checks sorted by effort then impact."""
    all_checks = []
    # Gather from all modules (including new external authority + AI visibility)
    for rkey, mkey, _, _ in NEW_MODULES:
        mod = (data.get(rkey) or {}).get(mkey, {})
        all_checks.extend(mod.get("checks", []))
    geo = data.get("geo_report", {})
    if geo:
        for gkey in ["citation_readiness","entity_clarity","extractability","trust_signals","overview_readiness","information_gain"]:
            mod = geo.get(gkey, {})
            if mod: all_checks.extend(mod.get("checks", []))
    seo = data.get("seo_module", {})
    if seo: all_checks.extend(seo.get("checks", []))

    bad = [c for c in all_checks if c.get("status") in ("fail", "warn")]
    effort_order = {"quick": 0, "medium": 1, "complex": 2}
    bad_sorted = sorted(bad, key=lambda c: (
        effort_order.get(c.get("effort", "medium"), 1),
        0 if c.get("status") == "fail" else 1,
        -(c.get("max_score", 0) - c.get("score", 0))
    ))
    quick = [c for c in bad_sorted if c.get("effort") == "quick"]
    medium = [c for c in bad_sorted if c.get("effort") == "medium"]
    complex_ = [c for c in bad_sorted if c.get("effort") == "complex"]
    st.markdown(f"""<div style="background:#f0f7ff;border:1.5px solid #b0d0f0;border-radius:8px;padding:12px 16px;margin-bottom:12px;">
      <strong>📋 Fix Roadmap</strong> — {len(quick)} Quick Wins · {len(medium)} Medium · {len(complex_)} Complex tasks
      <br><small style="color:#6b6660;">Sorted by effort level. Start with Quick Wins for fastest GEO score gains.</small>
    </div>""", unsafe_allow_html=True)
    if quick:
        st.markdown("**⚡ Quick Wins** *(< 1 day)*")
        render_check_cards(quick)
    if medium:
        st.markdown("**🔧 Medium Effort** *(1–3 days)*")
        render_check_cards(medium)
    if complex_:
        st.markdown("**🏗️ Complex** *(3+ days)*")
        render_check_cards(complex_)

GEO_MODULES = [
    ("citation_readiness",  "🤖 AI Citation Readiness"),
    ("entity_clarity",      "🏢 Brand / Entity Clarity"),
    ("extractability",      "⚡ AI Extractability"),
    ("trust_signals",       "🛡️ AI Trust Signals"),
    ("overview_readiness",  "📋 AI Overview Readiness"),
    ("information_gain",    "💡 Information Gain / Originality"),
]

def _all_geo_checks(geo):
    """Flatten all checks from all 6 GEO modules."""
    out = []
    for key, _ in GEO_MODULES:
        mod = geo.get(key, {})
        out.extend(mod.get("checks", []))
    return out

def render_geo_modules(geo):
    """Render each of the 6 GEO module expanders."""
    for key, label in GEO_MODULES:
        mod = geo.get(key, {})
        if not mod:
            continue
        checks = mod.get("checks", [])
        score  = mod.get("score", 0)
        fails  = sum(1 for c in checks if c["status"] == "fail")
        warns  = sum(1 for c in checks if c["status"] == "warn")
        passes = sum(1 for c in checks if c["status"] == "pass")
        sorted_c = sorted(checks, key=lambda c:(0 if c["status"]=="fail" else 1 if c["status"]=="warn" else 2))
        header = f"{label}: {score}/100  ·  ❌ {fails}  ·  ⚠️ {warns}  ·  ✅ {passes}"
        with st.expander(header, expanded=(fails > 0)):
            t_all, t_fail, t_warn, t_pass = st.tabs(["All", "Failed", "Warnings", "Passed"])
            with t_all:  render_check_cards(sorted_c)
            with t_fail: render_check_cards([c for c in sorted_c if c["status"]=="fail"])
            with t_warn: render_check_cards([c for c in sorted_c if c["status"]=="warn"])
            with t_pass: render_check_cards([c for c in sorted_c if c["status"]=="pass"])

def render_geo_opportunity(opp):
    """Render the GEO Opportunity Score section."""
    if not opp:
        return
    gap  = opp.get("gap_score", 0)
    score = opp.get("score", 0)
    checks = opp.get("checks", [])
    color = "#c84b2f" if gap >= 50 else ("#c8962f" if gap >= 25 else "#2a8a5e")
    st.markdown(f"""
    <div style="background:#0d0d0d;border-radius:10px;padding:1.4rem 1.8rem;margin-bottom:1rem;">
      <div style="font-size:10px;letter-spacing:.15em;text-transform:uppercase;color:rgba(255,255,255,.45);margin-bottom:4px;">GEO Opportunity Gap</div>
      <div style="display:flex;align-items:center;gap:1.5rem;flex-wrap:wrap;">
        <div style="font-family:'Syne',sans-serif;font-size:3rem;font-weight:800;color:{color};line-height:1;">{gap}<span style="font-size:1.4rem;opacity:.6;">/100</span></div>
        <div style="color:rgba(255,255,255,.7);font-size:.88rem;max-width:480px;line-height:1.6;">
          A gap score of <strong style="color:{color};">{gap}</strong> means your website is missing significant AI visibility opportunities.
          The lower your GEO score, the greater the opportunity for improvement.
        </div>
      </div>
    </div>""", unsafe_allow_html=True)
    sorted_opp = sorted(checks, key=lambda c:(0 if c["status"]=="fail" else 1 if c["status"]=="warn" else 2))
    render_check_cards(sorted_opp)

def _render_site_crawl_summary(data):
    """Render site crawl summary if full-site audit was performed."""
    crawl = data.get("site_crawl_result")
    if not crawl:
        return
    pages = crawl.get("pages", [])
    st.markdown('<div class="sec-label">🌐 Site Crawl Summary</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("Pages Crawled", crawl.get("pages_crawled", 0))
    c2.metric("Pages Discovered", crawl.get("pages_discovered", 0))
    c3.metric("Crawl Time", f"{crawl.get('crawl_time_ms', 0)}ms")

    # Page type coverage
    type_icons = {"homepage": "🏠", "about": "ℹ️", "contact": "📞", "services": "⚙️",
                  "blog": "📝", "case_study": "📊", "team": "👥", "reviews": "⭐", "pricing": "💰"}
    expected = ["homepage", "about", "contact", "services", "blog", "case_study", "team", "reviews"]
    found_types = {p["page_type"] for p in pages}
    coverage_html = ""
    for pt in expected:
        icon = type_icons.get(pt, "📄")
        if pt in found_types:
            coverage_html += f'<span style="display:inline-block;background:#e4f5ec;color:#1a7a45;padding:3px 10px;border-radius:4px;margin:2px 4px;font-size:0.82rem;">{icon} {pt.replace("_"," ").title()} ✅</span>'
        else:
            coverage_html += f'<span style="display:inline-block;background:#fde8e5;color:#c84b2f;padding:3px 10px;border-radius:4px;margin:2px 4px;font-size:0.82rem;">{icon} {pt.replace("_"," ").title()} ❌</span>'
    st.markdown(f'<div style="margin:8px 0 16px;">{coverage_html}</div>', unsafe_allow_html=True)
    
    # ── Critical Crawl Warning (SPA / Bot Protection) ──
    print(f"DEBUG: crawl result dict: {crawl}")
    if crawl.get("bot_protection_detected", False):
        st.markdown(f"""
        <div style="background:#fff3e0;border-left:4px solid #c8962f;border-radius:6px;padding:16px 20px;margin-bottom:20px;">
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
                <span style="font-size:1.2rem;">⚠️</span>
                <strong style="font-family:'Syne',sans-serif;font-size:1rem;color:#8a5a00;">Critical AI Crawlability Issue: Bot Protection Detected</strong>
            </div>
            <div style="font-size:0.88rem;color:#5c3c00;line-height:1.6;">
                <strong>Your website blocked the crawler.</strong> This typically happens when a website uses aggressive Web Application Firewalls (WAF) or Bot Protection (like Akamai or Cloudflare).<br><br>
                <strong>GEO & SEO Impact:</strong> While bot protection stops malicious scraping, overly aggressive firewall rules often block legitimate AI bots (like ChatGPT, Claude, and Perplexity). If AI crawlers receive an "Access Denied" page instead of your actual content, your brand and services become invisible to Generative AI engines. You should verify your firewall's whitelist rules to ensure AI User-Agents (like GPTBot) are permitted.
            </div>
        </div>
        """, unsafe_allow_html=True)

    discovered = crawl.get("pages_discovered", 0)
    if discovered <= 1:
        st.markdown(f"""
        <div style="background:#fff3e0;border-left:4px solid #c8962f;border-radius:6px;padding:16px 20px;margin-bottom:20px;">
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
                <span style="font-size:1.2rem;">⚠️</span>
                <strong style="font-family:'Syne',sans-serif;font-size:1rem;color:#8a5a00;">Critical AI Crawlability Issue Detected</strong>
            </div>
            <div style="font-size:0.88rem;color:#5c3c00;line-height:1.6;">
                <strong>Only {discovered} page was discovered.</strong> This typically happens when a website is built as a <em>Single Page Application (SPA)</em> using React, Vue, or Angular without <strong>Server-Side Rendering (SSR)</strong>, and lacks a valid <code>sitemap.xml</code>.<br><br>
                <strong>GEO Impact:</strong> Because your internal links (<code>&lt;a href="..."&gt;</code>) are only rendered via JavaScript after the page loads, simple AI bots (like ChatGPT, Claude, and Perplexity) will see a completely blank page with zero links. They cannot navigate your website to learn about your services. This renders your internal pages effectively invisible to Generative AI engines.
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    with st.expander("View Crawled Pages Details"):
        if pages:
            for p in pages:
                st.markdown(f"- **{p.get('page_type', 'unknown').title()}**: `{p.get('url')}` *(Words: {p.get('word_count', 0)})*")
        else:
            st.markdown("No pages crawled.")


def _render_external_profiles(data):
    """Render external profile validation results."""
    ext = data.get("external_validation")
    if not ext:
        return
    profiles = ext.get("profiles", [])
    found = ext.get("profiles_found", 0)
    total = len(profiles)
    st.markdown(f'<div class="sec-label">🔍 External Profile Validation — {found}/{total} Detected</div>', unsafe_allow_html=True)

    platform_icons = {"Trustpilot": "⭐", "Clutch": "🏆", "G2": "📊", "Crunchbase": "🚀",
                      "LinkedIn": "💼", "YouTube": "📺", "Google Business": "📍",
                      "Wikipedia": "📚", "Wikidata": "🔗"}
    for p in profiles:
        icon = platform_icons.get(p["platform"], "🔹")
        if p.get("exists"):
            rating = f" · {p['rating']}/5" if p.get('rating') else ""
            reviews = f" · {p['review_count']} reviews" if p.get('review_count') else ""
            url_link = f" · <a href='{p['url']}' target='_blank' style='color:#2a8a5e;font-size:0.8rem;'>View →</a>" if p.get('url') else ""
            st.markdown(f'<div style="background:#e4f5ec;border:1px solid #c0e0d0;border-radius:6px;padding:8px 12px;margin-bottom:5px;font-size:0.85rem;">'
                        f'{icon} <strong>{p["platform"]}</strong> ✅ Verified{rating}{reviews}{url_link}</div>', unsafe_allow_html=True)
        elif p.get("verification_status") in ("error", "heuristic"):
            msg = "Requires manual verification"
            if p.get("verification_status") == "error":
                msg = "Blocked by firewall (Check manually)"
            st.markdown(f'<div style="background:#fdf3e0;border:1px solid #e0d0a0;border-radius:6px;padding:8px 12px;margin-bottom:5px;font-size:0.85rem;">'
                        f'{icon} <strong>{p["platform"]}</strong> ⚠️ {msg}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div style="background:#fde8e5;border:1px solid #e0b0a0;border-radius:6px;padding:8px 12px;margin-bottom:5px;font-size:0.85rem;">'
                        f'{icon} <strong>{p["platform"]}</strong> ❌ Not detected</div>', unsafe_allow_html=True)
    cached = ext.get("cached", False)
    vtime = ext.get("validation_time_ms", 0)
    st.markdown(f'<div style="text-align:right;font-size:0.75rem;color:#9a9285;margin-top:4px;">'
                f'Validated in {vtime}ms{" (cached)" if cached else ""}</div>', unsafe_allow_html=True)

def _render_ai_test_results(data):
    """Render live AI (ChatGPT) test results if available."""
    ai_vis = data.get("ai_visibility_report", {})
    if not ai_vis:
        return
    ai_test = ai_vis.get("ai_test_result")
    if not ai_test or not ai_test.get("tested"):
        return

    st.markdown('<div class="sec-label">🤖 Live AI Visibility Test — ChatGPT Results</div>', unsafe_allow_html=True)

    vis_score = ai_test.get("visibility_score", 0)
    model = ai_test.get("model_used", "gpt-4o-mini")
    latency = ai_test.get("total_latency_ms", 0)
    brand_recognized = ai_test.get("brand_recognized", False)
    brand_recommended = ai_test.get("brand_recommended", False)
    sentiment = ai_test.get("overall_sentiment", "unknown")
    total_mentions = ai_test.get("total_mentions", 0)
    competitors = ai_test.get("competitors_found", [])

    # Error check
    if ai_test.get("api_error"):
        st.warning(f"⚠️ AI test error: {ai_test['api_error']}")
        return

    # Visibility score gauge
    score_color = "#2a8a5e" if vis_score > 70 else ("#c8962f" if vis_score > 40 else "#c84b2f")
    st.markdown(f"""<div style="background:linear-gradient(135deg,#1a1a2e,#16213e);border-radius:10px;padding:16px 20px;margin-bottom:12px;color:#fff;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <div>
          <div style="font-size:0.75rem;color:#aaa;text-transform:uppercase;letter-spacing:0.1em;">AI Visibility Score (ChatGPT)</div>
          <div style="font-size:2.5rem;font-weight:800;color:{score_color};">{vis_score}<span style="font-size:1rem;color:#888;">/100</span></div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:0.8rem;">Brand Recognised: <strong>{'✅ Yes' if brand_recognized else '❌ No'}</strong></div>
          <div style="font-size:0.8rem;">Brand Recommended: <strong>{'✅ Yes' if brand_recommended else '❌ No'}</strong></div>
          <div style="font-size:0.8rem;">Sentiment: <strong>{'🟢 ' + sentiment.title() if sentiment == 'positive' else '🟡 ' + sentiment.title() if sentiment == 'neutral' else '🔴 ' + sentiment.title() if sentiment == 'negative' else '⚪ ' + sentiment.title()}</strong></div>
          <div style="font-size:0.8rem;">Mentions: <strong>{total_mentions}</strong></div>
        </div>
      </div>
      <div style="font-size:0.7rem;color:#666;margin-top:8px;">Model: {model} · Tested in {latency}ms</div>
    </div>""", unsafe_allow_html=True)

    # Competitor landscape
    if competitors:
        comp_str = " · ".join(competitors[:8])
        st.markdown(f'<div style="background:#f8f6f2;border:1px solid #e0dcd5;border-radius:6px;padding:8px 12px;margin-bottom:10px;font-size:0.82rem;">'
                    f'<strong>🏆 AI-Identified Competitors:</strong> {comp_str}</div>', unsafe_allow_html=True)

    # Individual query results
    queries = ai_test.get("queries", [])
    query_labels = {
        "brand_knowledge": "🔍 Brand Knowledge Test",
        "keyword_recommendation": "🎯 Keyword Ranking Test",
        "competitor_comparison": "⚔️ Competitor Comparison Test",
    }
    for q in queries:
        qtype = q.get("query_type", "")
        label = query_labels.get(qtype, qtype)
        mentioned = q.get("brand_mentioned", False)
        position = q.get("position", "not_mentioned")
        q_sentiment = q.get("sentiment", "unknown")
        q_error = q.get("error", "")

        if q_error:
            status_badge = '— ERROR'
        elif mentioned:
            status_badge = '— ✅ DETECTED'
        else:
            status_badge = '— ❌ NOT FOUND'

        pos_str = ""
        if position and position != "not_mentioned":
            pos_str = f" · Position: <strong>{position}</strong>"
        sent_str = ""
        if q_sentiment and q_sentiment != "not_mentioned":
            sent_str = f" · Sentiment: <strong>{q_sentiment}</strong>"

        with st.expander(f"{label} {status_badge}", expanded=False):
            if q_error:
                st.error(f"Error: {q_error}")
            else:
                st.markdown(f'<div style="font-size:0.82rem;color:#4a4540;margin-bottom:6px;">'
                            f'Mentioned: <strong>{"Yes" if mentioned else "No"}</strong>'
                            f'{pos_str}{sent_str} · Mentions: <strong>{q.get("mention_count", 0)}</strong>'
                            f'</div>', unsafe_allow_html=True)
                st.markdown(f'<div style="font-size:0.78rem;color:#6b6660;margin-bottom:4px;"><em>Prompt:</em> {q.get("prompt", "")}</div>', unsafe_allow_html=True)
                response = q.get("response", "")
                if response:
                    st.markdown("**ChatGPT Response:**")
                    st.markdown(f'<div style="background:#f8f6f2;border:1px solid #e0dcd5;border-radius:6px;padding:10px 14px;font-size:0.82rem;max-height:300px;overflow-y:auto;">{response}</div>', unsafe_allow_html=True)
                if q.get("competitor_mentions"):
                    st.markdown(f'<div style="font-size:0.78rem;color:#6b6660;margin-top:6px;">Competitors in response: {", ".join(q["competitor_mentions"][:6])}</div>', unsafe_allow_html=True)


def render_full_report(data):
    """Render the complete modern audit report across all dimensions."""
    url = data.get("url", "")
    domain = urlparse(url).netloc.replace("www.", "") or url
    error = data.get("error")
    if error:
        render_audit_error_card(error, data.get("error_details"), url=url, fetch_time_ms=data.get("fetch_time_ms", 0))
        return
    render_full_dashboard_report(data, domain)


def render_contact_page():
    """Render dedicated Contact Us page with direct call/email links, global offices, and interactive inquiry form."""
    st.markdown(render_navbar("contact"), unsafe_allow_html=True)
    
    st.markdown(f'''<div class="lp-cms-wrapper lp-fade">
<div class="lp-cms-breadcrumb">
<a href="{_nav_href("landing")}" target="_self">Home</a> <span>/</span> <span>Contact Us</span>
</div>
<div class="lp-cms-hero" style="padding:36px 32px 28px;margin-bottom:24px;">
<span class="lp-cms-badge">Direct Communication</span>
<h1 class="lp-cms-title">Get in Touch with Our Global Advisors</h1>
<p class="lp-cms-subtitle">Have questions about running AI SEO audits, custom software engineering, or assembling a dedicated remote offshore team? We are here to help 24x7.</p>
</div>
</div>''', unsafe_allow_html=True)

    st.markdown('<div class="lp-cms-wrapper" style="margin-top:0;padding-top:0;">', unsafe_allow_html=True)
    c_left, c_right = st.columns([1, 1.25], gap="large")

    with c_left:
        st.markdown('''<div class="lp-contact-info-card">
<h3 style="font-family:'DM Sans',sans-serif;font-size:1.35rem;font-weight:800;color:#111827;margin:0 0 20px;">Contact Information</h3>

<div class="lp-contact-item">
<div class="lp-contact-icon-badge">📞</div>
<div>
<div class="lp-contact-label">Toll-Free (US &amp; Canada)</div>
<div class="lp-contact-val"><a href="tel:+18776978006">+1 (877) 697-8006</a></div>
</div>
</div>

<div class="lp-contact-item">
<div class="lp-contact-icon-badge">🇬🇧</div>
<div>
<div class="lp-contact-label">UK Direct Line</div>
<div class="lp-contact-val"><a href="tel:+442034785948">+44 20 3478 5948</a></div>
</div>
</div>

<div class="lp-contact-item">
<div class="lp-contact-icon-badge">✉️</div>
<div>
<div class="lp-contact-label">Sales Inquiries</div>
<div class="lp-contact-val"><a href="mailto:sales@virtualemployee.com">sales@virtualemployee.com</a></div>
</div>
</div>

<div class="lp-contact-item">
<div class="lp-contact-icon-badge">🛠️</div>
<div>
<div class="lp-contact-label">Client Support</div>
<div class="lp-contact-val"><a href="mailto:support@virtualemployee.com">support@virtualemployee.com</a></div>
</div>
</div>

<hr style="margin:20px 0;border:none;border-top:1px solid #F1F5F9;">

<h4 style="font-family:'DM Sans',sans-serif;font-size:1.05rem;font-weight:700;color:#111827;margin:0 0 12px;">Global Office Locations</h4>

<div style="font-family:'DM Sans',sans-serif;font-size:13.5px;color:#475569;line-height:1.5;margin-bottom:12px;">
<strong style="color:#111827;">🇺🇸 United States HQ:</strong><br>
1209 Orange Street, Wilmington, DE 19801, USA
</div>
<div style="font-family:'DM Sans',sans-serif;font-size:13.5px;color:#475569;line-height:1.5;margin-bottom:12px;">
<strong style="color:#111827;">🇬🇧 United Kingdom:</strong><br>
27 Old Gloucester Street, London, WC1N 3AX, UK
</div>
<div style="font-family:'DM Sans',sans-serif;font-size:13.5px;color:#475569;line-height:1.5;">
<strong style="color:#111827;">🇮🇳 India SEZ Campus (Operations HQ):</strong><br>
Special Economic Zone, Tower 3, Noida Sector 144, NCR, India
</div>

<div style="margin-top:20px;background:#F0FDF4;border:1px solid #DCFCE7;border-radius:12px;padding:12px 14px;color:#059669;font-family:'DM Sans',sans-serif;font-size:12.5px;font-weight:700;display:flex;align-items:center;gap:8px;">
<span>⚡ Guaranteed 2-Hour Response Time During Business Days</span>
</div>
</div>''', unsafe_allow_html=True)

    with c_right:
        st.markdown('''<div class="lp-contact-form-card">
<h3 style="font-family:'DM Sans',sans-serif;font-size:1.35rem;font-weight:800;color:#111827;margin:0 0 8px;">Send Us a Message</h3>
<p style="font-family:'DM Sans',sans-serif;font-size:13.5px;color:#64748B;margin:0 0 16px;">Fill out the details below and an industry specialist will contact you shortly.</p>''', unsafe_allow_html=True)

        with st.form("ve_contact_form", clear_on_submit=False):
            c_n, c_em = st.columns(2)
            with c_n:
                cnt_name = st.text_input("Full Name", placeholder="Your Full Name", key="cnt_name")
            with c_em:
                cnt_email = st.text_input("Business Email", placeholder="your.name@company.com", key="cnt_email")

            c_ph, c_co = st.columns(2)
            with c_ph:
                cnt_phone = st.text_input("Phone Number", placeholder="+1 (555) 000-0000", key="cnt_phone")
            with c_co:
                cnt_company = st.text_input("Company / Website", placeholder="Your Company or URL", key="cnt_company")

            cnt_service = st.selectbox(
                "Primary Service or Talent Required",
                [
                    "AI SEO & Generative Search Optimization (GEO)",
                    "Dedicated Software / Web Developer (React, Node, Python, etc.)",
                    "Digital Marketing & PPC Campaign Management",
                    "Full Offshore Development Team (5+ Dedicated Staff)",
                    "Mobile App Engineering (iOS / Android / Flutter)",
                    "Custom Cloud & AI Solutions",
                    "Other General Inquiry"
                ],
                key="cnt_service"
            )

            cnt_msg = st.text_area("Project Scope & Requirements", placeholder="Tell us about your project requirements, target timeline, or hiring needs...", height=110, key="cnt_msg")

            cnt_submitted = st.form_submit_button("Send Inquiry  →", use_container_width=True, type="primary")

        if cnt_submitted:
            if not cnt_name or not cnt_email:
                st.error("Please provide both your name and business email address.")
            else:
                st.success(f"🎉 Thank you, {cnt_name}! Your inquiry has been received. Our senior advisor will reach out to **{cnt_email}** within 2 hours.")

        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown(render_footer(), unsafe_allow_html=True)


def render_cms_page(slug):
    """Render structured CMS content page with matching header and footer."""
    data = CMS_PAGES_DATA.get(slug)
    if not data:
        render_landing_page()
        return

    st.markdown(render_navbar(slug), unsafe_allow_html=True)

    stats_html = ""
    if data.get("stats"):
        boxes = "".join([
            f'<div class="lp-cms-stat-box"><div class="lp-cms-stat-val">{val}</div><div class="lp-cms-stat-lbl">{lbl}</div></div>'
            for val, lbl in data["stats"]
        ])
        stats_html = f'<div class="lp-cms-stats-grid">{boxes}</div>'

    sections_html = ""
    for sec in data.get("sections", []):
        sections_html += (
            f'<div class="lp-cms-card">'
            f'<h3>{sec["title"]}</h3>'
            f'<div>{sec["content"]}</div>'
            f'</div>'
        )

    cta_txt = data.get("cta_text", "Ready to scale your business with Virtual Employee?")
    cta_b = data.get("cta_btn", "Get in Touch Today →")

    full_cms_html = (
        f'<div class="lp-cms-wrapper lp-fade">'
        f'<div class="lp-cms-breadcrumb">'
        f'<a href="{_nav_href("landing")}" target="_self">Home</a> <span>/</span> <span>{data["title"]}</span>'
        f'</div>'
        f'<div class="lp-cms-hero">'
        f'<span class="lp-cms-badge">{data["badge"]}</span>'
        f'<h1 class="lp-cms-title">{data["title"]}</h1>'
        f'<p class="lp-cms-subtitle">{data["subtitle"]}</p>'
        f'{stats_html}'
        f'</div>'
        f'<div class="lp-cms-content-grid">'
        f'{sections_html}'
        f'</div>'
        f'<div class="lp-cms-cta-banner">'
        f'<h2>{cta_txt}</h2>'
        f'<p>Connect with our expert team to audit your search presence or hire dedicated offshore talent.</p>'
        f'<a href="{_nav_href("contact")}" target="_self" class="lp-cms-cta-btn">{cta_b}</a>'
        f'</div>'
        f'</div>'
    )
    st.markdown(full_cms_html, unsafe_allow_html=True)
    st.markdown(render_footer(), unsafe_allow_html=True)


# ── Session state & Routing ───────────────────────────────────────────────────
if "page" in st.query_params:
    st.session_state.page = st.query_params["page"]

for k,v in [
    ("report", None),
    ("show_results", False),
    ("view_saved", None),
    ("user", None),
    ("session_token", None),
    ("view_admin", False),
    ("page", "landing"),
    ("public_report", None),
    ("public_email", ""),
    ("public_url", ""),
    ("auth_tab", "Login"),
]:
    if k not in st.session_state: st.session_state[k] = v

# ── Persistent Login Restoration across Page Refreshes ────────────────────────
if not st.session_state.user:
    sess_token = st.query_params.get("session")
    if sess_token:
        sess_data = decode_session_token(sess_token)
        if sess_data and sess_data.get("email"):
            recovered_user = get_user_by_email(sess_data["email"])
            if recovered_user:
                st.session_state.user = recovered_user
                st.session_state.session_token = sess_token
                if "page" not in st.query_params:
                    st.session_state.page = "dashboard"
        else:
            if "session" in st.query_params:
                del st.query_params["session"]
else:
    active_tok = _get_active_session_token()
    if active_tok and st.query_params.get("session") != active_tok:
        st.query_params["session"] = active_tok

# If authenticated user arrives on auth page with session, send to dashboard
if st.session_state.user and st.session_state.page == "auth":
    st.session_state.page = "dashboard"
    st.query_params["page"] = "dashboard"

# 1. If explicit auth page requested or user clicks login/register
if st.session_state.page == "auth" and not st.session_state.user:
    render_auth_page()
    render_ai_support_widget()
    st.stop()

# 2. If contact page requested
if st.session_state.page == "contact":
    render_contact_page()
    render_ai_support_widget()
    st.stop()

# 3. If CMS page requested
if st.session_state.page in CMS_PAGES_DATA:
    render_cms_page(st.session_state.page)
    render_ai_support_widget()
    st.stop()

# 4. If public preview report was generated and user is not logged in
if st.session_state.page == "gated_report" and st.session_state.public_report and not st.session_state.user:
    render_public_preview_report(st.session_state.public_report)
    render_ai_support_widget()
    st.stop()

# 5. If unauthenticated visitor on landing page or explicit home/landing
if not st.session_state.user or st.session_state.page in ("landing", "home"):
    render_landing_page()
    render_ai_support_widget()
    st.stop()

# ── LOGGED-IN FULL-WIDTH HEADER ──────────────────────────────────────────────
st.markdown(render_navbar("dashboard"), unsafe_allow_html=True)

# ── LOGGED-IN 2-COLUMN DASHBOARD (LEFT SECTION + RIGHT AUDIT AREA) ────────────
st.markdown('<div class="lp-dash-wrapper">', unsafe_allow_html=True)
col_left, col_right = st.columns([1, 2.7], gap="large")

with col_left:
    u = st.session_state.user
    initial = u['email'][0].upper() if u.get('email') else "U"
    
    st.markdown(f'''
    <div class="lp-user-box">
      <div class="lp-user-avatar">{initial}</div>
      <div class="lp-user-info-text">
        <div class="lp-user-email-txt">{u['email']}</div>
        <span class="lp-user-role-badge">{u['role']}</span>
      </div>
    </div>
    ''', unsafe_allow_html=True)

    with st.expander("⚙️ Profile / Settings"):
        npwd = st.text_input("New Password", type="password", key="p_new")
        if st.button("Update Password", use_container_width=True):
            if len(npwd) >= 6:
                update_user_password(u['email'], hash_password(npwd))
                st.success("Password updated!")
            else:
                st.error("Password too short.")
        st.markdown("<hr style='margin:10px 0;border:none;border-top:1px solid #E2E8F0;'>", unsafe_allow_html=True)
        if st.button("Logout", use_container_width=True, key="dash_logout_btn"):
            st.session_state.user = None
            st.session_state.session_token = None
            st.session_state.report = None
            st.session_state.show_results = False
            st.session_state.view_saved = None
            st.session_state.view_admin = False
            st.session_state.page = "landing"
            if "session" in st.query_params:
                del st.query_params["session"]
            st.query_params["page"] = "landing"
            st.rerun()

    if u['role'] == 'admin':
        if st.button("👑 Admin Dashboard", use_container_width=True):
            st.session_state.view_admin = True
            st.session_state.show_results = False
            st.session_state.view_saved = None
            st.session_state.report = None
            st.rerun()
        if st.session_state.get('view_admin'):
            if st.button("← Back to Audits", use_container_width=True):
                st.session_state.view_admin = False
                st.rerun()

    filter_email = None if u['role'] == 'admin' else u['email']
    stats = get_stats(email=filter_email)
    
    st.markdown('<div class="lp-side-sec-title">📊 Audit Overview</div>', unsafe_allow_html=True)
    if stats:
        st.markdown(f'''
        <div class="lp-side-stats">
          <div class="lp-side-stat-item">
            <div class="lp-side-stat-val">{stats.get("total_audits",0)}</div>
            <div class="lp-side-stat-lbl">Audits</div>
          </div>
          <div class="lp-side-stat-item">
            <div class="lp-side-stat-val">{stats.get("unique_leads",0)}</div>
            <div class="lp-side-stat-lbl">Leads</div>
          </div>
          <div class="lp-side-stat-item">
            <div class="lp-side-stat-val">{stats.get("unique_domains",0)}</div>
            <div class="lp-side-stat-lbl">Domains</div>
          </div>
          <div class="lp-side-stat-item">
            <div class="lp-side-stat-val">{stats.get("avg_overall","—")}</div>
            <div class="lp-side-stat-lbl">Avg Score</div>
          </div>
        </div>
        ''', unsafe_allow_html=True)

    st.markdown('<div class="lp-side-sec-title">🗄️ Recent Audits</div>', unsafe_allow_html=True)
    rows = get_recent_audits(limit=25, email=filter_email)
    if rows:
        for r in rows:
            s = r.get("overall_score") or 0
            em = "🟢" if s>70 else ("🟡" if s>40 else "🔴")
            clean_r_dom = r['domain'] or (r['url'][:24] + "...")
            label = f"{em} {clean_r_dom}  ·  {s}"
            tip = f"{r['created_at'][:16]}  ·  {r['email']}  ·  kw: {r.get('keyword','—')}"
            if st.button(label, key=f"v_{r['id']}", help=tip, use_container_width=True):
                st.session_state.view_saved = r["id"]
                st.session_state.show_results = False
                st.session_state.report = None
                st.session_state.view_admin = False
                st.rerun()
        
        csv_data = export_csv()
        if csv_data:
            st.download_button("⬇️ Export CSV", data=csv_data,
                file_name="seo_audit_leads.csv", mime="text/csv", use_container_width=True)
    else:
        st.info("No audits yet.")

    if st.session_state.view_saved or st.session_state.show_results or st.session_state.get('view_admin'):
        st.markdown("<div style='margin-top:12px;'></div>", unsafe_allow_html=True)
        if st.button("✨ New Audit", use_container_width=True, type="primary"):
            st.session_state.show_results = False
            st.session_state.report = None
            st.session_state.view_saved = None
            st.session_state.view_admin = False
            st.rerun()

with col_right:
    # ── ADMIN DASHBOARD ───────────────────────────────────────────────────────
    if st.session_state.get('view_admin') and st.session_state.user['role'] == 'admin':
        st.markdown('<div class="hero-badge">Admin Dashboard</div>', unsafe_allow_html=True)
        st.markdown('<h1 class="hero-title">Manage <em>Users</em></h1>', unsafe_allow_html=True)
        
        users = get_all_users()
        if users:
            for user in users:
                c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
                c1.write(f"**{user['email']}**")
                c2.write(f"Joined: {user['created_at'][:10]}")
                new_role = c3.selectbox("Role", ["user", "admin"], index=0 if user['role']=='user' else 1, key=f"role_{user['email']}")
                if new_role != user['role']:
                    update_user_role(user['email'], new_role)
                    st.rerun()
                if user['email'] != st.session_state.user['email']:
                    if c4.button("Delete", key=f"del_{user['email']}"):
                        delete_user(user['email'])
                        st.rerun()
                st.markdown("---")

        st.markdown('<div class="hero-badge" style="margin-top:24px;">Lead Capture</div>', unsafe_allow_html=True)
        st.markdown('<h2 style="font-size:1.6rem;color:#0F172A;margin-bottom:12px;">💬 AI Chat <em>Leads</em></h2>', unsafe_allow_html=True)
        chat_leads = get_chat_leads(limit=100)
        if chat_leads:
            for lead in chat_leads:
                l1, l2, l3, l4 = st.columns([2, 2.5, 2.5, 1.5])
                l1.write(f"👤 **{lead.get('name','—')}**")
                l2.write(f"📧 {lead.get('email','—')}")
                l3.write(f"📍 {lead.get('contact_address') or '—'}")
                l4.write(f"🕒 {lead.get('created_at','')[:10]}")
                st.markdown("<hr style='margin:4px 0;border:none;border-top:1px solid #F1F5F9;'>", unsafe_allow_html=True)
        else:
            st.info("No chat leads captured yet.")

    # ── SAVED AUDIT VIEW ──────────────────────────────────────────────────────
    elif st.session_state.view_saved:
        data = get_audit_by_id(st.session_state.view_saved)
        if data:
            d = urlparse(data.get("url","")).netloc.replace("www.","") or data.get("url","")
            render_full_report(data)
        else:
            st.error("Could not load this audit.")

    # ── LIVE RESULTS ──────────────────────────────────────────────────────────
    elif st.session_state.show_results and st.session_state.report:
        report = st.session_state.report
        domain = urlparse(report.url).netloc.replace("www.","") or report.url
        if report.error:
            render_audit_error_card(
                report.error,
                getattr(report, "error_details", None),
                url=report.url,
                fetch_time_ms=report.fetch_time_ms,
            )
            if st.button("← Try again"):
                st.session_state.show_results = False
                st.session_state.report = None
                st.rerun()
        else:
            render_full_report(_report_to_dict(report))

    # ── MAIN "FREE AI SEO AUDIT" FORM AREA ────────────────────────────────────
    else:
        st.markdown('''
        <div class="lp-hero-card-top lp-fade" style="width:100%;max-width:100%;margin:0;padding:48px 24px 0;border-top-left-radius:24px;border-top-right-radius:24px;">
          <h1 style="font-size:2.4rem;">Free AI SEO Audit</h1>
          <p class="lp-hero-desc" style="max-width:560px;margin-bottom:24px;">
            Analyze how visible your website is across AI search engines and generative
            platforms. Get an instant audit report with actionable recommendations to improve
            discoverability, authority, and AI citation readiness.
          </p>
        </div>
        ''', unsafe_allow_html=True)

        hero_slot = st.empty()

        form_errs = st.session_state.get("dashboard_form_errors", {})
        url_err = form_errs.get("url")
        email_err = form_errs.get("email")

        with hero_slot.container():
            st.markdown('<div class="lp-hero-form" style="width:100%;max-width:100%;margin:0;padding:0 24px;">', unsafe_allow_html=True)
            with st.form("dashboard_user_audit_form", clear_on_submit=False):
                c_u, c_e = st.columns(2)
                with c_u:
                    dash_url = st.text_input("Website URL", placeholder="https://yourwebsite.com", label_visibility="collapsed", key="dash_input_url")
                    if url_err:
                        st.markdown(f'<div class="lp-input-err">{url_err}</div>', unsafe_allow_html=True)
                with c_e:
                    dash_email = st.text_input("Your Email", value=st.session_state.user['email'], placeholder="Your Email (Required)", label_visibility="collapsed", key="dash_input_email")
                    if email_err:
                        st.markdown(f'<div class="lp-input-err">{email_err}</div>', unsafe_allow_html=True)
                
                dash_kw = st.text_input("Target Keyword", placeholder="Target Keyword (optional — e.g. 'best python seo tools')", label_visibility="collapsed", key="dash_input_kw")

                has_api_key = bool(os.environ.get('OPENAI_API_KEY', '').strip())
                st.markdown('<div class="lp-options-box">', unsafe_allow_html=True)
                opt_c1, opt_c2, opt_c3 = st.columns([1.1, 1, 1.2])
                with opt_c1:
                    dash_full_site = st.checkbox("🌐 Full Site Audit", value=True, help="Crawls ~10 key pages and validates external profiles")
                with opt_c2:
                    dash_broken = st.checkbox("🔗 Broken Links", value=False, help="Checks for broken internal and external links")
                with opt_c3:
                    dash_ai_test = st.checkbox("🤖 Live AI Test", value=has_api_key, disabled=not has_api_key, help="Requires OPENAI_API_KEY in .env")
                st.markdown('</div>', unsafe_allow_html=True)

                dash_submit = st.form_submit_button("Run GEO Audit  →", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

            # Hero bottom platforms
            st.markdown('''
            <div class="lp-hero-card-bot lp-fade" style="width:100%;max-width:100%;margin:0;padding:14px 20px 40px;border-bottom-left-radius:24px;border-bottom-right-radius:24px;">
              <div class="lp-platforms">
                <span class="lp-platforms-label">Checks visibility across</span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M22.2819 9.8211a5.9847 5.9847 0 0 0-.5157-4.9108 6.0462 6.0462 0 0 0-6.5098-2.9A6.0651 6.0651 0 0 0 4.9807 4.1818a5.9847 5.9847 0 0 0-3.9977 2.9 6.0462 6.0462 0 0 0 .7427 7.0966 5.98 5.98 0 0 0 .511 4.9107 6.051 6.051 0 0 0 6.5146 2.9001A5.9847 5.9847 0 0 0 13.259 24a6.0557 6.0557 0 0 0 5.7718-4.2058 5.9894 5.9894 0 0 0 3.9977-2.9001 6.0557 6.0557 0 0 0-.7466-7.0729zm-9.022 12.6081a4.4755 4.4755 0 0 1-2.8764-1.0408l.1419-.0804 4.7783-2.7582a.7948.7948 0 0 0 .3927-.6813v-6.7369l2.02 1.1683a.071.071 0 0 1 .038.052v5.5826a4.504 4.504 0 0 1-4.4945 4.4947zm-9.6647-4.1254a4.4708 4.4708 0 0 1-.5346-3.0137l.142.0852 4.783 2.7582a.7712.7712 0 0 0 .7806 0l5.8428-3.3685v2.3324a.0804.0804 0 0 1-.0332.0615L9.74 19.9502a4.4992 4.4992 0 0 1-6.1448-1.6464zM2.3408 7.8956a4.485 4.485 0 0 1 2.3655-1.9728V11.6a.7664.7664 0 0 0 .3879.6765l5.8144 3.3543-2.0201 1.1683a.0757.0757 0 0 1-.071 0l-4.8303-2.7866A4.504 4.504 0 0 1 2.3408 7.872zm16.597 3.8558L13.1038 8.364 15.1192 7.2a.0757.0757 0 0 1 .071 0l4.8303 2.7913a4.4944 4.4944 0 0 1-.6765 8.1042v-5.6772a.79.79 0 0 0-.407-.6666zm2.0107-3.0231l-.142-.0852-4.7735-2.7818a.7759.7759 0 0 0-.7854 0L9.409 9.2297V6.8974a.0662.0662 0 0 1 .0284-.0615l4.8303-2.7866a4.4992 4.4992 0 0 1 6.6802 4.664zM8.3065 12.863l-2.02-1.1636a.0804.0804 0 0 1-.038-.0567V6.0748a4.4992 4.4992 0 0 1 7.3757-3.4537l-.142.0805L8.704 5.4598a.7948.7948 0 0 0-.3927.6813v6.7219h-.0048zm1.093 1.2587l2.6026-1.5002 2.6026 1.5002v2.9957L12 20.1176l-2.6005-1.4955v-3.0004z"/></svg>
                  </span> ChatGPT
                </span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M12 0C12 6.627 6.627 12 0 12c6.627 0 12 5.373 12 12 0-6.627 5.373-12 12-12-6.627 0-12-5.373-12-12z"/></svg>
                  </span> Gemini
                </span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a1 1 0 0 1 1 1v6.586l4.657-4.657a1 1 0 1 1 1.414 1.414L14.414 11H21a1 1 0 1 1 0 2h-6.586l4.657 4.657a1 1 0 0 1-1.414 1.414L13 14.414V21a1 1 0 1 1-2 0v-6.586l-4.657 4.657a1 1 0 0 1-1.414-1.414L9.586 13H3a1 1 0 1 1 0-2h6.586L4.929 6.343a1 1 0 0 1 1.414-1.414L11 9.586V3a1 1 0 0 1 1-1z"/></svg>
                  </span> Claude
                </span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18M3 12h18M6 6l12 12M18 6L6 18"/></svg>
                  </span> Perplexity
                </span>
                <span class="lp-platform">
                  <span class="lp-platform-icon">
                    <svg width="15" height="15" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/></svg>
                  </span> Google AI
                </span>
              </div>
            </div>
            ''', unsafe_allow_html=True)

        if dash_submit:
            errs = validate(dash_url, dash_email)
            if errs:
                st.session_state.dashboard_form_errors = errs
                st.rerun()
            else:
                st.session_state.dashboard_form_errors = {}
                norm_url = dash_url if dash_url.startswith("http") else "https://" + dash_url
                dom = urlparse(norm_url).netloc.replace("www.", "") or norm_url

                _dash_cb = _make_progress_callback(hero_slot, dom)

                _dash_cb(5, "Preparing analysis...")
                api_key = os.environ.get('OPENAI_API_KEY', '').strip() if dash_ai_test else ''
                report = run_audit(
                    norm_url, dash_email, dash_kw.strip(),
                    check_broken_links=dash_broken, full_site=dash_full_site,
                    openai_api_key=api_key,
                    progress_callback=_dash_cb
                )
                _dash_cb(98, "Saving audit report to database...")
                save_audit(report)
                _dash_cb(100, "Audit complete!")
                time.sleep(0.4)

                hero_slot.empty()
                st.session_state.report = report
                st.session_state.show_results = True
                st.rerun()

st.markdown('</div>', unsafe_allow_html=True)

# ── LOGGED-IN AI SUPPORT ASSISTANT ───────────────────────────────────────────
render_ai_support_widget()

# ── LOGGED-IN FULL-WIDTH FOOTER ──────────────────────────────────────────────
st.markdown(render_footer(), unsafe_allow_html=True)