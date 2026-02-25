# Job Finder Bot

AI-powered LinkedIn job search and application assistant. Finds jobs matching your profile, tailors your resume with Claude AI, auto-fills application questions, and lets you review everything before submitting.

## How It Works

1. **Search** — Scrapes LinkedIn for jobs matching your preferences (titles, skills, location, remote)
2. **Rank** — Claude AI scores each job against your profile (0-100) with reasoning
3. **Tailor** — Generates a custom resume and cover letter for each job you want to apply to
4. **Fill** — Auto-answers application questions using your profile + Claude AI
5. **Review** — You review everything in the browser and click submit yourself (semi-automatic)

## Setup

### 1. Clone and install

```bash
git clone https://github.com/IBlameFrancisco/Job-Finder-Bot.git
cd Job-Finder-Bot
python -m venv venv
source venv/bin/activate
pip install -e .
```

### 2. Configure your profile

```bash
cp config/profile.example.yaml config/profile.yaml
```

Edit `config/profile.yaml` with your real info — education, experience, skills, job preferences, and personality notes. The more detail you provide, the better Claude can tailor your applications.

### 3. Set environment variables

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```
ANTHROPIC_API_KEY=sk-ant-...
LINKEDIN_EMAIL=your@email.com
LINKEDIN_PASSWORD=your-password
```

Then load them:

```bash
export $(cat .env | xargs)
```

### 4. Chrome/Chromium

The bot uses Selenium with Chrome. Make sure you have Chrome or Chromium installed. The `webdriver-manager` package handles the driver automatically.

## Usage

### Search for jobs

```bash
jobbot search                    # Search with default settings
jobbot search -n 50              # Fetch up to 50 results
jobbot search --no-score         # Skip AI scoring (faster)
jobbot search --headless         # Run browser in background
```

### Apply to jobs (semi-automatic)

```bash
jobbot apply                     # Walk through saved jobs one by one
```

For each job, you can:
- `apply` — Fill in the application and review before submitting
- `resume` — Generate a tailored resume first
- `cover` — Generate a cover letter first
- `skip` — Skip this job
- `quit` — Stop for now

### Generate a tailored resume

```bash
jobbot resume 1                  # Tailor resume for job #1
```

### Generate a cover letter

```bash
jobbot cover 1                   # Write cover letter for job #1
```

### Check your application status

```bash
jobbot status                    # See all tracked applications
```

### View your profile

```bash
jobbot profile                   # Show loaded profile summary
```

## Project Structure

```
Job-Finder-Bot/
├── config/
│   ├── profile.example.yaml     # Example profile (copy to profile.yaml)
│   └── profile.yaml             # Your profile (git-ignored)
├── src/
│   ├── main.py                  # CLI entry point
│   ├── config.py                # Config loader
│   ├── linkedin/
│   │   ├── auth.py              # LinkedIn login
│   │   ├── scraper.py           # Job search scraper
│   │   └── applicant.py         # Easy Apply automation
│   ├── ai/
│   │   ├── claude_client.py     # Anthropic API client
│   │   ├── resume_tailor.py     # Resume + cover letter generation
│   │   ├── question_answerer.py # Application Q&A
│   │   └── job_matcher.py       # AI job scoring
│   ├── models/
│   │   ├── profile.py           # Profile data model
│   │   ├── job.py               # Job data model
│   │   └── application.py       # Application data model
│   └── storage/
│       └── tracker.py           # Application tracking (JSON)
├── templates/
│   └── resume_base.md           # Base resume template
├── data/
│   └── applications.json        # Tracked applications (git-ignored)
├── requirements.txt
├── setup.py
└── .env.example
```

## Requirements

- Python 3.11+
- Chrome or Chromium browser
- Anthropic API key
- LinkedIn account
