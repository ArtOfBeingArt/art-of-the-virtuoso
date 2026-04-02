# art-of-the-virtuoso

Piano practice and coaching app built with Streamlit.

## Navigation

Open the app with:

```bash
streamlit run main.py
```

Use the sidebar pages:

- **Practice Rooms** (hub)
- **Landmark Drills**
- **Pentascales**
- **Random Note Challenge**
- **Pitch Analysis**
- **Learning Tools**
- **Progress**
- **Songs**

## AI Key Setup

Features like AI Mentor, Pitch Analysis, and AI feedback require a Gemini API key.

- **Streamlit Cloud**: App Settings → Secrets, then add `GEMINI_API_KEY = "your_key_here"`
- **Local dev (shell)**: `export GEMINI_API_KEY="your_key_here"`
- **Local dev (secrets file)**: create `.streamlit/secrets.toml` with:

```toml
GEMINI_API_KEY = "your_key_here"
```

If no key is configured, the app shows a non-sensitive diagnostics caption and falls back where possible.

## Daily Progress Email (Optional)

You can enable daily progress emails from the AI Mentor page.

1. Open AI Mentor -> Daily Email Delivery.
2. Enter recipient email and UTC send hour.
3. Save settings, then use Send Test Email Now.

SMTP config must be set via environment variables or Streamlit secrets.

Environment variables (preferred names):

- `PROGRESS_EMAIL_SMTP_HOST`
- `PROGRESS_EMAIL_SMTP_PORT` (default `587`)
- `PROGRESS_EMAIL_SMTP_USERNAME`
- `PROGRESS_EMAIL_SMTP_PASSWORD`
- `PROGRESS_EMAIL_FROM`
- `PROGRESS_EMAIL_SMTP_USE_TLS` (`1` or `0`, default `1`)

Equivalent generic fallbacks are also supported:

- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_TLS`

Streamlit secrets alternative:

```toml
[progress_email]
smtp_host = "smtp.example.com"
smtp_port = 587
smtp_username = "your_username"
smtp_password = "your_password"
from_email = "your_sender@example.com"
smtp_use_tls = true
```

Note: delivery is best-effort and runs when the app is active/open after your configured UTC hour.

## Practice Rooms Structure

The old single **Practice** page is now split into focused rooms:

1. **Landmark Drills**
2. **Pentascales**
3. **Random Note Challenge**
4. **Pitch Analysis**
	- Visual Pitch Analyzer
	- Pitch Check
	- Sing Then Play
	- Touch Lab

This keeps each practice mode simpler while preserving shared session progress and tracking.

## Project History

For dated updates, see [CHANGELOG.md](CHANGELOG.md).

## Contribution Templates

- Pull request template: [.github/pull_request_template.md](.github/pull_request_template.md)
- Commit message template: [.github/commit_template.txt](.github/commit_template.txt)

Date convention: use ISO format `YYYY-MM-DD`.
