"""
NetEng KB - Markdown Indexer
Indexes markdown files from KB directory into SQLite + Vector Store
"""
import hashlib
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

import frontmatter
import yaml

from database import db
from semantic_search import vector_store

logger = logging.getLogger(__name__)


class KBIndexer:
    """Index markdown knowledge base files into SQLite + Vector Store"""
    
    def __init__(self, kb_path: str = "../kb"):
        self.kb_path = Path(kb_path)
        if not self.kb_path.exists():
            raise ValueError(f"KB path does not exist: {kb_path}")
    
    def _compute_checksum(self, content: str) -> str:
        """Compute MD5 checksum of content"""
        return hashlib.md5(content.encode()).hexdigest()
    
    def _parse_markdown(self, file_path: Path) -> Optional[dict]:
        """Parse markdown file with frontmatter"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_content = f.read()
            
            post = frontmatter.loads(raw_content)
            
            # Extract metadata
            metadata = post.metadata
            content = post.content
            
            # Get relative path from KB root
            rel_path = file_path.relative_to(self.kb_path)
            
            # Parse dates
            def parse_date(val):
                if val is None:
                    return None
                if isinstance(val, datetime):
                    return val.isoformat()
                return str(val)
            
            # Convert tags to JSON
            tags = metadata.get("tags", [])
            if isinstance(tags, list):
                tags_json = json.dumps(tags)
            else:
                tags_json = json.dumps([tags])
            
            return {
                "file_path": str(rel_path),
                "title": metadata.get("title", file_path.stem),
                "vendor": metadata.get("vendor"),
                "category": metadata.get("category"),
                "tags": tags_json,
                "content": content,
                "raw_markdown": raw_content,
                "difficulty": metadata.get("difficulty"),
                "time_to_resolve": metadata.get("time_to_resolve"),
                "created_at": parse_date(metadata.get("created_at")),
                "updated_at": parse_date(metadata.get("updated_at")),
                "last_verified": parse_date(metadata.get("last_verified")),
                "checksum": self._compute_checksum(raw_content),
            }
        except Exception as e:
            logger.error(f"Failed to parse {file_path}: {e}")
            return None
    
    async def index_all(self, rebuild_vectors: bool = False) -> dict:
        """
        Index all markdown files in KB directory
        
        Args:
            rebuild_vectors: If True, clear and rebuild vector store
        """
        stats = {"indexed": 0, "skipped": 0, "errors": 0, "vectors": 0}
        
        # Find all markdown files
        md_files = list(self.kb_path.rglob("*.md"))
        logger.info(f"Found {len(md_files)} markdown files")
        
        # Collect entries for vector indexing
        entries_for_vectors = []
        
        for file_path in md_files:
            # Skip README and non-KB files
            if file_path.name.lower() in ["readme.md"]:
                stats["skipped"] += 1
                continue
            
            entry = self._parse_markdown(file_path)
            if entry:
                # Check if already indexed with same checksum
                existing = await db.get_entry_by_path(entry["file_path"])
                if existing and existing.get("checksum") == entry["checksum"]:
                    stats["skipped"] += 1
                    # Still collect for vector indexing if rebuilding
                    if rebuild_vectors:
                        entries_for_vectors.append(entry)
                    continue
                
                await db.upsert_entry(entry)
                stats["indexed"] += 1
                entries_for_vectors.append(entry)
                logger.info(f"Indexed: {entry['file_path']}")
            else:
                stats["errors"] += 1
        
        # Index vectors
        if entries_for_vectors or rebuild_vectors:
            await self._index_vectors(entries_for_vectors, rebuild=rebuild_vectors)
            stats["vectors"] = len(entries_for_vectors)
        
        return stats
    
    async def _index_vectors(self, entries: list[dict], rebuild: bool = False):
        """Index entries into vector store for semantic search"""
        if rebuild:
            vector_store.clear()
            logger.info("Cleared vector store for rebuild")
        
        if not entries:
            logger.info("No entries to index into vector store")
            return
        
        # Prepare texts and metadata for embedding
        texts = []
        metadatas = []
        
        for entry in entries:
            # Create searchable text: title + content (truncated)
            text = f"{entry['title']}\n\n{entry['content'][:2000]}"
            texts.append(text)
            
            metadatas.append({
                "file_path": entry["file_path"],
                "title": entry["title"],
                "vendor": entry.get("vendor"),
                "category": entry.get("category"),
                "tags": entry.get("tags"),
            })
        
        # Add to vector store
        vector_store.add(texts, metadatas)
        logger.info(f"Indexed {len(texts)} entries into vector store")
    
    async def index_file(self, file_path: Path) -> bool:
        """Index a single markdown file"""
        entry = self._parse_markdown(file_path)
        if entry:
            await db.upsert_entry(entry)
            # Also add to vector store
            await self._index_vectors([entry], rebuild=False)
            return True
        return False


async def reindex_kb(kb_path: str = "../kb", rebuild_vectors: bool = True):
    """Full reindex of knowledge base"""
    await db.init_schema()
    indexer = KBIndexer(kb_path)
    stats = await indexer.index_all(rebuild_vectors=rebuild_vectors)
    print(f"Indexing complete: {stats}")
    return stats


if __name__ == "__main__":
    import asyncio
    asyncio.run(reindex_kb())

