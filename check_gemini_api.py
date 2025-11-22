#!/usr/bin/env python3
"""Script to check Gemini API key and list available models"""

import os
import sys
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

def check_api_key():
    """Check if API key is set and list available models"""
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        print("❌ ERROR: GEMINI_API_KEY not found in environment variables")
        print("\nPlease set it in your .env file or export it:")
        print("  export GEMINI_API_KEY='your-api-key-here'")
        return False
    
    print(f"✅ API Key found: {api_key[:10]}...{api_key[-4:]}")
    print("\n" + "="*60)
    print("Checking available models...")
    print("="*60 + "\n")
    
    try:
        # Configure the API
        genai.configure(api_key=api_key)
        
        # List all available models
        models = list(genai.list_models())
        
        if not models:
            print("❌ No models found. Your API key may not have access to any models.")
            return False
        
        print(f"✅ Found {len(models)} model(s):\n")
        
        # Filter models that support generateContent
        generate_content_models = []
        for model in models:
            if 'generateContent' in model.supported_generation_methods:
                model_name = model.name.replace('models/', '')
                generate_content_models.append(model_name)
                print(f"  ✅ {model_name}")
                print(f"     Full name: {model.name}")
                if hasattr(model, 'display_name'):
                    print(f"     Display: {model.display_name}")
                print()
        
        if not generate_content_models:
            print("❌ No models found that support generateContent")
            return False
        
        print("="*60)
        print("Testing model access...")
        print("="*60 + "\n")
        
        # Test the first available model
        test_model_name = generate_content_models[0]
        print(f"Testing with model: {test_model_name}")
        
        try:
            model = genai.GenerativeModel(test_model_name)
            response = model.generate_content("Say 'Hello' in one word.")
            print(f"✅ Success! Model responded: {response.text.strip()}")
            print(f"\n✅ Your API key has access to at least: {test_model_name}")
            return True
        except Exception as e:
            print(f"❌ Failed to generate content: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Error checking models: {e}")
        print("\nPossible issues:")
        print("  1. Invalid API key")
        print("  2. API key doesn't have access to Gemini models")
        print("  3. Network connectivity issues")
        print("  4. API quota exceeded")
        return False

if __name__ == "__main__":
    success = check_api_key()
    sys.exit(0 if success else 1)

