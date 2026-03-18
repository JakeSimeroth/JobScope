# JobScope Architecture

## Pipeline Overview

JobScope runs a six-stage pipeline, either on a cron schedule (twice daily) or triggered manually:

```
Scrape --> Filter --> Dedupe --> Score --> Generate --> Notify
```

1. **Scrape** -- Pull open job postings from all configured ATS platforms.
2. **Filter** -- Keep only postings from target companies (defined in `data/companies.json`).
3. **Dedupe** -- Drop postings already tracked in PostgreSQL.
4. **Score** -- Run rule-based skill matching, then LLM relevance scoring for candidates above the review threshold.
5. **Generate** -- For strong matches (score >= 60), tailor a resume and write a cover letter, then compile to PDF.
6. **Notify** -- Send a Telegram summary of new matches with scores and links.

Thresholds are configured in `src/config.py`:

| Threshold | Default | Meaning |
|---|---|---|
| `threshold_apply_now` | 75 | Auto-generate materials, high priority |
| `threshold_strong_match` | 60 | Generate materials |
| `threshold_worth_reviewing` | 45 | Score with LLM but do not generate |

## Scraper Layer

All scrapers inherit from `BaseScraper` in `src/scrapers/base_scraper.py` and implement an async `scrape()` method that returns a list of `JobPosting` Pydantic models.

Each scraper uses `httpx.AsyncClient` with retry logic (via `tenacity`) and rate limiting.

| Scraper | ATS Platform | Approach |
|---|---|---|
| `greenhouse.py` | Greenhouse | JSON API at `boards-api.greenhouse.io` |
| `lever.py` | Lever | JSON API at `api.lever.co` |
| `workday.py` | Workday | Structured HTML scraping |
| `bamboohr.py` | BambooHR | JSON API |
| `ashby.py` | Ashby | GraphQL API |
| `linkedin.py` | LinkedIn | HTML scraping (fallback, requires credentials) |

The `run_all_scrapers()` function in `src/scrapers/__init__.py` executes all scrapers concurrently with `asyncio.gather`.

## Matching Engine

Scoring is a two-phase process:

### Phase 1: SkillMatcher (rule-based)

`src/matching/skill_matcher.py` compares posting keywords against the skill profile in `data/skill_profile.json`. It produces a `MatchScore` containing:

- `matched_skills` -- skills found in both the posting and the profile
- `missing_skills` -- skills the posting requires that are not in the profile
- `total` -- weighted numeric score (0-100)

### Phase 2: RelevanceScorer (LLM-based)

`src/matching/relevance_scorer.py` sends the posting and the rule-based score to Claude for a second opinion. The LLM evaluates transferable skills, experience level fit, and domain relevance. The final score is the average of the rule-based and LLM scores.

### Company Filter

`src/matching/company_filter.py` restricts results to companies listed in `data/companies.json`. Each company entry specifies the ATS type, careers URL, sector, and priority tier.

## Generation Pipeline

For postings that score above `threshold_strong_match`, four components produce application materials:

### ResumeTailor (`src/generation/resume_tailor.py`)

Selects the optimal set of bullet points from `data/bullet_bank.json` based on matched skills. Rewrites the professional summary to mirror the job description's language. Outputs a Jinja2-rendered LaTeX file from `templates/resume_base.tex`.

### CoverLetterWriter (`src/generation/cover_letter_writer.py`)

Uses Claude to generate a four-paragraph cover letter:
1. Reference the specific role and company mission
2. Map strongest experience to their requirements
3. Highlight hands-on domain skills
4. Brief closing with enthusiasm for their mission

### LatexCompiler (`src/generation/latex_compiler.py`)

Compiles `.tex` files to PDF using tectonic. Output goes to `output/<company>/<title>/`.

### BulletBank (`src/generation/bullet_bank.py`)

Manages the pool of resume bullet point variants stored in `data/bullet_bank.json`. Each bullet has tags for skills, domains, and impact metrics. The bank supports selecting the best subset for a given posting's requirements.

## CrewAI Agents

JobScope defines four CrewAI agents that can be used for more nuanced evaluation:

| Agent | Role | File |
|---|---|---|
| **Job Analyst** | Senior Technical Recruiter | `src/agents/job_analyst.py` |
| **Resume Agent** | Professional Resume Writer | `src/agents/resume_agent.py` |
| **Cover Letter Agent** | Technical Writing Specialist | `src/agents/cover_letter_agent.py` |
| **Review Queue Agent** | Career Strategy Advisor | `src/agents/review_queue_agent.py` |

The **Job Analyst** evaluates postings for fit, identifying skill gaps and transferable skills. The **Resume Agent** selects and arranges bullet points for maximum ATS keyword density. The **Cover Letter Agent** writes cover letters that reference specific company technology. The **Review Queue Agent** prioritizes the final batch of matches based on sector preference (fusion > battery > semiconductor), location (Seattle/WA preferred), and company stage.

All agents are configured with `allow_delegation=False` so each handles its own task independently.

## Tracking Layer

PostgreSQL stores the full lifecycle of every posting. The schema (defined in `src/tracking/models.py`) has four tables:

### Companies

Target companies with slug, name, sector, ATS type, careers URL, and priority tier.

### JobPostingRecord

Every scraped posting: external ID, company FK, title, description, URL, location, posting date, discovery date, match score, and status. The status field tracks the lifecycle: `new -> reviewing -> applied -> interviewing -> offer` (or `rejected` / `skipped`).

### Application

Generated materials linked to a posting: file paths for the resume and cover letter PDFs, generation date, application date, and notes.

### DailyDigest

Summary records for each pipeline run: date, markdown summary, counts of new postings and matches.

The `Deduplicator` in `src/tracking/deduplicator.py` checks `external_id` uniqueness to avoid reprocessing postings.

## Notifications

### Telegram (`src/notifications/telegram_bot.py`)

Sends a message for each batch of matches with company, title, score, and a link to the posting. Configured via `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.

### Daily Dashboard (`src/notifications/daily_dashboard.py`)

Generates a daily summary of pipeline activity.

### Email Digest (`src/notifications/email_digest.py`)

Optional email-based digest as an alternative to Telegram.

## Data Flow

```
  +------------------+
  | Target Companies |  (data/companies.json)
  | Skill Profile    |  (data/skill_profile.json)
  | Bullet Bank      |  (data/bullet_bank.json)
  +--------+---------+
           |
           v
  +------------------+     +------------------+
  | Scrapers         |---->| Raw Postings     |
  | (Greenhouse,     |     | (JobPosting list)|
  |  Lever, Workday, |     +--------+---------+
  |  BambooHR, Ashby,|              |
  |  LinkedIn)       |              v
  +------------------+     +------------------+
                           | CompanyFilter    |
                           | Deduplicator     |
                           +--------+---------+
                                    |
                                    v
                           +------------------+
                           | SkillMatcher     |---> score < 45: skip
                           | RelevanceScorer  |---> 45-59: log only
                           +--------+---------+---> 60+: generate
                                    |
                                    v
                           +------------------+
                           | ResumeTailor     |
                           | CoverLetterWriter|
                           | LatexCompiler    |
                           +--------+---------+
                                    |
                                    v
                           +------------------+     +------------------+
                           | PostgreSQL       |     | output/          |
                           | (tracking)       |     | (PDFs + .tex)    |
                           +--------+---------+     +------------------+
                                    |
                                    v
                           +------------------+
                           | Telegram / Email |
                           | Notifications    |
                           +------------------+
```
