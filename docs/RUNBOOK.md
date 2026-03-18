# JobScope Runbook

## First-Time Setup

### 1. Clone and install

```bash
git clone <repo-url> && cd JobScope
uv sync --group dev
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in at minimum:

- `ANTHROPIC_API_KEY` -- your Claude API key
- `TELEGRAM_BOT_TOKEN` -- create a bot via BotFather
- `TELEGRAM_CHAT_ID` -- your Telegram user/group chat ID

### 3. Start backing services

```bash
docker-compose up -d postgres redis
```

Verify they are healthy:

```bash
docker-compose ps
```

Both `postgres` and `redis` should show status `healthy`.

### 4. Initialize the database

```bash
python scripts/setup_db.py
```

This creates all tables (`companies`, `job_postings`, `applications`, `daily_digests`). Safe to run multiple times.

### 5. Seed target companies

Review and edit `data/companies.json` to list the companies you want to track. Each entry needs:

```json
{
  "slug": "company-name",
  "name": "Company Name",
  "sector": "fusion",
  "ats_type": "greenhouse",
  "careers_url": "https://boards.greenhouse.io/companyname",
  "priority_tier": 1
}
```

### 6. Review your skill profile

Edit `data/skill_profile.json` to reflect your skills, experience, and preferences. This drives the rule-based matching.

### 7. Review the bullet bank

Edit `data/bullet_bank.json` to populate your resume bullet point variants. Each bullet should have skill tags so the tailor can select the right ones per posting.

## Connecting Overleaf Templates

If you manage your LaTeX templates through Overleaf:

1. Get the Overleaf project's git URL from the Overleaf project menu (Menu > Git).
2. Set `OVERLEAF_GIT_URL` in `.env` to this URL.
3. Place your base templates in the `templates/` directory:
   - `templates/resume_base.tex` -- base resume template with Jinja2 placeholders
   - `templates/cover_letter_base.tex` -- base cover letter template with Jinja2 placeholders

The templates use Jinja2 syntax for variable substitution. The ResumeTailor and CoverLetterWriter fill in the placeholders before passing to the LaTeX compiler.

## Running a Manual Scan

Run the full pipeline once:

```bash
python -m src.main
```

Or if installed in editable mode:

```bash
jobscope
```

The pipeline will:
1. Scrape all configured ATS platforms
2. Filter to target companies
3. Deduplicate against the database
4. Score new postings
5. Generate resumes and cover letters for strong matches
6. Send a Telegram notification with results

Watch the structlog output for progress. Key log events:
- `pipeline.start` -- pipeline begins
- `pipeline.scraping.done count=N` -- N postings scraped
- `pipeline.filtered count=N` -- N postings after company filter
- `pipeline.deduplicated count=N` -- N new postings after dedup
- `pipeline.generating company=X title=Y score=Z` -- generating materials
- `pipeline.complete total_matches=N` -- pipeline finished

## Checking the Output

Generated materials are saved to `output/<company-slug>/<job-title>/`:

```
output/
  helion-energy/
    senior-mechanical-engineer/
      resume_tailored.tex
      resume_tailored.pdf
      cover_letter.tex
      cover_letter.pdf
```

Review the PDFs before submitting. Check that:
- The professional summary mirrors the job description language
- Bullet points are relevant to the specific role
- The cover letter references the company's actual technology
- No em dashes appear anywhere in the text
- LaTeX compiled without errors (check logs for tectonic output)

## Troubleshooting

### Docker services not starting

```bash
docker-compose down -v
docker-compose up -d postgres redis
```

Check logs:

```bash
docker-compose logs postgres
docker-compose logs redis
```

### Database connection errors

Verify PostgreSQL is running and the connection string in `.env` matches:

```
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/jobscope
```

If using a custom password, update both `docker-compose.yml` and `.env`.

### Scraper returning zero results

- Check that `data/companies.json` has entries with correct `ats_type` and `careers_url` values.
- Some ATS platforms change their API endpoints. Check the scraper log output for HTTP status codes.
- LinkedIn scraping requires `LINKEDIN_EMAIL` and `LINKEDIN_PASSWORD` in `.env` and may hit rate limits.

### LaTeX compilation fails

- Ensure tectonic is installed: `cargo install tectonic` or install via your package manager.
- Check that template files exist in `templates/`.
- Look for LaTeX errors in the structlog output. Common issues: unescaped special characters (`&`, `%`, `$`, `#`) in generated text.

### Telegram notifications not arriving

- Verify `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`.
- Test the bot manually: send it a message first (bots cannot initiate conversations).
- Check that the bot has permission to send messages to the configured chat ID.

### Match scores seem off

- Review `data/skill_profile.json` to ensure skills are comprehensive and correctly weighted.
- The LLM scorer averages with the rule-based score. If the rule-based score is too low, the posting will not reach the LLM scorer (threshold: 45).
- Check `data/companies.json` sector values -- these influence how the Review Queue Agent prioritizes results.

## Adding a New Target Company

1. Add an entry to `data/companies.json`:

```json
{
  "slug": "new-company",
  "name": "New Company Inc.",
  "sector": "battery",
  "ats_type": "lever",
  "careers_url": "https://jobs.lever.co/new-company",
  "priority_tier": 2
}
```

2. The `ats_type` field must match one of the supported scrapers: `greenhouse`, `lever`, `workday`, `bamboohr`, `ashby`, `linkedin`.

3. Find the company's careers page and determine which ATS they use. Common indicators:
   - URL contains `boards.greenhouse.io` -- Greenhouse
   - URL contains `jobs.lever.co` -- Lever
   - URL contains `myworkdayjobs.com` -- Workday
   - URL contains `app.bamboohr.com` -- BambooHR
   - URL contains `jobs.ashbyhq.com` -- Ashby

4. Set `priority_tier` to control review ordering (1 = highest priority, 3 = lowest).

5. Run a manual scan to verify the new company is scraped correctly.

## Modifying the Bullet Bank

The bullet bank lives in `data/bullet_bank.json`. Each bullet is a JSON object with:

```json
{
  "id": "pressure-vessel-design",
  "text": "Designed and validated titanium pressure vessels rated to 600 bar for deep-sea ROV systems, achieving 15% weight reduction through topology-optimized ribbing",
  "skills": ["pressure-vessels", "fea", "titanium", "topology-optimization"],
  "domain": ["subsea", "extreme-environment"],
  "impact": "quantified"
}
```

To add or modify bullets:

1. Edit `data/bullet_bank.json` directly.
2. Use descriptive `skills` tags that match terms in `data/skill_profile.json` and common job description keywords.
3. Tag with `domain` to help the tailor select contextually relevant bullets (e.g., "fusion", "battery", "semiconductor", "subsea").
4. Mark `impact` as `"quantified"` if the bullet includes numbers/metrics (preferred by ATS systems).
5. Aim for 3-5 variants per key experience area so the tailor has options to choose from for different roles.

The ResumeTailor selects 6-8 bullets per tailored resume based on skill overlap with the target posting.
