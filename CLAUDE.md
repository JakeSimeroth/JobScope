# JobScope

Automated job search pipeline that scrapes postings from target companies, scores them for fit, generates tailored resumes and cover letters, and notifies via Telegram.

## Tech Stack

- **Language:** Python 3.12+
- **Orchestration:** CrewAI (multi-agent pipeline)
- **LLM:** Anthropic Claude
- **Database:** PostgreSQL 16 (via SQLAlchemy async + asyncpg)
- **Cache:** Redis 7
- **HTTP:** httpx (async scraping)
- **Validation:** Pydantic v2 + pydantic-settings
- **LaTeX:** tectonic (PDF compilation)
- **Logging:** structlog
- **Scheduling:** APScheduler

## Install

```bash
uv sync                              # install all dependencies
uv sync --group dev                  # include dev tools (pytest, ruff, mypy)
docker-compose up -d postgres redis  # start backing services
python scripts/setup_db.py           # create database tables
```

## Run

```bash
python -m src.main        # run the full pipeline once
jobscope                  # same thing, after pip install -e .
```

The pipeline runs on a cron schedule (8 AM and 6 PM Pacific by default). Configure `SCAN_CRON_MORNING` and `SCAN_CRON_EVENING` in `.env` to change.

## Test

```bash
pytest                    # run all tests
pytest --cov=src          # with coverage
ruff check src/           # lint
mypy src/                 # type check
```

## Project Structure

```
src/
  main.py                  # Pipeline entry point and CLI
  config.py                # Pydantic Settings (loads .env)
  scrapers/                # Async scrapers for each ATS platform
    base_scraper.py        #   Base class and JobPosting model
    greenhouse.py          #   Greenhouse ATS
    lever.py               #   Lever ATS
    workday.py             #   Workday ATS
    bamboohr.py            #   BambooHR ATS
    ashby.py               #   Ashby ATS
    linkedin.py            #   LinkedIn fallback
  matching/                # Scoring and filtering
    skill_matcher.py       #   Rule-based keyword matcher
    relevance_scorer.py    #   LLM-based relevance scorer
    company_filter.py      #   Target company filter
  generation/              # Application material generation
    resume_tailor.py       #   Resume tailoring from bullet bank
    cover_letter_writer.py #   LLM cover letter generation
    latex_compiler.py      #   tectonic LaTeX -> PDF
    bullet_bank.py         #   Bullet point selection logic
  agents/                  # CrewAI agent definitions
    job_analyst.py         #   Evaluates posting fit
    resume_agent.py        #   Tailors resumes
    cover_letter_agent.py  #   Writes cover letters
    review_queue_agent.py  #   Prioritizes review queue
  tracking/                # PostgreSQL persistence
    models.py              #   SQLAlchemy models
    tracker.py             #   Application lifecycle tracking
    deduplicator.py        #   Seen-posting deduplication
  notifications/           # Outbound notifications
    telegram_bot.py        #   Telegram match alerts
    daily_dashboard.py     #   Daily summary digest
    email_digest.py        #   Email digest (optional)
data/                      # Static data files
  companies.json           #   Target company list
  skill_profile.json       #   Skills and experience profile
  bullet_bank.json         #   Resume bullet variants
templates/                 # LaTeX templates
  resume_base.tex          #   Base resume template
  cover_letter_base.tex    #   Base cover letter template
output/                    # Generated PDFs and .tex files (gitignored)
scripts/
  setup_db.py              #   Database initialization
tests/                     # Test suite
```

## Code Style

- **Type hints everywhere.** mypy is configured with `strict = true`.
- **Pydantic models** for all data transfer objects and configuration.
- **Async scrapers** -- all scraper classes use httpx.AsyncClient.
- **structlog** for all logging. Use `structlog.get_logger()`, not stdlib logging.
- **Ruff** for linting and formatting. Line length 100.
- **NEVER use em dashes** (--) in any LLM-generated or LaTeX-generated text. Use commas, semicolons, colons, or parentheses instead. This applies to all agent prompts, cover letters, resumes, and any text that ends up in a PDF.

## Environment Variables

Copy `.env.example` to `.env` and fill in the required values. Key variables:

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | Claude API key |
| `DATABASE_URL` | No | PostgreSQL connection string (default: localhost) |
| `REDIS_URL` | No | Redis connection string (default: localhost) |
| `TELEGRAM_BOT_TOKEN` | Yes | Telegram bot token for notifications |
| `TELEGRAM_CHAT_ID` | Yes | Telegram chat ID to send to |
| `OVERLEAF_GIT_URL` | No | Overleaf project git URL for template sync |
| `LINKEDIN_EMAIL` | No | LinkedIn credentials (fallback scraper) |
| `LINKEDIN_PASSWORD` | No | LinkedIn credentials (fallback scraper) |
| `GREENHOUSE_API_KEY` | No | Greenhouse API key (if available) |
| `LATEX_COMPILER` | No | LaTeX compiler binary (default: tectonic) |
| `SCAN_CRON_MORNING` | No | Morning scan schedule (default: 0 8 * * *) |
| `SCAN_CRON_EVENING` | No | Evening scan schedule (default: 0 18 * * *) |
| `TIMEZONE` | No | Timezone for scheduling (default: America/Los_Angeles) |
