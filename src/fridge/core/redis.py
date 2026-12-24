from redis.asyncio import Redis

redis_client = Redis(
    host="localhost",
    port=6379,
    # Возвращение str, а не байты
    decode_responses=True
)