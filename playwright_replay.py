"""
Playwright script to replay actions saved from browser-use execution.
This script reads the saved actions JSON and replays them using Playwright.
"""
import json
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright, Page


async def replay_actions(page: Page, actions_file: str, resume_path: str | None = None):
    """
    Replay actions from a saved browser-use history file.
    
    Args:
        page: Playwright page object
        actions_file: Path to the saved actions JSON file
        resume_path: Optional path to resume file for upload actions
    """
    with open(actions_file, 'r') as f:
        history_data = json.load(f)
    
    # Extract action history from the saved file
    # browser-use saves history in a specific format
    actions = []
    
    # Handle different possible structures
    history_items = []
    if 'history' in history_data:
        history_items = history_data['history']
    elif isinstance(history_data, list):
        history_items = history_data
    elif 'items' in history_data:
        history_items = history_data['items']
    
    # Extract all actions from history items
    for item in history_items:
        if isinstance(item, dict):
            # Check for model_output.action structure
            if 'model_output' in item:
                model_output = item['model_output']
                if model_output and 'action' in model_output:
                    for action in model_output['action']:
                        if action:  # Skip None actions
                            actions.append({
                                'action': action,
                                'interacted_element': item.get('state', {}).get('interacted_element', [None] * len(model_output.get('action', []))),
                                'result': item.get('result', [])
                            })
    
    print(f"📋 Found {len(actions)} actions to replay")
    
    # Replay each action
    for i, action_data in enumerate(actions, 1):
        action = action_data.get('action', {}) if isinstance(action_data, dict) else action_data
        interacted_element = action_data.get('interacted_element') if isinstance(action_data, dict) else None
        
        # Determine action type - browser-use uses specific action model names
        action_type = None
        action_payload = None
        
        # Check for different action types
        if 'navigate' in action:
            action_type = 'navigate'
            action_payload = action['navigate']
        elif 'click' in action:
            action_type = 'click'
            action_payload = action['click']
        elif 'input' in action:
            action_type = 'input'
            action_payload = action['input']
        elif 'input_text' in action:
            action_type = 'input_text'
            action_payload = action['input_text']
        elif 'upload_file' in action:
            action_type = 'upload_file'
            action_payload = action['upload_file']
        elif 'upload_file_to_element' in action:
            action_type = 'upload_file_to_element'
            action_payload = action['upload_file_to_element']
        elif 'scroll' in action:
            action_type = 'scroll'
            action_payload = action['scroll']
        elif 'wait' in action:
            action_type = 'wait'
            action_payload = action['wait']
        elif 'select_dropdown' in action:
            action_type = 'select_dropdown'
            action_payload = action['select_dropdown']
        else:
            # Try to find any key that might be an action
            keys = list(action.keys()) if isinstance(action, dict) else []
            if keys:
                action_type = keys[0]
                action_payload = action[action_type] if isinstance(action, dict) else None
        
        if not action_type or not action_payload:
            print(f"⚠️  Skipping action {i}: Could not determine action type")
            continue
        
        print(f"▶️  Action {i}/{len(actions)}: {action_type}")
        
        try:
            if action_type == 'navigate':
                url = action_payload.get('url') if isinstance(action_payload, dict) else str(action_payload)
                if url:
                    print(f"   Navigating to: {url}")
                    await page.goto(url)
                    await page.wait_for_load_state('networkidle')
            
            elif action_type == 'click':
                if isinstance(action_payload, dict):
                    element_id = action_payload.get('element_id') or action_payload.get('index')
                    selector = action_payload.get('selector')
                else:
                    element_id = action_payload
                    selector = None
                
                # Use interacted_element if available
                if interacted_element and isinstance(interacted_element, dict):
                    selector = interacted_element.get('selector') or selector
                    element_id = interacted_element.get('index') or element_id
                
                if selector:
                    print(f"   Clicking selector: {selector}")
                    await page.click(selector)
                elif element_id is not None:
                    print(f"   Clicking element index: {element_id}")
                    # Get all interactive elements
                    elements = await page.query_selector_all('input, button, select, textarea, a, [role="button"], [onclick]')
                    if isinstance(element_id, int) and element_id < len(elements):
                        await elements[element_id].click()
                    else:
                        print(f"   ⚠️  Element index {element_id} out of range")
                await asyncio.sleep(0.5)
            
            elif action_type == 'input' or action_type == 'input_text':
                if isinstance(action_payload, dict):
                    element_id = action_payload.get('element_id') or action_payload.get('index')
                    text = action_payload.get('text') or action_payload.get('input')
                    selector = action_payload.get('selector')
                else:
                    element_id = None
                    text = str(action_payload)
                    selector = None
                
                # Use interacted_element if available
                if interacted_element and isinstance(interacted_element, dict):
                    selector = interacted_element.get('selector') or selector
                    element_id = interacted_element.get('index') or element_id
                
                if not text:
                    print(f"   ⚠️  No text provided for input action")
                    continue
                
                if selector:
                    print(f"   Inputting '{text}' into selector: {selector}")
                    await page.fill(selector, str(text))
                elif element_id is not None:
                    print(f"   Inputting '{text}' into element index: {element_id}")
                    elements = await page.query_selector_all('input, textarea')
                    if isinstance(element_id, int) and element_id < len(elements):
                        await elements[element_id].fill(str(text))
                    else:
                        print(f"   ⚠️  Element index {element_id} out of range")
                await asyncio.sleep(0.3)
            
            elif action_type == 'upload_file' or action_type == 'upload_file_to_element':
                if isinstance(action_payload, dict):
                    element_id = action_payload.get('element_id') or action_payload.get('index')
                    file_path = action_payload.get('file_path') or resume_path
                    selector = action_payload.get('selector')
                else:
                    element_id = None
                    file_path = resume_path
                    selector = None
                
                if not file_path:
                    print(f"   ⚠️  Skipping upload: No file path provided")
                    continue
                
                # Use interacted_element if available
                if interacted_element and isinstance(interacted_element, dict):
                    selector = interacted_element.get('selector') or selector
                    element_id = interacted_element.get('index') or element_id
                
                if selector:
                    print(f"   Uploading '{file_path}' to selector: {selector}")
                    await page.set_input_files(selector, file_path)
                elif element_id is not None:
                    print(f"   Uploading '{file_path}' to element index: {element_id}")
                    elements = await page.query_selector_all('input[type="file"]')
                    if isinstance(element_id, int) and element_id < len(elements):
                        await elements[element_id].set_input_files(file_path)
                    else:
                        print(f"   ⚠️  Element index {element_id} out of range")
                await asyncio.sleep(0.5)
            
            elif action_type == 'scroll':
                if isinstance(action_payload, dict):
                    direction = action_payload.get('direction', 'down')
                    pages = action_payload.get('pages', 0.5)
                else:
                    direction = 'down'
                    pages = 0.5
                
                viewport_height = page.viewport_size['height'] if page.viewport_size else 800
                scroll_amount = int(viewport_height * pages)
                
                print(f"   Scrolling {direction} by {pages} pages")
                if direction == 'down':
                    await page.evaluate(f'window.scrollBy(0, {scroll_amount})')
                else:
                    await page.evaluate(f'window.scrollBy(0, -{scroll_amount})')
                await asyncio.sleep(0.3)
            
            elif action_type == 'wait':
                if isinstance(action_payload, dict):
                    seconds = action_payload.get('seconds', 1)
                else:
                    seconds = float(action_payload) if action_payload else 1
                
                print(f"   Waiting {seconds} seconds")
                await asyncio.sleep(seconds)
            
            elif action_type == 'select_dropdown':
                if isinstance(action_payload, dict):
                    element_id = action_payload.get('element_id') or action_payload.get('index')
                    value = action_payload.get('value') or action_payload.get('option')
                    selector = action_payload.get('selector')
                else:
                    element_id = None
                    value = str(action_payload)
                    selector = None
                
                if selector:
                    print(f"   Selecting '{value}' in selector: {selector}")
                    await page.select_option(selector, value)
                elif element_id is not None:
                    print(f"   Selecting '{value}' in element index: {element_id}")
                    elements = await page.query_selector_all('select')
                    if isinstance(element_id, int) and element_id < len(elements):
                        await elements[element_id].select_option(value)
                    else:
                        print(f"   ⚠️  Element index {element_id} out of range")
                await asyncio.sleep(0.3)
            
            else:
                print(f"   ⚠️  Unsupported action type: {action_type}")
        
        except Exception as e:
            print(f"   ❌ Error executing action {i} ({action_type}): {e}")
            import traceback
            traceback.print_exc()
            # Continue with next action
            continue
        
        # Small delay between actions
        await asyncio.sleep(0.2)
    
    print("✅ All actions replayed!")


async def main(actions_file: str, resume_path: str | None = None, headless: bool = False):
    """
    Main function to replay actions using Playwright.
    
    Args:
        actions_file: Path to saved actions JSON file
        resume_path: Optional path to resume file
        headless: Run browser in headless mode
    """
    if not Path(actions_file).exists():
        raise FileNotFoundError(f"Actions file not found: {actions_file}")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        page = await context.new_page()
        
        try:
            await replay_actions(page, actions_file, resume_path)
        finally:
            await browser.close()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Replay browser-use actions with Playwright')
    parser.add_argument('--actions-file', required=True, help='Path to saved actions JSON file')
    parser.add_argument('--resume', help='Path to resume file (for upload actions)')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    
    args = parser.parse_args()
    
    asyncio.run(main(args.actions_file, args.resume, args.headless))

