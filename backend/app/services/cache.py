"""
Semantic caching service using Redis with in-memory fallback
"""

from typing import Optional, Dict, List
import json
import redis.asyncio as redis
from app.config import settings
import logging
import hashlib
import time
from collections import OrderedDict

logger = logging.getLogger(__name__)


class InMemoryCache:
    """Simple in-memory cache with TTL and LRU eviction"""

    def __init__(self, max_size: int = 1000, ttl: int = 3600):
        self.cache: OrderedDict = OrderedDict()
        self.max_size = max_size
        self.ttl = ttl
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[str]:
        """Get value from cache"""
        if key in self.cache:
            value, timestamp = self.cache[key]
            # Check if expired
            if time.time() - timestamp < self.ttl:
                # Move to end (most recently used)
                self.cache.move_to_end(key)
                self.hits += 1
                return value
            else:
                # Expired, remove it
                del self.cache[key]

        self.misses += 1
        return None

    def set(self, key: str, value: str):
        """Set value in cache"""
        # Remove oldest if at capacity
        if len(self.cache) >= self.max_size:
            self.cache.popitem(last=False)

        self.cache[key] = (value, time.time())

    def clear(self):
        """Clear all cache"""
        self.cache.clear()
        self.hits = 0
        self.misses = 0

    def get_stats(self) -> Dict:
        """Get cache statistics"""
        total = self.hits + self.misses
        hit_rate = self.hits / total if total > 0 else 0.0
        return {
            "enabled": True,
            "backend": "in-memory",
            "size": len(self.cache),
            "max_size": self.max_size,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": hit_rate
        }


class CacheService:
    """Service for semantic caching with Redis and in-memory fallback"""

    def __init__(self):
        """Initialize cache service"""
        self.redis_client = None
        self.memory_cache = InMemoryCache(max_size=1000, ttl=settings.redis_ttl)
        self.ttl = settings.redis_ttl
        self.similarity_threshold = settings.semantic_cache_threshold
        self.use_memory_fallback = False

    async def connect(self):
        """Connect to Redis, fallback to in-memory cache if unavailable"""
        try:
            self.redis_client = await redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
            await self.redis_client.ping()
            self.use_memory_fallback = False
            logger.info("✅ Connected to Redis for caching")
        except Exception as e:
            logger.warning(f"Redis unavailable: {e}")
            logger.info("✅ Using in-memory cache fallback (cache cleared on restart)")
            self.redis_client = None
            self.use_memory_fallback = True

    async def disconnect(self):
        """Disconnect from Redis"""
        if self.redis_client:
            await self.redis_client.close()

    def _generate_cache_key(self, query: str, user_context: Optional[Dict] = None) -> str:
        """
        Generate cache key from query and context

        Args:
            query: User query
            user_context: User context dict

        Returns:
            Cache key
        """
        # Create unique key from query and context
        key_data = {
            "query": query.lower().strip(),
            "team": user_context.get("team") if user_context else None
        }
        key_string = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        return f"cache:{key_hash}"

    async def get_cached_response(
        self,
        query: str,
        query_embedding: List[float],
        user_context: Optional[Dict] = None
    ) -> Optional[Dict]:
        """
        Get cached response if available

        Args:
            query: User query
            query_embedding: Query embedding vector
            user_context: User context dict

        Returns:
            Cached response dict or None
        """
        if not settings.enable_cache:
            return None

        cache_key = self._generate_cache_key(query, user_context)

        try:
            # Try Redis first
            if self.redis_client:
                cached_data = await self.redis_client.get(cache_key)
                if cached_data:
                    logger.info(f"🎯 Cache HIT (Redis) for query: {query[:50]}...")
                    return json.loads(cached_data)
            # Fallback to in-memory cache
            elif self.use_memory_fallback:
                cached_data = self.memory_cache.get(cache_key)
                if cached_data:
                    logger.info(f"🎯 Cache HIT (memory) for query: {query[:50]}...")
                    return json.loads(cached_data)

            logger.info(f"❌ Cache MISS for query: {query[:50]}...")
            return None

        except Exception as e:
            logger.error(f"Error getting cached response: {e}")
            return None

    async def cache_response(
        self,
        query: str,
        query_embedding: List[float],
        response: Dict,
        user_context: Optional[Dict] = None
    ):
        """
        Cache query response

        Args:
            query: User query
            query_embedding: Query embedding vector (unused but kept for compatibility)
            response: Response to cache
            user_context: User context dict
        """
        if not settings.enable_cache:
            return

        try:
            cache_key = self._generate_cache_key(query, user_context)
            cache_data = {
                "query": query,
                "response": response,
                "embedding": query_embedding[:10] if query_embedding else [],  # Store first 10 dims for debugging
                "user_context": user_context
            }
            cache_data_str = json.dumps(cache_data)

            # Try Redis first
            if self.redis_client:
                await self.redis_client.setex(
                    cache_key,
                    self.ttl,
                    cache_data_str
                )
                logger.info(f"💾 Cached (Redis) response for query: {query[:50]}...")
            # Fallback to in-memory cache
            elif self.use_memory_fallback:
                self.memory_cache.set(cache_key, cache_data_str)
                logger.info(f"💾 Cached (memory) response for query: {query[:50]}...")

        except Exception as e:
            logger.error(f"Error caching response: {e}")

    async def get_suggestions(self, partial_query: str, limit: int = 5) -> List[str]:
        """
        Get query suggestions from cache

        Args:
            partial_query: Partial query string
            limit: Max number of suggestions

        Returns:
            List of suggested queries
        """
        if not self.redis_client:
            return []

        try:
            # Scan cache keys for matches
            cursor = 0
            suggestions = []

            while len(suggestions) < limit:
                cursor, keys = await self.redis_client.scan(
                    cursor,
                    match="cache:*",
                    count=100
                )

                for key in keys:
                    if len(suggestions) >= limit:
                        break

                    cached_data = await self.redis_client.get(key)
                    if cached_data:
                        data = json.loads(cached_data)
                        query = data.get("query", "")

                        if partial_query.lower() in query.lower():
                            suggestions.append(query)

                if cursor == 0:
                    break

            return suggestions[:limit]

        except Exception as e:
            logger.error(f"Error getting suggestions: {e}")
            return []

    async def get_stats(self) -> Dict:
        """
        Get cache statistics

        Returns:
            Stats dict
        """
        if self.redis_client:
            try:
                info = await self.redis_client.info("stats")
                return {
                    "enabled": True,
                    "backend": "redis",
                    "keyspace_hits": info.get("keyspace_hits", 0),
                    "keyspace_misses": info.get("keyspace_misses", 0),
                    "hit_rate": self._calculate_hit_rate(info)
                }
            except Exception as e:
                logger.error(f"Error getting cache stats: {e}")
                return {"enabled": False}
        elif self.use_memory_fallback:
            return self.memory_cache.get_stats()
        else:
            return {"enabled": False}

    def _calculate_hit_rate(self, info: Dict) -> float:
        """Calculate cache hit rate"""
        hits = info.get("keyspace_hits", 0)
        misses = info.get("keyspace_misses", 0)
        total = hits + misses
        return hits / total if total > 0 else 0.0

    async def clear_cache(self):
        """Clear all cache entries"""
        try:
            if self.redis_client:
                await self.redis_client.flushdb()
                logger.info("Redis cache cleared")
            elif self.use_memory_fallback:
                self.memory_cache.clear()
                logger.info("In-memory cache cleared")
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")

    async def health_check(self) -> bool:
        """
        Check if Redis is accessible

        Returns:
            True if healthy, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            await self.redis_client.ping()
            return True
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return False


# Singleton instance
cache_service = CacheService()
