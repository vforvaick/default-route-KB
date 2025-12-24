"""
NetEng KB - Web Search Module
Google Custom Search API integration for web search fallback
"""
import os
import logging
import httpx
from typing import Optional

logger = logging.getLogger(__name__)


class GoogleCustomSearch:
    """
    Web search using Google Custom Search API
    Used as fallback when KB doesn't have an answer
    """
    
    def __init__(self):
        self.api_key = os.getenv("GOOGLE_API_KEY")
        self.cse_id = os.getenv("GOOGLE_CSE_ID", "24cb888129a134eef")
        self.base_url = "https://www.googleapis.com/customsearch/v1"
        
    def is_available(self) -> bool:
        """Check if Google CSE is configured"""
        return bool(self.api_key and self.api_key != "your-google-api-key-here")
    
    async def search(self, query: str, num_results: int = 5) -> Optional[dict]:
        """
        Search the web using Google Custom Search API
        
        Args:
            query: The search query
            num_results: Number of results (1-10)
            
        Returns:
            dict with 'results', 'total', 'query'
        """
        if not self.is_available():
            logger.warning("Google CSE API not configured")
            return None
        
        # Enhance query for network engineering context
        enhanced_query = f"{query} network engineering cisco juniper"
        
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    self.base_url,
                    params={
                        "key": self.api_key,
                        "cx": self.cse_id,
                        "q": enhanced_query,
                        "num": min(num_results, 10),
                    }
                )
                
                if response.status_code == 403:
                    logger.error("Google CSE API quota exceeded or invalid key")
                    return None
                
                if response.status_code != 200:
                    logger.error(f"Google CSE API error: {response.status_code} - {response.text}")
                    return None
                
                data = response.json()
                
                # Parse results
                items = data.get("items", [])
                results = []
                
                for item in items:
                    results.append({
                        "title": item.get("title", ""),
                        "link": item.get("link", ""),
                        "snippet": item.get("snippet", ""),
                        "source": item.get("displayLink", ""),
                    })
                
                # Build synthesized answer from snippets
                answer = self._build_answer(query, results)
                
                return {
                    "answer": answer,
                    "results": results,
                    "sources": [r["link"] for r in results],
                    "total": data.get("searchInformation", {}).get("totalResults", 0),
                    "model": "google-cse",
                }
                
        except httpx.TimeoutException:
            logger.error("Google CSE API timeout")
            return None
        except Exception as e:
            logger.error(f"Google CSE search failed: {e}")
            return None
    
    def _build_answer(self, query: str, results: list) -> str:
        """Build an answer from search results"""
        if not results:
            return f"No web results found for: {query}"
        
        parts = [f"## Web Search Results for: {query}\n"]
        
        for i, r in enumerate(results[:5], 1):
            parts.append(f"### {i}. [{r['title']}]({r['link']})")
            parts.append(f"> {r['snippet']}")
            parts.append(f"*Source: {r['source']}*\n")
        
        parts.append("\n---\n*Results from Google Custom Search*")
        
        return "\n".join(parts)


# Global instance
google_search = GoogleCustomSearch()


async def web_search_fallback(query: str) -> Optional[dict]:
    """
    Convenience function for web search fallback
    
    Returns:
        dict with 'answer', 'sources' or None if unavailable
    """
    return await google_search.search(query)


# Backward compatibility alias
perplexity = google_search
