# Architecture Overview

## System Components

### 1. Personal Details Service (`src/personal_details_service.py`)

**Purpose**: Fetches personal details from CAG microservice or local cache.

**Features**:
- Fetches from CAG microservice API when `CAG_SERVICE_URL` is set
- Falls back to local cache file (`personal_details_cache.json`)
- Formats details for job application forms
- Handles field name variations

**API Integration**:
```python
# When CAG_SERVICE_URL is set:
GET {CAG_SERVICE_URL}/api/v1/users/{USER_ID}/details

# Response format matches personal details structure
```

**Usage**:
```python
service = PersonalDetailsService()
details = await service.get_personal_details()
formatted = service.format_for_job_application(details)
```

### 2. Playwright Script Exporter (`src/playwright_script_exporter.py`)

**Purpose**: Converts browser-use agent history to reusable Playwright scripts.

**Features**:
- Extracts actions from agent history
- Converts to Playwright code
- Embeds personal details as variables
- Generates standalone, runnable scripts

**Output Format**:
- Python script with Playwright code
- Includes personal details as `PERSONAL_DETAILS` dict
- Includes job URL and metadata
- Can be run independently

**Usage**:
```python
from src.playwright_script_exporter import export_agent_history_to_playwright

export_agent_history_to_playwright(
    history_file="saved_actions.json",
    output_path="job_application_script.py",
    job_info={"company_name": "...", "job_title": "...", "job_url": "..."},
    personal_details={...}
)
```

### 3. Main Application (`apply_to_job.py`)

**Purpose**: Orchestrates the job application process.

**Flow**:
1. Loads jobs from JSON file (AshbyHQ format)
2. Fetches personal details from CAG service
3. For each job:
   - Creates browser-use agent
   - Fills out application form
   - Saves history and Playwright script
4. Returns summary of results

**File Structure Created**:
```
job_applications/
├── {company_name}_{job_title}_history.json
└── {company_name}_{job_title}_playwright.py
```

## Data Flow

```
Jobs JSON (AshbyHQ)
    │
    ▼
apply_to_job.py
    │
    ├──► PersonalDetailsService ──► CAG Microservice (or cache)
    │         │
    │         └──► Personal Details
    │
    ├──► Browser-Use Agent ──► Fills Form
    │         │
    │         └──► Agent History
    │
    └──► PlaywrightScriptExporter ──► Reusable Script
```

## Integration Points

### CAG Microservice

**Expected Endpoint**:
```
GET {CAG_SERVICE_URL}/api/v1/users/{USER_ID}/details
```

**Response**:
```json
{
  "first_name": "...",
  "last_name": "...",
  "email": "...",
  "phone": "...",
  "postal_code": "...",
  "country": "...",
  "state": "...",
  "city": "...",
  "address": "...",
  "age": "...",
  "US_citizen": true,
  "sponsorship_needed": false,
  "gender": "...",
  "race": "...",
  "veteran_status": "...",
  "disability_status": "...",
  "resume_path": "..."
}
```

**Environment Variables**:
- `CAG_SERVICE_URL`: URL of the CAG microservice
- `USER_ID`: User ID to fetch details for

### Jobs JSON Format

**Input Format** (from AshbyHQ scraper):
```json
[
  {
    "company_name": "Company Name",
    "job_title": "Job Title",
    "job_url": "https://..."
  }
]
```

## Saved Scripts

### History JSON
- Complete agent execution history
- Can be replayed with existing `playwright_replay.py`
- Contains all actions, states, and results

### Playwright Script
- Standalone Python script
- Includes personal details
- Can be run independently
- Reusable for same job opening

## Usage Example

```bash
# Apply to jobs from AshbyHQ JSON
python apply_to_job.py --jobs jobs.json

# With explicit resume path
python apply_to_job.py --jobs jobs.json --resume resume.pdf

# Reuse saved script
python job_applications/Company_Job_Title_playwright.py
```

## Next Steps

1. **CAG Microservice**: Implement the microservice that provides personal details
2. **Testing**: Test with real AshbyHQ job listings
3. **Error Handling**: Add retry logic and better error messages
4. **Monitoring**: Add logging and metrics for successful applications

