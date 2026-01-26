import os
import google.generativeai as genai
from pathlib import Path
from dotenv import load_dotenv
import asyncio
import json

# Setup
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
load_dotenv(BASE_DIR.parent / '.env')

api_key = os.getenv('GEMINI_API_KEY') or os.getenv('NEXT_PUBLIC_GEMINI_API_KEY')
print(f"API Key: {api_key[:5]}...")

genai.configure(api_key=api_key)

# Test Model
MODEL_NAME = 'models/gemini-flash-latest' # The one we set
print(f"Testing Model: {MODEL_NAME}")
model = genai.GenerativeModel(MODEL_NAME)

async def run_tests():
    print("\n1. Testing Generate Question...")
    try:
        response = model.generate_content("Generate a hello world interview question.")
        print(f"✅ Success: {response.text[:50]}...")
    except Exception as e:
        print(f"❌ Failed Question: {e}")
        return

    print("\n2. Testing Evaluation (JSON)...")
    try:
        # Simulate evaluation prompt
        prompt = """Evaluate this answer: "I don't know". 
        Format as JSON with fields: score, feedback, strength, improvement."""
        response = model.generate_content(prompt)
        text = response.text
        print(f"Raw Response: {text[:100]}...")
        # Try parse
        if '```json' in text:
            text = text.split('```json')[1].split('```')[0]
        elif '```' in text:
            text = text.split('```')[1].split('```')[0]
        
        data = json.loads(text.strip())
        print(f"✅ Success JSON: {data}")
    except Exception as e:
        print(f"❌ Failed Evaluation: {e}")

    print("\n3. Testing Feedback...")
    try:
        response = model.generate_content("Give feedback on score 50.")
        print(f"✅ Success Feedback: {response.text[:50]}...")
    except Exception as e:
        print(f"❌ Failed Feedback: {e}")

if __name__ == "__main__":
    asyncio.run(run_tests())
