---
title: Job Discovery Tracker for AI/Startup Roles
description: Automated job discovery system that tracks YC, Wellfound, and target company career pages for roles matching specific criteria (AI infra, fintech, quant, small teams)
name: job-discovery-tracker
trigger: job hunt, career tracking, startup discovery
---

# Job Discovery Tracker

Automated system for discovering and tracking job opportunities at target companies.

## Overview

Instead of manually checking job boards daily, this system monitors your target sources and surfaces curated matches that fit your specific criteria (AI infra startups, 10-80 people, remote, YC companies, fintech/quant shops).

## Quick Start

```bash
# 1. Set up your criteria
hermes job-discovery init

# 2. Run first scan
hermes job-discovery scan

# 3. Set up weekly alerts
hermes job-discovery schedule --frequency=weekly
```

## Configuration

Edit `~/.hermes/job_discovery/config.yaml`:

```yaml
# Your target profile (based on your April 2026 job hunt)
target:
  company_size: "10-80"
  stages: ["seed", "series_a", "series_b"]
  remote: true
  location: "any"  # or specific regions
  
roles:
  include:
    - "ai engineer"
    - "ml engineer" 
    - "backend engineer"
    - "infrastructure"
    - "quantitative developer"
    - "founding engineer"
  exclude:
    - "senior staff"
    - "principal"
    - "5\+ years required"

sources:
  y_combinator:
    enabled: true
    batches: ["w24", "s24", "w25", "s25"]  # recent YC batches
    
  wellfound:
    enabled: true
    min_equity: 0.1  # at least 0.1% equity
    
  company_pages:
    enabled: true
    urls:
      # AI infra / tooling
      - "https://jobs.lever.co/anthropic"
      - "https://boards.greenhouse.io/cursor"
      - "https://jobs.ashbyhq.com/modal"
      - "https://jobs.lever.co/daytona"
      # Fintech/quant
      - "https://boards.greenhouse.io/janestreet"
      - "https://jobs.lever.co/retool"
      
  aggregators:
    - "https://news.ycombinator.com/jobs"
    - "https://www.workatastartup.com/jobs"

# Scoring criteria (1-10 scale)
scoring:
  ai_infra: +3
  small_team: +2
  yc_backed: +1
  fintech: +1
  crypto: +0  # neutral
  web3_only: -2  # penalize

notifications:
  platform: telegram
  frequency: weekly
  day: sunday
  time: "18:00"
  min_score: 6  # only notify if score >= 6
  max_per_digest: 10
```

## Commands

### Scan for new opportunities
```
hermes job-discovery scan [--source=yc] [--output=json|markdown]
```
Runs discovery across all enabled sources and returns new matches.

### View tracked opportunities
```
hermes job-discovery list [--status=open|applied|rejected] [--min-score=7]
```

### Add custom company
```
hermes job-discovery add <careers_page_url>
```

### Mark status
```
hermes job-discovery mark <company> <status>
```

### Generate outreach draft
```
hermes job-discovery draft <company>
```
Creates personalized outreach message based on company info + your OpenClaw/Polymarket projects.

### Weekly digest (cron)
```
hermes job-discovery digest [--deliver=telegram]
```

## Output Format

```markdown
## [Company Name] — [Role] (Score: 8/10)
- **Stage**: Series A | **Size**: 25 | **Location**: Remote (US)
- **Stack**: Python, Rust, Kubernetes, LLMs
- **Why It Fits**: AI infra startup, YC S24, building developer tools (aligns with OpenClaw work)
- **Apply**: [Link]
- **Action**: Mention your agentic AI infra experience in cover letter
```

## Data Storage

- `~/.hermes/job_discovery/config.yaml` — Your criteria
- `~/.hermes/job_discovery/opportunities.jsonl` — All tracked roles with metadata
- `~/.hermes/job_discovery/companies/` — Per-company details
- `~/.hermes/job_discovery/history.jsonl` — Applied/rejected tracking

## Integration with Application Workflow

This pairs well with:
1. **Resume customizer** — Tailor resume bullets to job description
2. **Cover letter generator** — Reference specific company tech/projects
3. **Application tracker** — Full pipeline from discovery → applied → interview

## Rate Limiting

- Respects robots.txt on all sources
- Max 1 request/second per domain
- Caches results for 6 hours to avoid re-scraping

## Notes

- Fit scoring prioritizes AI infra/tooling companies
- Automatically extracts tech stack from job descriptions
- Flags "apply through YC" vs direct application
- Tracks which roles you've viewed vs new discoveries