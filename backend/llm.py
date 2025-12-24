"""
NetEng KB - LLM Module
Gemini API integration with model-first rotation strategy
"""
import os
import logging
from typing import Optional, AsyncGenerator

logger = logging.getLogger(__name__)

# Model priority list - rotate through these when quota exceeded
# Rate limits are per model, so using multiple models maximizes quota
MODEL_PRIORITY = [
    "gemini-2.5-flash-lite",  # 10 RPM, 250K TPM, 20 RPD - lightest
    "gemini-3-flash",         # 5 RPM, 250K TPM, 20 RPD - newest
    "gemma-3-27b",            # 30 RPM, 15K TPM - high RPM fallback
]


class GeminiModelRotator:
    """
    Model-first rotation strategy for Gemini API
    
    Since rate limits are per model per project (not per API key),
    we rotate through models first, then keys if needed.
    """
    
    def __init__(self):
        self.keys = self._load_keys()
        self.current_key_index = 0
        self.current_model_index = 0
        self.failed_models = set()  # Models that hit quota
        self.failed_keys = set()    # Keys that are invalid
        self._current_client = None
        self._current_model = None
        
    def _load_keys(self) -> list[str]:
        """Load API keys from environment"""
        keys_str = os.getenv("GEMINI_API_KEYS", "")
        if keys_str:
            keys = [k.strip() for k in keys_str.split(",") if k.strip()]
            if keys:
                logger.info(f"Loaded {len(keys)} Gemini API keys")
                return keys
        
        single_key = os.getenv("GEMINI_API_KEY", "")
        if single_key and single_key != "your-gemini-api-key-here":
            logger.info("Using single Gemini API key")
            return [single_key]
        
        logger.warning("No Gemini API keys configured")
        return []
    
    def get_client(self):
        """Get Gemini client with model-first rotation"""
        if not self.keys:
            return None
        
        try:
            import google.generativeai as genai
            
            # Try each model
            for model_attempt in range(len(MODEL_PRIORITY)):
                model_name = MODEL_PRIORITY[self.current_model_index]
                
                # Skip exhausted models
                if model_name in self.failed_models:
                    self._rotate_model()
                    continue
                
                # Try each key for this model
                for key_attempt in range(len(self.keys)):
                    key = self.keys[self.current_key_index]
                    
                    # Skip invalid keys
                    if key in self.failed_keys:
                        self._rotate_key()
                        continue
                    
                    try:
                        genai.configure(api_key=key)
                        client = genai.GenerativeModel(model_name)
                        self._current_client = client
                        self._current_model = model_name
                        logger.info(f"Using {model_name} with key #{self.current_key_index + 1}")
                        return client
                    except Exception as e:
                        error_str = str(e).lower()
                        if "invalid" in error_str or "api key" in error_str:
                            logger.warning(f"Key #{self.current_key_index + 1} invalid")
                            self.failed_keys.add(key)
                            self._rotate_key()
                        else:
                            logger.warning(f"Error with {model_name}: {e}")
                            break  # Try next model
                
                self._rotate_model()
            
            logger.error("All models and keys exhausted")
            return None
            
        except ImportError:
            logger.warning("google-generativeai not installed")
            return None
    
    def _rotate_model(self):
        """Rotate to next model"""
        self.current_model_index = (self.current_model_index + 1) % len(MODEL_PRIORITY)
        logger.info(f"Rotating to model: {MODEL_PRIORITY[self.current_model_index]}")
    
    def _rotate_key(self):
        """Rotate to next key"""
        self.current_key_index = (self.current_key_index + 1) % len(self.keys)
    
    def get_current_model(self) -> str:
        """Get the currently active model name"""
        return self._current_model or MODEL_PRIORITY[0]
    
    def mark_model_exhausted(self, error: str):
        """Mark current model as quota exhausted, rotate to next"""
        if "quota" in error.lower() or "rate" in error.lower() or "429" in error:
            model = MODEL_PRIORITY[self.current_model_index]
            self.failed_models.add(model)
            logger.warning(f"Model {model} quota exhausted, rotating")
            self._rotate_model()
            self._current_client = None  # Force new client creation
    
    def mark_key_invalid(self, error: str):
        """Mark current key as invalid"""
        if "invalid" in error.lower() or "api key" in error.lower():
            key = self.keys[self.current_key_index]
            self.failed_keys.add(key)
            logger.warning(f"Key #{self.current_key_index + 1} marked invalid")
            self._rotate_key()
    
    def reset_quotas(self):
        """Reset exhausted models (call when quotas reset)"""
        self.failed_models.clear()
        logger.info("Model quotas reset")


# Global rotator instance - lazy initialized
_rotator = None


def _get_rotator() -> GeminiModelRotator:
    """Lazy initialize the rotator"""
    global _rotator
    if _rotator is None:
        _rotator = GeminiModelRotator()
    return _rotator


def get_llm_client():
    """Get Gemini client with model-first rotation"""
    return _get_rotator().get_client()


def get_current_model() -> str:
    """Get the currently active model name"""
    return _get_rotator().get_current_model()


def mark_model_exhausted(error: str):
    """Mark current model as quota exhausted"""
    _get_rotator().mark_model_exhausted(error)


def mark_key_invalid(error: str):
    """Mark current key as invalid"""
    _get_rotator().mark_key_invalid(error)


class RAGPipeline:
    """
    Retrieval-Augmented Generation pipeline
    1. Retrieve relevant KB chunks via hybrid search
    2. Build context from retrieved documents
    3. Generate response using Gemini
    """
    
    SYSTEM_PROMPT = """You are a Network Engineering knowledge assistant. 
Your job is to help network engineers with Cisco, Juniper, and general networking questions.

## Instructions:
1. Answer based ONLY on the provided context from the knowledge base
2. Include specific commands with proper syntax highlighting using ```cisco or ```junos code blocks
3. If the context doesn't fully answer the question, say so and suggest what to look up
4. Be concise but thorough - network engineers need actionable information
5. Reference the source documents when helpful

## Response Format:
- Use markdown formatting
- Include code blocks for commands
- Use tables for comparisons
- Keep explanations practical, not theoretical
"""

    def __init__(self, hybrid_search):
        """
        Args:
            hybrid_search: HybridSearch instance for retrieval
        """
        self.hybrid_search = hybrid_search
        self.client = get_llm_client()
    
    def _build_context(self, results: list[dict]) -> str:
        """Build context string from search results"""
        if not results:
            return "No relevant documents found in the knowledge base."
        
        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(f"## Source {i}: {r.get('title', 'Untitled')}")
            context_parts.append(f"File: {r.get('file_path', 'unknown')}")
            context_parts.append(f"Vendor: {r.get('vendor', 'N/A')}")
            context_parts.append(f"Category: {r.get('category', 'N/A')}")
            context_parts.append("")
            
            # Use snippet if available, otherwise use what we have
            content = r.get("snippet") or r.get("content", "")
            # Clean up HTML marks from FTS5
            content = content.replace("<mark>", "**").replace("</mark>", "**")
            context_parts.append(content[:1500])  # Limit context length
            context_parts.append("\n---\n")
        
        return "\n".join(context_parts)
    
    async def generate(self, query: str, top_k: int = 5) -> dict:
        """
        Generate RAG response with automatic model rotation on quota errors
        
        Returns:
            dict with 'response', 'sources', 'model_used'
        """
        # Step 1: Retrieve relevant documents
        results = await self.hybrid_search.search(query, top_k=top_k)
        sources = [r.get("file_path", "") for r in results]
        
        # Step 2: Build context and prompt
        context = self._build_context(results)
        prompt = f"""## Knowledge Base Context:
{context}

## User Question:
{query}

## Your Response:
"""
        full_prompt = f"{self.SYSTEM_PROMPT}\n\n{prompt}"
        
        # Step 3: Try generating with model rotation (up to 3 attempts)
        max_attempts = len(MODEL_PRIORITY)
        logger.info(f"Starting generation with {max_attempts} model attempts")
        
        for attempt in range(max_attempts):
            client = get_llm_client()
            logger.info(f"Attempt {attempt + 1}: client={client is not None}, model={get_current_model()}")
            
            if client is None:
                # No working client, return fallback
                return {
                    "response": self._format_search_results(results),
                    "sources": sources,
                    "model_used": None,
                    "fallback": True,
                }
            
            try:
                response = await client.generate_content_async(full_prompt)
                model_used = get_current_model()
                
                return {
                    "response": response.text,
                    "sources": sources,
                    "model_used": model_used,
                    "fallback": False,
                }
            except Exception as e:
                error_str = str(e)
                logger.warning(f"Generation attempt {attempt + 1} failed: {error_str[:100]}")
                
                # Check if quota/rate limit error
                if "429" in error_str or "quota" in error_str.lower() or "rate" in error_str.lower():
                    mark_model_exhausted(error_str)
                    continue  # Retry with next model
                elif "invalid" in error_str.lower() or "api key" in error_str.lower():
                    mark_key_invalid(error_str)
                    continue  # Retry with next key
                else:
                    # Non-retryable error
                    break
        
        # All attempts failed, return fallback
        logger.error("All LLM generation attempts failed")
        return {
            "response": f"*LLM unavailable, showing search results:*\n\n{self._format_search_results(results)}",
            "sources": sources,
            "model_used": None,
            "fallback": True,
        }
    
    async def generate_stream(self, query: str, top_k: int = 5) -> AsyncGenerator[str, None]:
        """
        Generate RAG response with streaming
        
        Yields:
            str chunks of the response
        """
        # Step 1: Retrieve
        results = await self.hybrid_search.search(query, top_k=top_k)
        
        if self.client is None:
            yield self._format_search_results(results)
            return
        
        # Step 2: Build prompt
        context = self._build_context(results)
        prompt = f"""{self.SYSTEM_PROMPT}

## Knowledge Base Context:
{context}

## User Question:
{query}

## Your Response:
"""
        
        # Step 3: Stream response
        try:
            response = await self.client.generate_content_async(
                prompt,
                stream=True
            )
            async for chunk in response:
                if chunk.text:
                    yield chunk.text
        except Exception as e:
            logger.error(f"LLM streaming failed: {e}")
            yield f"\n\n*Streaming failed: {e}*"
    
    def _format_search_results(self, results: list[dict]) -> str:
        """Format search results as markdown (fallback when LLM unavailable)"""
        if not results:
            return "No relevant documents found in the knowledge base."
        
        parts = ["## Found in Knowledge Base:\n"]
        for i, r in enumerate(results[:3], 1):
            parts.append(f"### {i}. {r.get('title', 'Untitled')}")
            parts.append(f"📁 `{r.get('file_path', '')}`")
            
            snippet = r.get("snippet", "")
            if snippet:
                # Clean HTML marks
                snippet = snippet.replace("<mark>", "**").replace("</mark>", "**")
                parts.append(f"\n{snippet[:500]}...")
            parts.append("")
        
        return "\n".join(parts)
