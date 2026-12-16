"""audit_engine.py — Orchestrates fetch + all scoring modules. Returns AuditReport.
Supports both single-page and full-site audit modes."""
import requests
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from .fetcher import fetch
from .seo_scorer import score as seo_score, ModuleResult
from .ai_scorer import score as ai_score
from .geo_scorer import score as geo_score, GeoReport
from .crawlability_scorer import score as crawlability_score, CrawlabilityReport
from .entity_scorer import score as entity_score, EntityReport
from .content_quality_scorer import score as content_quality_score, ContentQualityReport
from .external_authority_scorer import score as external_authority_score, ExternalAuthorityReport
from .ai_visibility_scorer import score as ai_visibility_score, AIVisibilityReport
from .site_crawler import crawl_site, SiteCrawlResult, get_page_type_coverage
from .signal_aggregator import aggregate_signals, create_synthetic_page, AggregatedSignals
from .external_validator import validate_external_profiles, ExternalValidationResult
from .ai_tester import run_ai_visibility_test, AITestResult

HEADERS = {"User-Agent": "Mozilla/5.0"}

def _grade(s):
    if s <= 40: return "Poor", "red"
    if s <= 70: return "Average", "amber"
    return "Strong", "green"


@dataclass
class AuditReport:
    url: str; email: str; keyword: str
    fetch_time_ms: int; error: Optional[str]
    overall_score: int; seo_score: int; ai_score: int
    overall_grade: str; overall_color: str
    seo_module: Optional[ModuleResult] = None
    ai_module: Optional[ModuleResult] = None
    geo_report: Optional[GeoReport] = None
    crawlability_report: Optional[CrawlabilityReport] = None
    entity_report: Optional[EntityReport] = None
    content_quality_report: Optional[ContentQualityReport] = None
    # ── NEW: Full-site + External + AI Visibility ──────────────────────────
    external_authority_report: Optional[ExternalAuthorityReport] = None
    ai_visibility_report: Optional[AIVisibilityReport] = None
    site_crawl_result: Optional[SiteCrawlResult] = None
    external_validation: Optional[ExternalValidationResult] = None
    aggregated_signals: Optional[AggregatedSignals] = None
    audit_mode: str = "single"  # "single" | "full_site"
    # ──────────────────────────────────────────────────────────────────────
    insights: List[Dict[str, Any]] = field(default_factory=list)
    error_details: Dict[str, Any] = field(default_factory=dict)
    page: Optional[Any] = None


def run_audit(url: str, email: str, keyword: str = "",
              check_broken_links: bool = False,
              full_site: bool = False,
              openai_api_key: str = "",
              progress_callback=None) -> AuditReport:
    """
    Run the GEO audit.

    Args:
        url: Website URL to audit
        email: User's email
        keyword: Target keyword
        check_broken_links: Whether to check for broken links
        full_site: If True, crawl multiple pages and validate external profiles
        openai_api_key: If provided, run live AI visibility tests via OpenAI
        progress_callback: Function to call with (percentage, message)
    """
    def _prog(pct, msg):
        if progress_callback:
            progress_callback(pct, msg)

    site_crawl = None
    agg_signals = None
    ext_validation = None
    ai_test_result = None

    if full_site:
        # ── FULL SITE MODE ────────────────────────────────────────────────
        _prog(5, "Initializing multi-page crawler...")

        def _crawl_progress(msg: str):
            # Map crawler progress cleanly across Step 1 (5-19%) and Step 2 (20-40%)
            if "Fetching homepage" in msg:
                _prog(8, msg)
            elif "Homepage fetched" in msg:
                _prog(12, msg)
            elif "Chromium" in msg or "SPA" in msg:
                _prog(15, msg)
            elif "Parsing sitemap" in msg or "Discovered" in msg:
                _prog(18, msg)
            elif "Crawling" in msg:
                _prog(20, msg)
            elif "Rendering [" in msg or "Crawled " in msg:
                # E.g., "Crawled 3/10 internal pages (about: /about [ok])"
                try:
                    import re as _re
                    m = _re.search(r'(\d+)\s*/\s*(\d+)', msg)
                    if m:
                        c, t = int(m.group(1)), int(m.group(2))
                        pct = 21 + int(19 * (c / max(1, t)))
                        _prog(min(40, pct), msg)
                    else:
                        _prog(25, msg)
                except Exception:
                    _prog(25, msg)
            else:
                _prog(22, msg)

        site_crawl = crawl_site(url, progress_callback=_crawl_progress)
        if not site_crawl.pages:
            err_detail = site_crawl.errors[0] if site_crawl.errors else "Could not crawl any pages on this site."
            return AuditReport(url=url, email=email, keyword=keyword,
                fetch_time_ms=0, error=err_detail,
                overall_score=0, seo_score=0, ai_score=0,
                overall_grade="Error", overall_color="red", audit_mode="full_site",
                error_details=site_crawl.error_details or {})

        # Get homepage
        homepage = site_crawl.pages[0].page
        if homepage.error:
            return AuditReport(url=url, email=email, keyword=keyword,
                fetch_time_ms=homepage.fetch_time_ms, error=homepage.error,
                overall_score=0, seo_score=0, ai_score=0,
                overall_grade="Error", overall_color="red", audit_mode="full_site",
                error_details=homepage.error_details or {})

        _prog(42, f"Aggregating site signals across {len(site_crawl.pages)} crawled page(s)...")
        # Aggregate signals across all pages
        agg_signals = aggregate_signals(site_crawl)

        # Create synthetic page with merged signals for scoring modules
        page = create_synthetic_page(agg_signals, homepage)

        clean_domain = page.domain[4:] if page.domain.startswith("www.") else page.domain
        brand_name = clean_domain.split(".")[0].capitalize()

        def _ext_progress(done_cnt: int, total_cnt: int, platform: str, msg: str):
            pct = 45 + int(17 * (done_cnt / max(1, total_cnt)))
            _prog(min(62, pct), msg)

        _prog(45, "Validating external profiles (Trustpilot, G2, Clutch, LinkedIn...)")
        # Run external profile validation
        ext_validation = validate_external_profiles(
            domain=page.domain,
            brand_name=brand_name,
            social_links=agg_signals.all_social_links,
            review_platform_links=agg_signals.all_review_platform_links,
            external_entity_links=agg_signals.all_external_entity_links,
            same_as_links=agg_signals.same_as_links,
            progress_callback=_ext_progress,
        )
        fetch_time = site_crawl.crawl_time_ms
    else:
        # ── SINGLE PAGE MODE (original) ───────────────────────────────────
        _prog(12, f"Fetching single page: {url}")
        page = fetch(url)
        if page.error:
            return AuditReport(url=url, email=email, keyword=keyword,
                fetch_time_ms=page.fetch_time_ms, error=page.error,
                overall_score=0, seo_score=0, ai_score=0,
                overall_grade="Error", overall_color="red",
                error_details=page.error_details or {})

        _prog(30, f"Parsed {page.word_count} words, {len(page.schema_types)} schema type(s), {len(page.internal_links)} internal links.")

        # Even in single-page mode, validate external profiles
        clean_domain_single = page.domain[4:] if page.domain.startswith("www.") else page.domain
        brand_name_single = clean_domain_single.split(".")[0].capitalize()

        def _ext_progress_single(done_cnt: int, total_cnt: int, platform: str, msg: str):
            pct = 45 + int(17 * (done_cnt / max(1, total_cnt)))
            _prog(min(62, pct), msg)

        _prog(45, "Validating external profiles (Trustpilot, G2, Clutch, LinkedIn...)")
        ext_validation = validate_external_profiles(
            domain=page.domain,
            brand_name=brand_name_single,
            social_links=page.social_links,
            review_platform_links=page.review_platform_links,
            external_entity_links=page.external_entity_links,
            same_as_links=page.same_as_links,
            progress_callback=_ext_progress_single,
        )
        fetch_time = page.fetch_time_ms

    # ── Run all scoring modules ───────────────────────────────────────────
    _prog(64, "Running SEO Foundation & Technical checks...")
    seo  = seo_score(page, keyword)
    ai   = ai_score(page, keyword)

    _prog(66, "Evaluating AI Crawlability & Schema Markup Depth...")
    crawl = crawlability_score(page)

    _prog(68, "Evaluating Entity, Knowledge Graph & Content Quality...")
    entity = entity_score(page)
    cq   = content_quality_score(page, keyword)

    _prog(72, "Evaluating AI Citation Readiness (7 GEO modules)...")
    geo  = geo_score(page, legacy_ai_score=ai.score)

    _prog(76, "Scoring External Authority & Brand Signals...")
    # NEW: External authority + AI visibility
    ext_auth = external_authority_score(ext_validation)

    # Run live AI visibility test if API key provided
    clean_dom_ai = page.domain[4:] if page.domain.startswith("www.") else page.domain
    brand_name = clean_dom_ai.split(".")[0].capitalize()
    if openai_api_key:
        def _ai_progress(idx: int, total: int, msg: str):
            pct = 78 + int(8 * (idx / max(1, total)))
            _prog(min(86, pct), msg)

        _prog(78, "Running live AI visibility tests with ChatGPT...")
        ai_test_result = run_ai_visibility_test(
            brand_name=brand_name,
            domain=clean_dom_ai,
            keyword=keyword,
            api_key=openai_api_key,
            progress_callback=_ai_progress,
        )

    _prog(87, "Calculating AI Visibility score...")
    ai_vis = ai_visibility_score(page, ext_validation, ai_test_result)

    # Optional: broken links check
    if check_broken_links:
        _prog(88, "Checking sample of internal links for broken URLs...")
        _check_broken_links(page, progress_callback=lambda msg: _prog(89, msg))

    _prog(92, "Computing weighted overall score & grade...")

    # ── Weighted overall score ────────────────────────────────────────────
    if full_site:
        # Full site: includes external authority and AI visibility
        # Crawlability 15% | Schema 15% | Entity 15% | Extractability 10%
        # Trust 10% | Content Quality 10% | External Authority 15% | AI Visibility 10%
        overall = round(
            crawl.crawlability_score       * 0.15 +
            crawl.schema_score             * 0.15 +
            entity.entity_score            * 0.15 +
            geo.extractability.score       * 0.10 +
            geo.trust_signals.score        * 0.10 +
            cq.content_quality_score       * 0.10 +
            ext_auth.external_authority_score * 0.15 +
            ai_vis.ai_visibility_score     * 0.10
        )
    else:
        # Single page: original weights + reduced external authority
        # Crawlability 18% | Schema 18% | Entity 14% | Extractability 13%
        # Trust 13% | Content Quality 9% | Off-Page 5% | External Authority 5% | AI Visibility 5%
        overall = round(
            crawl.crawlability_score       * 0.18 +
            crawl.schema_score             * 0.18 +
            entity.entity_score            * 0.14 +
            geo.extractability.score       * 0.13 +
            geo.trust_signals.score        * 0.13 +
            cq.content_quality_score       * 0.09 +
            cq.off_page_score              * 0.05 +
            ext_auth.external_authority_score * 0.05 +
            ai_vis.ai_visibility_score     * 0.05
        )

    grade, color = _grade(overall)
    _prog(96, "Generating prioritized GEO & SEO insights...")
    insights = _insights(geo, crawl, entity, cq, seo, ext_auth, ai_vis)

    return AuditReport(
        url=url, email=email, keyword=keyword,
        fetch_time_ms=fetch_time, error=None,
        overall_score=overall,
        seo_score=seo.score,
        ai_score=geo.overall_ai_score,
        overall_grade=grade, overall_color=color,
        seo_module=seo, ai_module=ai,
        geo_report=geo,
        crawlability_report=crawl,
        entity_report=entity,
        content_quality_report=cq,
        external_authority_report=ext_auth,
        ai_visibility_report=ai_vis,
        site_crawl_result=site_crawl,
        external_validation=ext_validation,
        aggregated_signals=agg_signals,
        audit_mode="full_site" if full_site else "single",
        insights=insights, page=page,
    )


def _insights(geo, crawl, entity, cq, seo, ext_auth=None, ai_vis=None):
    """Pull top 5 insights from all modules, GEO/Crawlability priority."""
    all_checks = []
    # Priority order: external authority > crawlability > entity > GEO modules > AI vis > content quality > SEO
    if ext_auth:
        all_checks.extend([(c, 0) for c in ext_auth.external_authority.checks])
    for mod in [crawl.crawlability, crawl.schema_depth]:
        all_checks.extend([(c, 1) for c in mod.checks])
    all_checks.extend([(c, 2) for c in entity.entity_kg.checks])
    for mod in [geo.citation_readiness, geo.entity_clarity, geo.extractability,
                geo.trust_signals, geo.overview_readiness, geo.information_gain]:
        all_checks.extend([(c, 3) for c in mod.checks])
    if ai_vis:
        all_checks.extend([(c, 4) for c in ai_vis.ai_visibility.checks])
    for mod in [cq.content_quality, cq.off_page]:
        all_checks.extend([(c, 5) for c in mod.checks])
    all_checks.extend([(c, 6) for c in seo.checks])

    bad = sorted(
        [(c, p) for c, p in all_checks if c.status in ("fail", "warn")],
        key=lambda x: (x[1], 0 if x[0].status == "fail" else 1, -(x[0].max_score - x[0].score))
    )
    out = []
    for c, _ in bad[:5]:
        out.append({
            "icon": "🔴" if c.status == "fail" else "🟡",
            "title": c.name,
            "found": c.found,
            "impact": c.impact,
            "status": c.status,
            "effort": getattr(c, "effort", "medium"),
        })
    return out


def _check_broken_links(page, sample=15, progress_callback=None):
    """Optional: HEAD-check a sample of internal links for broken ones."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    checked = 0
    broken = []
    links = list(set(page.internal_links))[:sample]
    total = len(links)

    def _head_one(link):
        try:
            r = requests.head(link, headers=HEADERS, timeout=5, allow_redirects=True)
            if r.status_code >= 400:
                return (link, r.status_code)
            return None
        except Exception:
            return (link, "timeout")

    if links:
        with ThreadPoolExecutor(max_workers=5) as ex:
            futures = {ex.submit(_head_one, lk): lk for lk in links}
            for f in as_completed(futures):
                res = f.result()
                if res:
                    broken.append(res)
                checked += 1
                if progress_callback:
                    progress_callback(f"Checked links ({checked}/{total})...")
    # Store results on page for use in a check card
    page._broken_links = broken
    page._links_checked = checked