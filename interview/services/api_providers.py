import os
import google.generativeai as genai
import openai
import anthropic
from django.conf import settings
import logging
import json

logger = logging.getLogger(__name__)

class AIProvider:
    """Base class for AI providers"""
    def __init__(self):
        self.name = "BaseProvider"

    def generate_question(self, prompt: str) -> str:
        raise NotImplementedError

    def evaluate_response(self, prompt: str) -> dict:
        raise NotImplementedError

    def generate_feedback(self, prompt: str) -> str:
        raise NotImplementedError


class GeminiProvider(AIProvider):
    """Google Gemini Provider"""
    def __init__(self):
        self.name = "Gemini"
        api_key = getattr(settings, 'GEMINI_API_KEY', None) or os.getenv('GEMINI_API_KEY')
        if not api_key:
            api_key = os.getenv('NEXT_PUBLIC_GEMINI_API_KEY')
            
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found")
        genai.configure(api_key=api_key)
        # Validated model from list_models
        self.model = genai.GenerativeModel('models/gemini-flash-latest')

    def generate_question(self, prompt: str) -> str:
        response = self.model.generate_content(prompt)
        return response.text.strip()

    def evaluate_response(self, prompt: str) -> dict:
        # Force JSON response structure in prompt if not present, 
        # but the prompt builder usually handles it. 
        # Gemini ref: use generation_config for JSON if available, 
        # but legacy text prompting works too.
        response = self.model.generate_content(prompt)
        text = response.text.strip()
        # Clean markdown json block
        if text.startswith('```json'):
            text = text[7:]
        if text.endswith('```'):
            text = text[:-3]
        return json.loads(text.strip())

    def generate_feedback(self, prompt: str) -> str:
        response = self.model.generate_content(prompt)
        return response.text.strip()


class OpenAIProvider(AIProvider):
    """OpenAI GPT Provider"""
    def __init__(self):
        self.name = "OpenAI"
        api_key = os.getenv('OPENAI_PUBLIC_KEY') # User used this name in root .env
        if not api_key:
             # Try standard name too
            api_key = os.getenv('OPENAI_API_KEY')
        
        if not api_key:
            raise ValueError("OPENAI_API_KEY (or OPENAI_PUBLIC_KEY) not found")
            
        self.client = openai.OpenAI(api_key=api_key)
        self.model_name = "gpt-4o" # or gpt-3.5-turbo if preferred

    def generate_question(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return response.choices[0].message.content.strip()

    def evaluate_response(self, prompt: str) -> dict:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}, # Force JSON
            temperature=0.7
        )
        return json.loads(response.choices[0].message.content.strip())

    def generate_feedback(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return response.choices[0].message.content.strip()


class DeepSeekProvider(AIProvider):
    """DeepSeek Provider (OpenAI Compatible)"""
    def __init__(self):
        self.name = "DeepSeek"
        api_key = os.getenv('DEEPSEEK_PUBLIC_KEY')
        if not api_key:
            api_key = os.getenv('DEEPSEEK_API_KEY')
            
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY not found")
            
        self.client = openai.OpenAI(
            api_key=api_key, 
            base_url="https://api.deepseek.com"
        )
        self.model_name = "deepseek-chat"

    def generate_question(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return response.choices[0].message.content.strip()

    def evaluate_response(self, prompt: str) -> dict:
        # DeepSeek supports JSON format? Assuming yes, or valid JSON text return.
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.7
        )
        return json.loads(response.choices[0].message.content.strip())

    def generate_feedback(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return response.choices[0].message.content.strip()


class ClaudeProvider(AIProvider):
    """Anthropic Claude Provider"""
    def __init__(self):
        self.name = "Claude"
        api_key = os.getenv('CLAUDE_API_KEY') or os.getenv('ANTHROPIC_API_KEY')
        
        if not api_key:
            raise ValueError("CLAUDE_API_KEY (or ANTHROPIC_API_KEY) not found")
            
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model_name = "claude-3-opus-20240229" # or claude-3-sonnet-20240229

    def generate_question(self, prompt: str) -> str:
        message = self.client.messages.create(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model=self.model_name,
        )
        return message.content[0].text.strip()

    def evaluate_response(self, prompt: str) -> dict:
        # Claude is good at JSON if asked nicely or prefilled
        message = self.client.messages.create(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": prompt + "\n\n```json",  # Prefill to force JSON
                }
            ],
            model=self.model_name,
        )
        text = message.content[0].text.strip()
        # Clean markdown json block/prefill logic
        full_text = "{" + text if not text.startswith("{") and not text.startswith("```") else text
        if "```json" in full_text:
            import re
            match = re.search(r'```json\s*(\{.*?\})\s*```', full_text, re.DOTALL)
            if match:
                full_text = match.group(1)
            else:
                 # Try finding just brace
                match = re.search(r'(\{.*\})', full_text, re.DOTALL)
                if match:
                     full_text = match.group(1)
        
        if full_text.startswith("```"): full_text = full_text.strip("`").replace("json", "").strip()
        
        return json.loads(full_text)

    def generate_feedback(self, prompt: str) -> str:
         message = self.client.messages.create(
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model=self.model_name,
        )
         return message.content[0].text.strip()
