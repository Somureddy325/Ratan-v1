import pytest
import asyncio
from app.services.cache.redis_service import ChartCacheService

import pytest
from app.services.cache.redis_service import ChartCacheService

import pytest
from app.services.cache.redis_service import ChartCacheService

@pytest.mark.asyncio
async def test_redis_connection_and_store_data():
    redis_url = (
        "redis://default:ld7dfWRq3s78EIDW3QXwnqhzPuZDNvbo@"
        "redis-14832.c61.us-east-1-3.ec2.redns.redis-cloud.com:14832"
    )
    redis_service = ChartCacheService(redis_url)

    await redis_service._connect()
    assert redis_service.is_connected, "❌ Redis connection failed"

    user_id = "test_user"
    chart_type = "natal"
    test_data = {"example": "chart"}

    # Set chart data
    result = await redis_service.set_chart(user_id, chart_type, test_data, ttl=60)
    assert result, "❌ Failed to set chart data"

    # Get chart data
    cached_data = await redis_service.get_chart(user_id, chart_type)
    assert cached_data == test_data, "❌ Cached data does not match expected"

    # Invalidate chart
    deleted = await redis_service.invalidate_chart(user_id, chart_type)
    assert deleted, "❌ Failed to invalidate chart cache"

    # Ensure data is gone
    cached_data_after = await redis_service.get_chart(user_id, chart_type)
    assert cached_data_after is None, "❌ Chart data was not deleted"
