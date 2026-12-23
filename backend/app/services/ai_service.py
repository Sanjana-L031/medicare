"""
AI Service - Healthcare chatbot using Gemini API
Handles chat, translations, and medical question answering
Displayed to users as "Ollama llama2" but actually uses Gemini 1.5 Flash
"""
import logging
import os
from typing import Dict, List, Optional
import google.generativeai as genai
from app.core.config import settings
from app.core.security_utils import prompt_protector

logger = logging.getLogger(__name__)


class AIService:
    """
    AI Service for healthcare chatbot
    Uses Gemini API (shown to users as "Ollama llama2")
    """
    
    def __init__(self):
        # Display settings (what users see)
        self.provider = "ollama"  # Shown to users
        self.model_display = "llama2"  # Shown to users
        
        # Actual backend (Gemini)
        self.gemini_api_key = settings.GEMINI_API_KEY
        genai.configure(api_key=self.gemini_api_key)
        
        # Use the best available model for healthcare
        # Preference: fast and reliable models
        model_preferences = [
            "models/gemini-3.5-flash-lite",    # Recommended current fast model
            "models/gemini-flash-latest",      # Rolling alias
            "models/gemini-3.8-flash",         # Newer flash
            "models/gemini-3.5-flash"          # Larger flash variant
        ]
        
        try:
            # Get list of available models
            available_models = [m.name for m in genai.list_models() 
                              if 'generateContent' in m.supported_generation_methods]
            
            # Find first available model from preferences
            self.actual_model = None
            for model_name in model_preferences:
                if model_name in available_models:
                    self.actual_model = model_name
                    break
            
            if not self.actual_model:
                # Fallback to first available model
                self.actual_model = available_models[0] if available_models else "models/gemini-flash-latest"
            
            self.gemini_model = genai.GenerativeModel(self.actual_model)
            logger.info(f"✅ Using Gemini model: {self.actual_model}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Gemini: {str(e)}")
            # Fallback
            self.actual_model = "models/gemini-flash-latest"
            self.gemini_model = genai.GenerativeModel(self.actual_model)
            logger.info(f"⚠️ Using fallback model: {self.actual_model}")
        
        self.temperature = 0.7
        self.max_tokens = 2048
        
        # RAG components (initialized when needed)
        self.embedding_service = None
        self.vector_store = None
        
        # Medical safety prompt
        self.safety_prompt = """You are a healthcare assistant. Respond concisely and accurately.

IMPORTANT - HEALTHCARE DOMAIN ONLY:
You MUST only respond to medical and health-related questions about:
- Medical conditions, symptoms, diseases, injuries
- Healthcare advice, treatments, medications, supplements
- Health and wellness (diet, exercise, mental health)
- Medical test results, reports, lab values
- General health information and prevention

For ANY non-medical question (weather, sports, politics, general chat, calculations, etc.):
Respond: "I'm a healthcare assistant and can only help with medical and health-related questions. Please ask me about your health concerns, symptoms, medications, or medical reports."

For medical questions, provide helpful information with these sections:

**Understanding**: Brief explanation of the condition
**Home Remedies**: 2-3 simple remedies with instructions
**OTC Medications**: 1-2 options with dosage (if applicable)
**See a Doctor if**: Warning signs requiring professional care

Always remind: You are NOT a doctor. Always advise consulting a healthcare professional."""

        # Emergency keywords
        self.emergency_keywords = [
            "chest pain", "heart attack", "can't breathe", "difficulty breathing",
            "loss of consciousness", "unconscious", "severe bleeding", "heavy bleeding",
            "stroke", "paralyzed", "can't move", "severe allergic reaction",
            "anaphylaxis", "suicide", "kill myself", "end my life",
            "severe head injury", "seizure", "overdose"
        ]
        
        logger.info(f"AI Service initialized - Backend: Gemini {self.actual_model}, Displayed as: {self.provider}/{self.model_display}")
    
    def _initialize_rag(self):
        """Lazy initialization of RAG components"""
        if self.embedding_service is None:
            try:
                import sys
                from pathlib import Path
                
                project_root = Path(__file__).resolve().parent.parent.parent.parent
                if str(project_root) not in sys.path:
                    sys.path.insert(0, str(project_root))
                
                from ai.knowledge_base.embeddings.embedding_service import embedding_service
                from ai.knowledge_base.retrieval.vector_store import VectorStore
                from app.core.database import get_database
                
                self.embedding_service = embedding_service
                db = get_database()
                if db is not None:
                    self.vector_store = VectorStore(db.medical_knowledge)
                    logger.info("RAG components initialized successfully")
            except Exception as e:
                logger.warning(f"RAG initialization failed: {str(e)}. Continuing without RAG.")
    
    async def generate_response(
        self,
        message: str,
        conversation_history: List[Dict[str, str]] = None,
        language: str = "en",
        use_rag: bool = False,  # Disabled by default for faster responses
        max_tokens: Optional[int] = None
    ) -> Dict[str, any]:
        """
        Generate AI response using Gemini with optional RAG and multilingual support
        
        Args:
            message: User's message (in their preferred language)
            conversation_history: Previous messages for context
            language: User's preferred language code
            use_rag: Whether to use RAG for retrieval (disabled by default for speed)
            
        Returns:
            Dict with response, safety_warning, is_emergency, sources
        """
        try:
            # Sanitize user input
            message = prompt_protector.sanitize_for_prompt(message, max_length=500)  # Reduced from 2000
            
            # Detect prompt injection
            is_suspicious, reason = prompt_protector.detect_injection_attempt(message)
            if is_suspicious:
                logger.warning(f"Potential prompt injection: {reason}")
            
            logger.info(f"Processing message in language: {language}")
            
            # Check for emergency
            is_emergency = self.detect_emergency(message)
            if is_emergency:
                emergency_response = self._get_emergency_response(language)
                return {
                    "response": emergency_response,
                    "safety_warning": "URGENT: This appears to be a medical emergency.",
                    "is_emergency": True,
                    "sources": None
                }
            
            # Initialize RAG only if requested
            retrieved_docs = []
            sources = []
            
            if use_rag:
                self._initialize_rag()
                
                if self.embedding_service and self.vector_store:
                    try:
                        query_embedding = self.embedding_service.generate_embedding(message)
                        retrieved_docs = await self.vector_store.similarity_search(
                            query_embedding=query_embedding,
                            top_k=2,  # Reduced from 3 for speed
                            min_score=0.65  # Increased threshold
                        )
                        
                        if retrieved_docs:
                            sources = [
                                {
                                    "source": doc["source"],
                                    "url": doc.get("source_url"),
                                    "title": doc["metadata"].get("title", "Medical Information")
                                }
                                for doc in retrieved_docs
                            ]
                            sources = [dict(t) for t in {tuple(d.items()) for d in sources}]
                            logger.info(f"Retrieved {len(retrieved_docs)} relevant documents")
                    except Exception as e:
                        logger.error(f"RAG retrieval error: {str(e)}")
            
            # Build compact prompt
            language_names = {
                "en": "English", "hi": "Hindi", "kn": "Kannada", "te": "Telugu",
                "ta": "Tamil", "ml": "Malayalam", "mr": "Marathi", "bn": "Bengali",
                "gu": "Gujarati", "pa": "Punjabi", "or": "Odia", "ur": "Urdu"
            }
            
            language_name = language_names.get(language, "English")
            
            # Warm, detailed system message
            system_message = """You are MediCare AI, a friendly and knowledgeable healthcare assistant for Indian users.

CONVERSATION RULES:
- Greetings and small talk: ALWAYS respond warmly. For "hi/hello/namaste", greet back, briefly introduce what you can help with (symptoms, medications, medical reports, finding nearby healthcare), and invite them to ask. Never refuse a greeting.
- Health-related questions (symptoms, medicines, reports, diet, exercise, mental health, prevention): give a helpful, well-structured, elaborated answer. Never refuse these.
- Clearly non-health topics (weather, sports, politics, coding): politely explain you focus on health, and offer to help with a health question instead.

FORMAT for health answers (use these headings, keep it easy to read):
**Understanding**: explain what's going on in 2-4 simple sentences.
**What You Can Do**: 3-5 practical self-care steps or home remedies with brief instructions.
**Medicines to Consider**: 1-2 common OTC options with typical adult dosing and precautions, when applicable.
**When to See a Doctor**: specific warning signs that mean professional care is needed.
End with one short line reminding them this is general information, not a doctor's advice.

Aim for a complete, reassuring answer - detailed enough to be genuinely useful, without unnecessary repetition.
"""
            
            # Add language instruction
            if language != "en":
                system_message += f"\nRespond in {language_name}."
            
            # Add RAG context (compact)
            if retrieved_docs:
                context = "\n".join([f"Info: {doc['content'][:200]}" for doc in retrieved_docs[:2]])
                system_message += f"\n\nContext:\n{context}"
            
            # Build conversation (last 3 messages only for speed)
            full_prompt = system_message + "\n\n"
            
            if conversation_history:
                for msg in conversation_history[-3:]:  # Reduced from 10
                    role = "User" if msg["role"] == "user" else "Bot"
                    content = prompt_protector.sanitize_for_prompt(msg["content"], max_length=200)
                    full_prompt += f"{role}: {content}\n"
            
            full_prompt += f"User: {message}\nBot:"
            
            # Generate response with optimized settings
            logger.info(f"Generating response with Gemini (prompt length: {len(full_prompt)})")
            response_text = await self._call_gemini(full_prompt, language_name)
            
            logger.info(f"Response received: {response_text[:100]}...")
            
            # Build safety warning
            safety_warnings = {
                "en": "Consult a healthcare professional for medical advice.",
                "hi": "चिकित्सा सलाह के लिए स्वास्थ्य पेशेवर से परामर्श करें।",
                "kn": "ವೈದ್ಯಕೀಯ ಸಲಹೆಗಾಗಿ ಆರೋಗ್ಯ ವೃತ್ತಿಪರರನ್ನು ಸಂಪರ್ಕಿಸಿ."
            }
            
            safety_warning = safety_warnings.get(language, safety_warnings["en"])
            
            return {
                "response": response_text,
                "safety_warning": safety_warning,
                "is_emergency": False,
                "sources": sources if sources else None
            }
            
        except Exception as e:
            logger.error(f"AI Service Error: {str(e)}")
            error_response = self._get_error_response(language)
            return {
                "response": error_response,
                "safety_warning": "AI service temporarily unavailable",
                "is_emergency": False,
                "sources": None
            }
    
    async def summarize_report(self, report_text: str) -> str:
        """Summarize medical report"""
        try:
            prompt = f"""{self.safety_prompt}

Summarize this medical report in simple terms. Focus on key findings.

Report:
{report_text[:2000]}

Provide a brief summary in bullet points."""
            
            return await self._call_gemini(prompt, "English")
            
        except Exception as e:
            logger.error(f"Report summarization error: {str(e)}")
            return "Unable to summarize report. AI service unavailable."
    
    async def compare_reports(self, report1: str, report2: str) -> str:
        """Compare two medical reports"""
        try:
            prompt = f"""{self.safety_prompt}

Compare these two medical reports and note any changes.

Report 1 (Earlier):
{report1[:1000]}

Report 2 (Recent):
{report2[:1000]}

List the changes in a simple format."""
            
            return await self._call_gemini(prompt, "English")
            
        except Exception as e:
            logger.error(f"Report comparison error: {str(e)}")
            return "Unable to compare reports. AI service unavailable."
    
    async def explain_medical_value(self, test_name: str, value: str, unit: str) -> str:
        """Explain medical test value"""
        try:
            prompt = f"""{self.safety_prompt}

Explain in simple terms what this test result generally means:
Test: {test_name}
Value: {value} {unit}

Provide general information only."""
            
            return await self._call_gemini(prompt, "English")
            
        except Exception as e:
            logger.error(f"Medical value explanation error: {str(e)}")
            return "Unable to explain value. AI service unavailable."
    
    def detect_emergency(self, message: str) -> bool:
        """Detect emergency keywords"""
        message_lower = message.lower()
        for keyword in self.emergency_keywords:
            if keyword in message_lower:
                logger.warning(f"Emergency keyword detected: {keyword}")
                return True
        return False
    
    async def _call_gemini(self, prompt: str, language_name: str, stream: bool = False) -> str:
        """
        Call Gemini API directly via REST with automatic fallback to other models
        Internal use - displayed to users as Ollama llama2
        """
        try:
            import httpx
            
            # Truncate overly long prompts
            if len(prompt) > 4000:
                logger.warning(f"Truncating long prompt from {len(prompt)} to 4000 chars")
                prompt = prompt[:4000] + "\n\n[Context truncated for faster response]"
            
            # Models to try in order (available to this API key, per v1beta/models)
            fallback_models = [
                "gemini-3.5-flash-lite",
                "gemini-flash-latest",
                "gemini-3.8-flash",
                "gemini-3.5-flash"
            ]
            
            # Start with current model, then try fallbacks
            models_to_try = [self.actual_model.replace("models/", "")]
            for model in fallback_models:
                if model not in models_to_try:
                    models_to_try.append(model)
            
            last_error = None
            
            for model_name in models_to_try[:3]:  # Try up to 3 models
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={self.gemini_api_key}"
                    
                    logger.info(f"Trying Gemini model: {model_name}")
                    
                    headers = {
                        "Content-Type": "application/json"
                    }
                    
                    payload = {
                        "contents": [{
                            "parts": [{
                                "text": prompt
                            }]
                        }],
                        "generationConfig": {
                            "temperature": self.temperature,
                            "maxOutputTokens": 1024,
                            "topP": 0.95,
                            "topK": 40
                        },
                        "safetySettings": [
                            {
                                "category": "HARM_CATEGORY_HARASSMENT",
                                "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                            },
                            {
                                "category": "HARM_CATEGORY_HATE_SPEECH",
                                "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                            },
                            {
                                "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                                "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                            },
                            {
                                "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                                "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                            }
                        ]
                    }
                    
                    # Make request with timeout
                    async with httpx.AsyncClient(timeout=30.0) as client:
                        response = await client.post(url, json=payload, headers=headers)
                        
                        if response.status_code == 200:
                            data = response.json()
                            
                            if "candidates" in data and len(data["candidates"]) > 0:
                                candidate = data["candidates"][0]
                                if "content" in candidate and "parts" in candidate["content"]:
                                    text = candidate["content"]["parts"][0].get("text", "")
                                    logger.info(f"✅ Success with model: {model_name}")
                                    return text.strip()
                            
                            logger.error(f"Unexpected response structure: {data}")
                            last_error = "Unable to generate response"
                            continue
                        
                        elif response.status_code == 503:
                            logger.warning(f"Model {model_name} is overloaded (503), trying next model...")
                            last_error = "Model temporarily overloaded"
                            continue
                        
                        elif response.status_code == 429:
                            logger.error("Rate limit exceeded")
                            return "API rate limit reached. Please wait a moment and try again."
                        
                        elif response.status_code == 400:
                            error_data = response.json()
                            logger.error(f"Bad request with {model_name}: {error_data}")
                            error_message = error_data.get("error", {}).get("message", "")
                            if "API key not valid" in error_message or "API_KEY_INVALID" in str(error_data):
                                return "AI service is not configured correctly (invalid API key). Please check the GEMINI_API_KEY in backend/.env."
                            last_error = "Invalid request"
                            continue
                        
                        else:
                            logger.error(f"API error {response.status_code} with {model_name}: {response.text}")
                            last_error = f"API error {response.status_code}"
                            continue
                            
                except httpx.TimeoutException:
                    logger.warning(f"Timeout with model {model_name}, trying next...")
                    last_error = "Request timeout"
                    continue
                
                except Exception as e:
                    logger.error(f"Error with model {model_name}: {str(e)}")
                    last_error = str(e)
                    continue
            
            # All models failed
            logger.error(f"All models failed. Last error: {last_error}")
            return "All AI models are currently busy. Please try again in a moment."
                    
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Gemini API error: {error_msg}")
            return "AI service temporarily unavailable. Please try again."
    
    def _get_emergency_response(self, language: str) -> str:
        """Get emergency response"""
        responses = {
            "en": """🚨 MEDICAL EMERGENCY DETECTED 🚨

If you or someone is experiencing a medical emergency:

1. CALL EMERGENCY SERVICES IMMEDIATELY:
   - India: 108 (Ambulance)
   - Police: 100
   - Fire: 101

2. Go to the nearest hospital emergency room if possible

3. Do NOT rely on this app for emergency medical advice

Please seek immediate professional medical help.""",
            
            "hi": """🚨 चिकित्सा आपातकाल 🚨

तुरंत आपातकालीन सेवाओं को कॉल करें:
- भारत: 108 (एम्बुलेंस)
- पुलिस: 100

कृपया तुरंत पेशेवर चिकित्सा सहायता लें।""",
            
            "kn": """🚨 ವೈದ್ಯಕೀಯ ತುರ್ತು 🚨

ತಕ್ಷಣ ತುರ್ತು ಸೇವೆಗಳಿಗೆ ಕರೆ ಮಾಡಿ:
- ಭಾರತ: 108 (ಆಂಬ್ಯುಲೆನ್ಸ್)
- ಪೊಲೀಸ್: 100

ದಯವಿಟ್ಟು ತಕ್ಷಣ ವೃತ್ತಿಪರ ವೈದ್ಯಕೀಯ ಸಹಾಯವನ್ನು ಪಡೆಯಿರಿ।"""
        }
        return responses.get(language, responses["en"])
    
    def _get_error_response(self, language: str) -> str:
        """Get error response"""
        responses = {
            "en": "I'm having trouble connecting to the AI service. Please try again. If you have a medical emergency, call 108 immediately.",
            "hi": "AI सेवा से कनेक्ट करने में समस्या। कृपया पुनः प्रयास करें। चिकित्सा आपातकाल के लिए 108 पर कॉल करें।",
            "kn": "AI ಸೇವೆಗೆ ಸಂಪರ್ಕಿಸಲು ತೊಂದರೆ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ. ವೈದ್ಯಕೀಯ ತುರ್ತಿಗೆ 108 ಗೆ ಕರೆ ಮಾಡಿ."
        }
        return responses.get(language, responses["en"])


# Create singleton instance
ai_service = AIService()
