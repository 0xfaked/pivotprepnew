import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv('GEMINI_API_KEY')
print(f"Testing API Key: {api_key[:5]}...")

genai.configure(api_key=api_key)

model_name = "gemini-flash-latest"

print(f"\nTesting model: {model_name} with system instruction")
try:
    # Test with system instruction (which is how the app uses it)
    model = genai.GenerativeModel(
        model_name,
        system_instruction="You are a helpful assistant."
    )
    response = model.generate_content("Say hello")
    print(f"Success! Response: {response.text}")
except Exception as e:
    print(f"Failed with system instruction: {e}")
    try:
        print("Retrying without system instruction...")
        model = genai.GenerativeModel(model_name)
        response = model.generate_content("You are a helpful assistant.\n\nSay hello")
        print(f"Success without system instruction! Response: {response.text}")
    except Exception as e2:
         print(f"Failed completely: {e2}")
