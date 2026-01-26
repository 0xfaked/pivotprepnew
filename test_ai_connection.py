import os
import django
from django.conf import settings
from pathlib import Path
from dotenv import load_dotenv
import asyncio

# Setup Django standalone
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'django_interview.settings')
django.setup()

# Explicitly load env like settings.py does
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
load_dotenv(BASE_DIR.parent / '.env')

from interview.services.unified_ai_service import get_unified_service

async def test():
    print("--- DIAGNOSTICS START ---")
    
    # Check Env strings
    print(f"GEMINI_KEY present: {'GEMINI_API_KEY' in os.environ or 'NEXT_PUBLIC_GEMINI_API_KEY' in os.environ}")
    print(f"OPENAI_KEY present: {'OPENAI_PUBLIC_KEY' in os.environ or 'OPENAI_API_KEY' in os.environ}")
    print(f"DEEPSEEK_KEY present: {'DEEPSEEK_PUBLIC_KEY' in os.environ}")
    
    service = get_unified_service()
    
    print(f"\nInitialized Providers: {[p.name for p in service.providers]}")
    
    if not service.providers:
        print("❌ CRITICAL: No providers initialized.")
        return

    print("\n--- TESTING PROVIDERS ---")
    question_prompt = "Generate a short hello world interview question."
    
    for provider in service.providers:
        print(f"\nTesting {provider.name}...")
        try:
            # We call the provider directly to isolate errors
            response = provider.generate_question(question_prompt)
            print(f"✅ {provider.name} SUCCESS. Response len: {len(response)}")
        except Exception as e:
            print(f"❌ {provider.name} FAILED: {e}")

    print("\n--- DIAGNOSTICS END ---")

if __name__ == "__main__":
    asyncio.run(test())
