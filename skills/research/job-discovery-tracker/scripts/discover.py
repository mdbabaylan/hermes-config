#!/usr/bin/env python3
"""
Job Discovery Tracker - Automated job discovery for AI/startup roles
Monitors YC, Wellfound, and company career pages for matching opportunities
"""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import yaml

HERMES_HOME = Path(os.getenv("HERMES_HOME", Path.home() / ".hermes"))
DISCOVERY_DIR = HERMES_HOME / "job_discovery"
CONFIG_PATH = DISCOVERY_DIR / "config.yaml"
OPPORTUNITIES_PATH = DISCOVERY_DIR / "opportunities.jsonl"
HISTORY_PATH = DISCOVERY_DIR / "history.jsonl"


def load_config():
    """Load discovery configuration"""
    if not CONFIG_PATH.exists():
        print(f"Config not found. Run: hermes job-discovery init")
        sys.exit(1)
    
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)


def ensure_dirs():
    """Create necessary directories"""
    DISCOVERY_DIR.mkdir(parents=True, exist_ok=True)


def load_existing():
    """Load existing opportunities"""
    opportunities = []
    if OPPORTUNITIES_PATH.exists():
        with open(OPPORTUNITIES_PATH) as f:
            for line in f:
                if line.strip():
                    opportunities.append(json.loads(line))
    return opportunities


def save_opportunity(opp):
    """Save opportunity to JSONL"""
    with open(OPPORTUNITIES_PATH, "a") as f:
        f.write(json.dumps(opp) + "\n")


def calculate_fit_score(job, config):
    """Calculate fit score 1-10 based on criteria"""
    score = 5  # base score
    
    # Role match
    role_keywords = [r.lower() for r in config.get("roles", {}).get("include", [])]
    job_title = job.get("title", "").lower()
    if any(kw in job_title for kw in role_keywords):
        score += 2
    
    # AI/ML keywords
    ai_keywords = ["ai", "ml", "machine learning", "llm", "infrastructure", "platform"]
    desc = job.get("description", "").lower()
    if any(kw in desc for kw in ai_keywords):
        score += 2
    
    # Company stage bonus
    if job.get("yc_batch"):
        score += 1
    if job.get("stage") in ["seed", "series_a"]:
        score += 1
    
    # Size fit
    size = job.get("company_size", 0)
    if 10 <= size <= 80:
        score += 1
    
    # Remote bonus
    if job.get("remote", False):
        score += 1
    
    return min(10, max(1, score))


def scrape_yc_jobs(config):
    """Scrape Y Combinator job board"""
    from hermes_tools import web_extract, web_search
    
    jobs = []
    print("🔍 Scanning YC Work at a Startup...")
    
    try:
        # Search for recent YC AI/infra jobs
        results = web_search("site:workatastartup.com AI engineer infrastructure remote")
        
        for result in results.get("data", {}).get("web", [])[:15]:
            url = result.get("url", "")
            if "workatastartup.com" not in url:
                continue
                
            # Extract job details
            try:
                page = web_extract([url])
                content = page.get("results", [{}])[0].get("content", "")
                
                # Parse job details
                job = {
                    "source": "yc",
                    "url": url,
                    "title": extract_title(content) or result.get("title", ""),
                    "company": extract_company(content) or "",
                    "description": content[:2000],
                    "scraped_at": datetime.now().isoformat(),
                    "remote": "remote" in content.lower(),
                    "yc_batch": extract_yc_batch(content),
                }
                
                job["fit_score"] = calculate_fit_score(job, config)
                jobs.append(job)
                
            except Exception as e:
                print(f"  ⚠️ Error extracting {url}: {e}")
                continue
                
    except Exception as e:
        print(f"  ⚠️ YC search failed: {e}")
    
    print(f"  Found {len(jobs)} YC opportunities")
    return jobs


def scrape_wellfound(config):
    """Scrape Wellfound (AngelList) jobs"""
    from hermes_tools import web_search
    
    jobs = []
    print("🔍 Scanning Wellfound...")
    
    try:
        results = web_search("site:wellfound.com AI engineer startup remote")
        
        for result in results.get("data", {}).get("web", [])[:10]:
            url = result.get("url", "")
            if "wellfound.com" not in url:
                continue
            
            job = {
                "source": "wellfound",
                "url": url,
                "title": result.get("title", "").split(" at ")[0] if " at " in result.get("title", "") else result.get("title", ""),
                "company": result.get("title", "").split(" at ")[-1] if " at " in result.get("title", "") else "",
                "description": result.get("description", ""),
                "scraped_at": datetime.now().isoformat(),
                "remote": "remote" in result.get("description", "").lower(),
            }
            
            job["fit_score"] = calculate_fit_score(job, config)
            jobs.append(job)
            
    except Exception as e:
        print(f"  ⚠️ Wellfound search failed: {e}")
    
    print(f"  Found {len(jobs)} Wellfound opportunities")
    return jobs


def scrape_company_pages(config):
    """Scrape specific company career pages"""
    from hermes_tools import web_extract
    
    jobs = []
    urls = config.get("sources", {}).get("company_pages", {}).get("urls", [])
    
    print(f"🔍 Scanning {len(urls)} company career pages...")
    
    for url in urls:
        try:
            page = web_extract([url])
            content = page.get("results", [{}])[0].get("content", "")
            
            # Look for job listings in content
            # Simple heuristic: look for links with job titles
            job_links = extract_job_links(content, url)
            
            for link in job_links[:5]:  # Limit per company
                job = {
                    "source": "company_page",
                    "url": link.get("url"),
                    "title": link.get("title", ""),
                    "company": extract_domain_company(url),
                    "description": link.get("snippet", ""),
                    "scraped_at": datetime.now().isoformat(),
                    "remote": "remote" in link.get("snippet", "").lower(),
                }
                
                job["fit_score"] = calculate_fit_score(job, config)
                jobs.append(job)
                
        except Exception as e:
            print(f"  ⚠️ Error with {url}: {e}")
            continue
    
    print(f"  Found {len(jobs)} opportunities from company pages")
    return jobs


def extract_title(content):
    """Extract job title from page content"""
    # Look for common patterns
    patterns = [
        r'"jobTitle"\s*:\s*"([^"]+)"',
        r'<h1[^>]*>([^<]+)</h1>',
        r'title["\']?\s*[:=]\s*["\']([^"\']+)["\']',
    ]
    for pattern in patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def extract_company(content):
    """Extract company name from page content"""
    patterns = [
        r'"hiringOrganization"[^}]+"name"\s*:\s*"([^"]+)"',
        r'"company"["\']?\s*[:=]\s*["\']([^"\']+)["\']',
    ]
    for pattern in patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def extract_yc_batch(content):
    """Extract YC batch info"""
    match = re.search(r'YC\s+(W|S)(\d{2})', content, re.IGNORECASE)
    if match:
        return f"{match.group(1).lower()}{match.group(2)}"
    return None


def extract_job_links(content, base_url):
    """Extract job links from career page"""
    links = []
    
    # Simple regex to find job links
    # Look for common job board patterns
    patterns = [
        r'href="(/jobs?/[^"]+)"[^>]*>([^<]+)</a>',
        r'href="(/careers?/[^"]+)"[^>]*>([^<]+)</a>',
        r'href="(https?://[^"]*(?:lever|greenhouse|ashbyhq)[^"]+)"[^>]*>([^<]+)</a>',
    ]
    
    for pattern in patterns:
        for match in re.finditer(pattern, content, re.IGNORECASE):
            href = match.group(1)
            text = match.group(2).strip()
            
            # Skip non-job links
            skip_keywords = ["privacy", "terms", "about", "login", "signup"]
            if any(kw in href.lower() or kw in text.lower() for kw in skip_keywords):
                continue
            
            # Make absolute URL
            if href.startswith("/"):
                href = urljoin(base_url, href)
            
            links.append({
                "url": href,
                "title": text,
                "snippet": text,
            })
    
    return links


def extract_domain_company(url):
    """Extract company name from domain"""
    domain = urlparse(url).netloc
    return domain.replace("jobs.", "").replace("careers.", "").split(".")[0].title()


def filter_new_opportunities(jobs, existing):
    """Filter out already seen opportunities"""
    existing_urls = {j.get("url") for j in existing}
    return [j for j in jobs if j.get("url") not in existing_urls]


def format_output(jobs, format_type="markdown"):
    """Format jobs for output"""
    if format_type == "json":
        return json.dumps(jobs, indent=2)
    
    # Markdown format
    lines = [f"# Job Discovery Results ({datetime.now().strftime('%Y-%m-%d')})", ""]
    lines.append(f"Found {len(jobs)} new opportunities\n")
    
    for job in sorted(jobs, key=lambda x: x.get("fit_score", 0), reverse=True):
        score = job.get("fit_score", 5)
        score_emoji = "🔥" if score >= 8 else "✅" if score >= 6 else "📋"
        
        lines.append(f"## {job.get('company', 'Unknown')} — {job.get('title', 'Unknown')} {score_emoji} (Score: {score}/10)")
        lines.append(f"- **Source**: {job.get('source', 'unknown')}")
        lines.append(f"- **Remote**: {'Yes' if job.get('remote') else 'Unknown'}")
        if job.get('yc_batch'):
            lines.append(f"- **YC Batch**: {job.get('yc_batch').upper()}")
        lines.append(f"- **Apply**: {job.get('url')}")
        
        # Add fit explanation
        reasons = []
        if score >= 8:
            reasons.append("Strong AI/infra focus")
        if job.get('yc_batch'):
            reasons.append("YC-backed")
        if job.get('remote'):
            reasons.append("Remote-friendly")
        if reasons:
            lines.append(f"- **Why It Fits**: {', '.join(reasons)}")
        
        lines.append("")
    
    return "\n".join(lines)


def main():
    """Main discovery routine"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Job Discovery Tracker")
    parser.add_argument("command", choices=["scan", "list", "init", "digest"])
    parser.add_argument("--output", choices=["json", "markdown"], default="markdown")
    parser.add_argument("--min-score", type=int, default=1)
    
    args = parser.parse_args()
    
    if args.command == "init":
        ensure_dirs()
        # Create default config
        default_config = {
            "target": {
                "company_size": "10-80",
                "stages": ["seed", "series_a", "series_b"],
                "remote": True,
            },
            "roles": {
                "include": ["ai engineer", "ml engineer", "backend", "infrastructure", "quant"],
            },
            "sources": {
                "y_combinator": {"enabled": True},
                "wellfound": {"enabled": True},
                "company_pages": {
                    "enabled": True,
                    "urls": [
                        "https://jobs.lever.co/anthropic",
                        "https://jobs.ashbyhq.com/modal",
                    ]
                }
            },
            "notifications": {
                "frequency": "weekly",
                "min_score": 6,
            }
        }
        with open(CONFIG_PATH, "w") as f:
            yaml.dump(default_config, f)
        print(f"✅ Created config at {CONFIG_PATH}")
        return
    
    if args.command == "list":
        existing = load_existing()
        recent = [j for j in existing if j.get("fit_score", 0) >= args.min_score]
        print(format_output(recent[-20:], args.output))  # Last 20
        return
    
    if args.command in ["scan", "digest"]:
        config = load_config()
        existing = load_existing()
        
        all_jobs = []
        
        # Scan enabled sources
        sources = config.get("sources", {})
        if sources.get("y_combinator", {}).get("enabled", True):
            all_jobs.extend(scrape_yc_jobs(config))
        
        if sources.get("wellfound", {}).get("enabled", True):
            all_jobs.extend(scrape_wellfound(config))
        
        if sources.get("company_pages", {}).get("enabled", True):
            all_jobs.extend(scrape_company_pages(config))
        
        # Filter new opportunities
        new_jobs = filter_new_opportunities(all_jobs, existing)
        
        # Filter by minimum score
        min_score = config.get("notifications", {}).get("min_score", 6)
        new_jobs = [j for j in new_jobs if j.get("fit_score", 0) >= min_score]
        
        # Save new opportunities
        for job in new_jobs:
            save_opportunity(job)
        
        # Output
        output = format_output(new_jobs, args.output)
        print(output)
        
        if args.command == "digest":
            # Return summary for cron
            summary = {
                "new_opportunities": len(new_jobs),
                "high_priority": len([j for j in new_jobs if j.get("fit_score", 0) >= 8]),
                "sources_scanned": len([s for s in sources.values() if s.get("enabled")]),
            }
            print(f"\n📊 Summary: {json.dumps(summary)}")
        
        return


if __name__ == "__main__":
    main()
