"""
Gemini AI Service
Python port of the TypeScript Gemini service for question generation and evaluation
"""

import google.generativeai as genai
from django.conf import settings
import json
import logging

logger = logging.getLogger(__name__)


class GeminiService:
    """Service for interacting with Google's Gemini AI"""
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        if self.api_key:
            genai.configure(api_key=self.api_key)
        self.model_names = [
            "gemini-flash-latest",
            "gemini-2.0-flash",
            "gemini-2.0-flash-lite"
        ]
    
    def has_api_key(self):
        """Check if API key is configured"""
        return bool(self.api_key)
    
    async def generate_question(self, prompt, interview_type):
        """
        Generate an interview question using Gemini AI
        
        Args:
            prompt: The prompt containing context and requirements
            interview_type: Type of interview (HR, Technical, Behavioral)
        
        Returns:
            str: Generated question text
        """
        if not self.api_key:
            raise ValueError('API key not set. Please configure your Gemini API key.')
        
        try:
            # Determine if context is provided
            has_context = any(marker in prompt for marker in ['CANDIDATE', 'TARGET ROLE', 'RESUME'])
            
            # Build system instruction
            if has_context:
                system_instruction = """You are an AI interviewer. CRITICAL RULES:
1. You MUST generate questions that are PERSONALIZED to the specific candidate's background (role, resume, skills)
2. You MUST NOT ask generic questions that could apply to anyone
3. If a role is specified (e.g., "Blockchain Developer Intern"), your question MUST be specific to that role
4. If a resume is provided, you MUST reference specific projects, technologies, or experiences from it
5. Generic questions like "Explain var, let, const" are FORBIDDEN when context is provided
6. Return ONLY the question text, nothing else."""
            else:
                system_instruction = 'You are an AI interviewer. Return ONLY the question text, nothing else.'
            
            full_prompt = f"{prompt}\n\nIMPORTANT: Return ONLY the question text, nothing else. No preamble, no explanation, just the question."
            
            # Try each model
            for model_name in self.model_names:
                try:
                    # Try with system instruction first
                    try:
                        model = genai.GenerativeModel(
                            model_name=model_name,
                            system_instruction=system_instruction
                        )
                        current_prompt = full_prompt
                    except Exception as e:
                        logger.warning(f"systemInstruction not supported for {model_name}, embedding in prompt")
                        model = genai.GenerativeModel(model_name=model_name)
                        current_prompt = f"{system_instruction}\n\n{full_prompt}"
                    
                    # Generate content
                    response = model.generate_content(current_prompt)
                    question = response.text
                    
                    if not question:
                        raise ValueError('No response from Gemini API - empty response received')
                    
                    # Clean up the response
                    cleaned_question = question.strip().strip('"').strip("'")
                    
                    if has_context:
                        logger.info(f"Generated question with context: {cleaned_question[:100]}")
                    
                    return cleaned_question
                    
                except Exception as api_error:
                    error_msg = str(api_error)
                    if '404' in error_msg or 'not found' in error_msg.lower():
                        logger.warning(f"Model {model_name} not found (404), trying next model...")
                        continue
                    else:
                        logger.warning(f"Model {model_name} failed: {error_msg}, trying next model...")
                        continue
            
            raise Exception(f"Failed to use any Gemini model. Tried models: {', '.join(self.model_names)}")
            
        except Exception as error:
            error_message = str(error)
            logger.error(f"Question generation failed: {error_message}")
            
            # Provide helpful error messages
            if 'API key' in error_message or 'API_KEY' in error_message or '401' in error_message or '403' in error_message:
                raise ValueError('Invalid or missing API key. Please check your Gemini API key in settings.')
            elif '429' in error_message or 'quota' in error_message or 'rate limit' in error_message:
                raise ValueError('API rate limit exceeded. Please try again later.')
            elif '404' in error_message or 'not found' in error_message:
                raise ValueError(f"Model not found (404). Error: {error_message}")
            elif '400' in error_message or 'Bad Request' in error_message:
                raise ValueError(f"API request error: {error_message}")
            else:
                raise ValueError(f"Gemini API error: {error_message}")
    
    async def evaluate_response(self, prompt, interview_type):
        """
        Evaluate a candidate's answer using Gemini AI
        
        Args:
            prompt: The evaluation prompt with question and answer
            interview_type: Type of interview
        
        Returns:
            dict: Evaluation with score, feedback, strength, improvement
        """
        if not self.api_key:
            raise ValueError('API key not set. Please configure your Gemini API key.')
        
        try:
            # Try each model for evaluation
            for model_name in self.model_names:
                try:
                    model = genai.GenerativeModel(
                        model_name=model_name,
                        generation_config={"response_mime_type": "application/json"}
                    )
                    
                    eval_prompt = f"""{prompt}

IMPORTANT: Respond with ONLY a valid JSON object in this exact format:
{{
  "score": <number between 0 and 100>,
  "feedback": "<2-3 sentences of feedback>",
  "strength": "<one key strength>",
  "improvement": "<one area for improvement>"
}}

Do not include any text before or after the JSON object."""
                    
                    response = model.generate_content(eval_prompt)
                    content = response.text
                    
                    if not content:
                        raise ValueError('No response from Gemini API')
                    
                    evaluation = json.loads(content)
                    
                    # Validate and normalize score
                    evaluation['score'] = max(0, min(100, evaluation['score']))
                    
                    return evaluation
                    
                except Exception as e:
                    logger.warning(f"Model {model_name} failed for evaluation, trying next")
                    continue
            
            raise Exception('Failed to initialize any Gemini model for evaluation')
            
        except Exception as error:
            logger.error(f"Evaluation failed: {str(error)}")
            raise
    
    async def generate_feedback(self, prompt):
        """
        Generate general feedback or help text
        
        Args:
            prompt: The feedback prompt
        
        Returns:
            str: Generated feedback text
        """
        if not self.api_key:
            raise ValueError('API key not set. Please configure your Gemini API key.')
        
        try:
            for model_name in self.model_names:
                try:
                    model = genai.GenerativeModel(model_name=model_name)
                    response = model.generate_content(prompt)
                    return response.text or 'Unable to generate feedback.'
                except Exception as e:
                    logger.warning(f"Model {model_name} failed for feedback, trying next")
                    continue
            
            raise Exception('Failed to initialize any Gemini model for feedback')
            
        except Exception as error:
            logger.error(f"Feedback generation failed: {str(error)}")
            raise
    
    async def get_general_help(self, query):
        """
        Get help or hints for the candidate
        
        Args:
            query: The help query from the candidate
        
        Returns:
            str: Help response
        """
        if not self.api_key:
            raise ValueError('API key not set. Please configure your Gemini API key.')
        
        try:
            for model_name in self.model_names:
                try:
                    model = genai.GenerativeModel(model_name=model_name)
                    
                    system_prompt = f"""You are a helpful AI interview assistant. 
The candidate is currently taking a technical interview.
They are asking for help or clarification: "{query}".

Provide a helpful, concise answer. 
- If they ask about a concept, explain it clearly.
- If they ask for a hint, provide a subtle hint without giving away the full answer to a potential interview question.
- Keep your tone encouraging and professional.
- Do not mention that you are an AI model unless asked.

Answer:"""
                    
                    response = model.generate_content(system_prompt)
                    return response.text or 'Unable to generate help response.'
                    
                except Exception as e:
                    logger.warning(f"Model {model_name} failed for help, trying next")
                    continue
            
            raise Exception('Failed to initialize any Gemini model for help')
            
        except Exception as error:
            logger.error(f"Failed to get help: {str(error)}")
            raise


# Singleton instance
_gemini_service_instance = None


def get_gemini_service():
    """Get or create the Gemini service singleton"""
    global _gemini_service_instance
    if _gemini_service_instance is None:
        _gemini_service_instance = GeminiService()
    return _gemini_service_instance
