# Replaying Saved Actions with Playwright

This guide explains how to save browser-use actions and replay them with Playwright.

## How It Works

1. **Recording Actions**: When you run `apply_to_job.py`, it automatically saves all executed actions to `saved_actions.json`
2. **Replaying Actions**: Use `playwright_replay.py` to replay the saved actions with Playwright

## Usage

### Step 1: Run the Original Script

Run your job application script as usual:

```bash
python apply_to_job.py --test-data test_job.json --resume resume.txt
```

This will:
- Execute the browser automation
- Save all actions to `saved_actions.json` automatically

### Step 2: Replay Actions with Playwright

To replay the saved actions:

```bash
python playwright_replay.py --actions-file saved_actions.json --resume resume.txt
```

**Options:**
- `--actions-file`: Path to the saved actions JSON file (default: `saved_actions.json`)
- `--resume`: Path to resume file (needed for upload actions)
- `--headless`: Run browser in headless mode (no GUI)

**Example:**
```bash
# Replay with visible browser
python playwright_replay.py --actions-file saved_actions.json --resume resume.txt

# Replay in headless mode
python playwright_replay.py --actions-file saved_actions.json --resume resume.txt --headless
```

## Supported Actions

The replay script supports the following browser-use actions:

- ✅ `navigate` - Navigate to URLs
- ✅ `click` - Click elements
- ✅ `input` / `input_text` - Fill text inputs
- ✅ `upload_file` / `upload_file_to_element` - Upload files
- ✅ `scroll` - Scroll the page
- ✅ `wait` - Wait for specified time
- ✅ `select_dropdown` - Select dropdown options

## Sharing with Other Users

To share the automation script with other users:

1. **Share the saved actions file**: Send them `saved_actions.json`
2. **Share the replay script**: Send them `playwright_replay.py`
3. **They need to install Playwright**:
   ```bash
   pip install playwright
   playwright install chromium
   ```
4. **They can then replay**:
   ```bash
   python playwright_replay.py --actions-file saved_actions.json --resume resume.txt
   ```

## Notes

- The saved actions file contains the exact sequence of actions executed
- Element selectors and indices are preserved when available
- File uploads require the same file path or a compatible file
- Some actions may need adjustment if the target website structure changes
- The replay script includes error handling and will continue even if some actions fail

## Troubleshooting

**Issue**: Actions don't work on a different website
- **Solution**: The saved actions are specific to the website structure. If the website changes, you may need to re-record the actions.

**Issue**: Element not found errors
- **Solution**: The website structure may have changed. Check if selectors are still valid or re-record the actions.

**Issue**: File upload fails
- **Solution**: Make sure the resume file path is correct and the file exists.

