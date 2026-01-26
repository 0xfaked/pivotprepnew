import logging
from typing import List, Optional, Any
from .api_providers import AIProvider, GeminiProvider, OpenAIProvider, DeepSeekProvider, ClaudeProvider

logger = logging.getLogger(__name__)

class UnifiedAIService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(UnifiedAIService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        self.providers: List[AIProvider] = []
        self._initialize_providers()
        self._initialized = True

    def _initialize_providers(self):
        """Initialize all available providers"""
        # Priority 1: Gemini (Primary)
        try:
            self.providers.append(GeminiProvider())
            logger.info("Initialized Gemini Provider")
        except Exception as e:
            logger.warning(f"Failed to initialize Gemini: {e}")

        # Priority 2: OpenAI
        try:
            self.providers.append(OpenAIProvider())
            logger.info("Initialized OpenAI Provider")
        except Exception as e:
            logger.warning(f"Failed to initialize OpenAI: {e}")

        # Priority 3: DeepSeek
        try:
            self.providers.append(DeepSeekProvider())
            logger.info("Initialized DeepSeek Provider")
        except Exception as e:
            logger.warning(f"Failed to initialize DeepSeek: {e}")

        # Priority 4: Claude
        try:
            self.providers.append(ClaudeProvider())
            logger.info("Initialized Claude Provider")
        except Exception as e:
            logger.warning(f"Failed to initialize Claude: {e}")

        if not self.providers:
            logger.error("NO AI PROVIDERS AVAILABLE. System will fail.")

    def get_active_provider_name(self) -> str:
        return self.providers[0].name if self.providers else "None"

    def has_api_key(self) -> bool:
        return len(self.providers) > 0

    async def generate_question(self, prompt: str, interview_type: str) -> str:
        return await self._execute_with_fallback('generate_question', prompt)

    async def evaluate_response(self, prompt: str, interview_type: str) -> dict:
        return await self._execute_with_fallback('evaluate_response', prompt)

    async def generate_feedback(self, prompt: str) -> str:
        return await self._execute_with_fallback('generate_feedback', prompt)

    async def _execute_with_fallback(self, method_name: str, *args, **kwargs) -> Any:
        """Execute a method trying all providers in order"""
        last_error = None
        
        for provider in self.providers:
            try:
                logger.info(f"Attempting {method_name} with {provider.name}")
                
                method = getattr(provider, method_name)
                result = method(*args, **kwargs)
                return result
                
            except Exception as e:
                logger.error(f"Provider {provider.name} failed: {e}")
                last_error = e
                continue
        
        # If we get here, all providers failed
        logger.critical(f"All {len(self.providers)} providers failed for {method_name}")
        raise last_error or Exception("No AI providers available")

# Singleton accessor
def get_unified_service():
    return UnifiedAIService()
