"""
Translation Service - Simple language support
Ollama llama2 can handle multiple languages directly
"""
import logging
from typing import Dict

logger = logging.getLogger(__name__)


class TranslationService:
    """
    Simple translation service - Ollama handles multilingual responses
    """
    
    # Supported languages
    SUPPORTED_LANGUAGES = {
        "en": "English",
        "hi": "Hindi",
        "kn": "Kannada",
        "te": "Telugu",
        "ta": "Tamil",
        "ml": "Malayalam",
        "mr": "Marathi",
        "bn": "Bengali",
        "gu": "Gujarati",
        "pa": "Punjabi",
        "or": "Odia",
        "as": "Assamese"
    }
    
    def __init__(self):
        """Initialize translation service"""
        self.model_language = "en"
        
    def translate_to_model_language(self, text: str, source_lang: str = "auto") -> str:
        """Pass through - Ollama handles multilingual input"""
        return text
    
    def translate_from_model_language(self, text: str, target_lang: str) -> str:
        """Pass through - Ollama generates multilingual output"""
        return text
    
    def get_language_name(self, lang_code: str) -> str:
        """Get display name for language code"""
        return self.SUPPORTED_LANGUAGES.get(lang_code, "English")
    
    def is_supported_language(self, lang_code: str) -> bool:
        """Check if language is supported"""
        return lang_code in self.SUPPORTED_LANGUAGES
    
    def get_supported_languages(self) -> Dict[str, str]:
        """Get all supported languages"""
        return self.SUPPORTED_LANGUAGES.copy()


# Create singleton instance
translation_service = TranslationService()
