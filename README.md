# ApplyBee Agent - Job Application Automation

Automated job application system using browser-use with CAG (Cache Augmented Generation) integration for personal details management.

## Features

- 🤖 **Automated Form Filling**: Uses browser-use AI agent to intelligently fill job application forms
- 🔄 **CAG Integration**: Fetches personal details from CAG microservice (or local cache)
- 💾 **Script Saving**: Automatically saves automation scripts as reusable Playwright scripts
- 📋 **Batch Processing**: Apply to multiple jobs from a single JSON file
- 🎯 **Smart Field Mapping**: Automatically maps personal details to form fields

## Architecture

```
┌─────────────────┐
│  CAG Microservice│  (External - provides personal details)
└────────┬─────────┘
         │
         ▼
┌─────────────────┐
│ Personal Details │  (Fetches from CAG or uses local cache)
│     Service      │
└────────┬─────────┘
         │
         ▼
┌─────────────────┐
│  apply_to_job.py │  (Main automation script)
└────────┬─────────┘
         │
         ├──► Browser-Use Agent (fills forms)
         │
         └──► Playwright Script Exporter (saves reusable scripts)
```

## Setup

1. **Install Dependencies**:
   ```bash
   pip install browser-use python-dotenv aiohttp
   ```

2. **Environment Variables** (`.env` file):
   ```bash
   GEMINI_API_KEY=your_gemini_api_key
   CAG_SERVICE_URL=http://your-cag-service-url  # Optional
   USER_ID=your_user_id  # Optional, if using CAG service
   ```

3. **Personal Details**:
   - If using CAG service: Set `CAG_SERVICE_URL` and `USER_ID`
   - Otherwise: Personal details will be loaded from `personal_details_cache.json` (created automatically on first run)

## Usage

### Basic Usage

```bash
python apply_to_job.py --jobs jobs.json --resume resume.txt
```

### Jobs JSON Format

The `--jobs` argument expects a JSON file with job listings (e.g., from AshbyHQ scraper):

```json
[
  {
    "company_name": "Avid4 Adventure",
    "job_title": "Off-Season Interest Form",
    "job_url": "https://jobs.ashbyhq.com/avid4/852cf33c-2bac-49a0-9d6e-4db827acc60c"
  },
  {
    "company_name": "Another Company",
    "job_title": "Software Engineer",
    "job_url": "https://example.com/apply"
  }
]
```

### Personal Details Format

Personal details are fetched from the CAG service or loaded from `personal_details_cache.json`:

```json
{
  "first_name": "John",
  "last_name": "Doe",
  "email": "john.doe@example.com",
  "phone": "555-555-5555",
  "postal_code": "12345",
  "country": "USA",
  "state": "NY",
  "city": "Rochester",
  "address": "123 Main St",
  "age": "21",
  "US_citizen": true,
  "sponsorship_needed": false,
  "gender": "Male",
  "race": "Asian",
  "veteran_status": "Not a veteran",
  "disability_status": "No disability",
  "resume_path": "resume.txt"
}
```

## Output Files

After running the automation, the following files are created:

1. **History File**: `job_applications/{company}_{job_title}_history.json`
   - Complete browser-use agent history
   - Can be replayed with `playwright_replay.py`

2. **Playwright Script**: `job_applications/{company}_{job_title}_playwright.py`
   - Reusable Playwright script
   - Can be run independently to apply to the same job again
   - Includes personal details as variables

## CAG Microservice Integration

The system is designed to work with a CAG microservice that provides personal details:

### API Endpoint Expected

```
GET {CAG_SERVICE_URL}/api/v1/users/{USER_ID}/details
```

### Response Format

The service should return a JSON object matching the personal details format shown above.

### Fallback

If the CAG service is not configured or unavailable, the system:
1. Falls back to `personal_details_cache.json` (local file)
2. Creates a default template on first run
3. Saves fetched data to cache for offline use

## Reusing Saved Scripts

Saved Playwright scripts can be run directly:

```bash
python job_applications/Avid4_Adventure_Off-Season_Interest_Form_playwright.py
```

The script includes:
- Personal details as variables
- All automation steps
- Error handling
- Browser management

## Project Structure

```
applybee-agent/
├── apply_to_job.py              # Main automation script
├── src/
│   ├── llm_gemini.py            # Gemini LLM adapter
│   ├── personal_details_service.py  # CAG service client
│   └── playwright_script_exporter.py  # Script exporter
├── job_applications/             # Saved scripts (created automatically)
│   ├── {company}_{job}_history.json
│   └── {company}_{job}_playwright.py
├── personal_details_cache.json   # Local cache (created automatically)
└── README.md
```

## Example Workflow

1. **Scrape jobs** from AshbyHQ (or other sources) → `jobs.json`
2. **Run automation**:
   ```bash
   python apply_to_job.py --jobs jobs.json
   ```
3. **System automatically**:
   - Fetches personal details from CAG service
   - Applies to each job
   - Saves reusable Playwright scripts
4. **Reuse scripts** later for the same job openings

## Notes

- The CAG microservice integration is ready but can work without it (uses local cache)
- Scripts are saved per job (company + job title) for easy reuse
- Personal details are embedded in Playwright scripts for portability
- All automation history is preserved for debugging and replay

