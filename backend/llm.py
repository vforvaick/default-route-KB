"""
NetEng KB - LLM Module
CLIProxy Integration (OpenAI Compatible)
"""
import os
import logging
from typing import Optional, AsyncGenerator
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

# Constants
DEFAULT_MODEL = "gemini-2.5-flash"
DEFAULT_BASE_URL = "http://161.118.210.22:8317/v1"
DEFAULT_API_KEY = "cliproxy-secret-2024"

class LLMClient:
    """
    OpenAI-compatible client for CLIProxy
    """
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", DEFAULT_API_KEY)
        self.base_url = os.getenv("CLIPROXY_URL", DEFAULT_BASE_URL)
        self.model = os.getenv("LLM_MODEL", DEFAULT_MODEL)
        
        logger.info(f"Initializing LLM Client: URL={self.base_url}, Model={self.model}")
        
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

    async def generate_content(self, prompt: str, stream: bool = False):
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                stream=stream,
                max_tokens=2048
            )
            return response
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise e

# Global client instance
_llm_client = None

def get_llm_client():
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client

def get_current_model() -> str:
    return get_llm_client().model

class RAGPipeline:
    """
    Retrieval-Augmented Generation pipeline
    """
    
    SYSTEM_PROMPT = """You are a Network Engineering knowledge assistant. 
Your job is to help network engineers with Cisco, Juniper, F5, Infoblox and general networking questions.

## Instructions:
1. Answer based ONLY on the provided context from the knowledge base
2. Include specific commands with proper syntax highlighting
3. If the context doesn't fully answer the question, say so and suggest what to look up
4. Be concise but practical

## Response Format:
- Use markdown formatting
- Include code blocks for commands
"""

    def __init__(self, hybrid_search):
        self.hybrid_search = hybrid_search
        self.llm = get_llm_client()
    
    def _build_context(self, results: list[dict]) -> str:
        if not results:
            return "No relevant documents found in the knowledge base."
        
        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(f"## Source {i}: {r.get('title', 'Untitled')}")
            context_parts.append(f"File: {r.get('file_path', 'unknown')}")
            content = r.get("snippet") or r.get("content", "")
            content = content.replace("<mark>", "**").replace("</mark>", "**")
            # Increase context window for large files (Flash model has 1M context)
            context_parts.append(content[:10000])
            context_parts.append("\n---\n")
        
        return "\n".join(context_parts)
    
    async def generate(self, query: str, top_k: int = 5) -> dict:
        # Step 1: Retrieve
        results = await self.hybrid_search.search(query, top_k=top_k)
        sources = [r.get("file_path", "") for r in results]
        
        # Step 2: Build prompt
        context = self._build_context(results)
        prompt = f"""{self.SYSTEM_PROMPT}

## Knowledge Base Context:
{context}

## User Question:
{query}

## Your Response:
"""
        
        # Step 3: Generate
        try:
            response = await self.llm.generate_content(prompt)
            content = response.choices[0].message.content
            
            return {
                "response": content,
                "sources": sources,
                "model_used": get_current_model(),
                "fallback": False,
            }
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            return {
                "response": f"*LLM unavailable (Error: {str(e)}). Showing search results:*\n\n{self._format_search_results(results)}",
                "sources": sources,
                "model_used": None,
                "fallback": True,
            }

    async def generate_stream(self, query: str, top_k: int = 5) -> AsyncGenerator[str, None]:
        results = await self.hybrid_search.search(query, top_k=top_k)
        
        context = self._build_context(results)
        prompt = f"""{self.SYSTEM_PROMPT}

## Knowledge Base Context:
{context}

## User Question:
{query}

## Your Response:
"""
        
        try:
            stream = await self.llm.generate_content(prompt, stream=True)
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"Streaming failed: {e}")
            yield f"\n\n*Streaming failed: {e}*"

    def _format_search_results(self, results: list[dict]) -> str:
        if not results:
            return "No relevant documents found."
        
        parts = ["## Found in Knowledge Base:\n"]
        for i, r in enumerate(results[:3], 1):
            parts.append(f"### {i}. {r.get('title', 'Untitled')}")
            parts.append(f"📁 `{r.get('file_path', '')}`")
            snippet = r.get("snippet", "") or r.get("content", "")
            if snippet:
                parts.append(f"\n{snippet[:500]}...")
            parts.append("")
        return "\n".join(parts)
