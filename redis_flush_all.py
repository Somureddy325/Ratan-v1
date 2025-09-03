import asyncio
import sys
import os
from datetime import datetime

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def clear_all_redis_data():
    """Clear ALL data from Redis - complete flush."""
    try:
        print("🔥 REDIS COMPLETE FLUSH OPERATION")
        print("=" * 50)
        print(f"⏰ Started at: {datetime.now().isoformat()}")
        
        # Method 1: Use chart_cache service directly (CORRECTED)
        try:
            print("\n1️⃣ Attempting to flush via chart_cache service...")
            from app.services.cache.redis_service import chart_cache
            
            # Ensure connection
            connected = await chart_cache._ensure_connected()
            if not connected:
                print("❌ Could not connect to Redis via chart_cache")
                raise Exception("Connection failed")
            
            print("✅ Connected to Redis via chart_cache")
            
            # Get Redis client
            redis_client = chart_cache.redis
            
            # Get info before flush (handle both sync and async)
            info_result = redis_client.info()
            if hasattr(info_result, '__await__'):
                info = await info_result
            else:
                info = info_result
            
            used_memory = info.get('used_memory_human', 'unknown')
            total_keys_before = info.get('db0', {}).get('keys', 0) if 'db0' in info else 0
            print(f"📊 Memory before flush: {used_memory}")
            print(f"📊 Keys before flush: {total_keys_before}")
            
            # Flush ALL databases (handle both sync and async)
            flushall_result = redis_client.flushall()
            if hasattr(flushall_result, '__await__'):
                result = await flushall_result
            else:
                result = flushall_result
            print(f"✅ FLUSHALL completed: {result}")
            
            # Verify it's empty (handle both sync and async)
            dbsize_result = redis_client.dbsize()
            if hasattr(dbsize_result, '__await__'):
                keys_count = await dbsize_result
            else:
                keys_count = dbsize_result
            print(f"🔍 Keys remaining after flush: {keys_count}")
            
            # Get info after flush (handle both sync and async)
            info_after_result = redis_client.info()
            if hasattr(info_after_result, '__await__'):
                info_after = await info_after_result
            else:
                info_after = info_after_result
            
            used_memory_after = info_after.get('used_memory_human', 'unknown')
            print(f"📊 Memory after flush: {used_memory_after}")
            
            if keys_count == 0:
                print("✅ Redis completely cleared via chart_cache service!")
                print(f"🗑️ Removed {total_keys_before} keys from Redis Cloud")
                return True
            else:
                print(f"⚠️ Warning: {keys_count} keys still remain")
                return False
                
        except Exception as e:
            print(f"❌ Chart cache service method failed: {str(e)}")
        
        # Method 2: Direct Redis Cloud connection
        try:
            print("\n2️⃣ Attempting direct Redis Cloud connection...")
            import redis.asyncio as redis
            from app.core.config import settings
            
            # Use the actual Redis URL from settings
            redis_url = getattr(settings, 'REDIS_URL', 'redis://localhost:6379/0')
            print(f"📡 Connecting to: {redis_url.split('@')[1] if '@' in redis_url else redis_url}")  # Hide credentials
            
            redis_direct = redis.Redis.from_url(
                redis_url,
                decode_responses=True,
                socket_connect_timeout=10,
                socket_timeout=10
            )
            
            # Ping to check connection
            pong = await redis_direct.ping()
            print(f"📡 Direct Redis ping: {pong}")
            
            # Get info before flush
            info = await redis_direct.info()
            used_memory = info.get('used_memory_human', 'unknown')
            total_keys_before = info.get('db0', {}).get('keys', 0) if 'db0' in info else 0
            print(f"� Memory before flush: {used_memory}")
            print(f"📊 Keys before flush: {total_keys_before}")
            
            # Flush all databases
            result = await redis_direct.flushall()
            print(f"✅ Direct FLUSHALL result: {result}")
            
            # Verify empty
            keys_count = await redis_direct.dbsize()
            print(f"🔍 Keys remaining: {keys_count}")
            
            await redis_direct.close()
            
            if keys_count == 0:
                print(f"✅ Redis completely cleared via direct connection!")
                print(f"🗑️ Removed {total_keys_before} keys from Redis Cloud")
                return True
            else:
                print(f"⚠️ Warning: {keys_count} keys still remain")
                return False
            
        except Exception as e:
            print(f"❌ Direct Redis Cloud method failed: {str(e)}")
        
        print("\n❌ All Redis clearing methods failed!")
        return False
        
    except Exception as e:
        print(f"❌ Critical error in Redis clear operation: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

async def verify_redis_empty():
    """Verify Redis is completely empty."""
    try:
        print("\n🔍 VERIFYING REDIS IS EMPTY...")
        print("-" * 30)
        
        from app.services.cache.redis_service import chart_cache
        
        # Ensure connection
        connected = await chart_cache._ensure_connected()
        if not connected:
            print("❌ Cannot verify - Redis connection failed")
            return False
        
        redis_client = chart_cache.redis
        
        # Check total keys (handle both sync and async)
        dbsize_result = redis_client.dbsize()
        if hasattr(dbsize_result, '__await__'):
            keys_count = await dbsize_result
        else:
            keys_count = dbsize_result
        print(f"📊 Total keys in current DB: {keys_count}")
        
        # Check for any remaining keys
        if keys_count > 0:
            keys_result = redis_client.keys("*")
            if hasattr(keys_result, '__await__'):
                keys = await keys_result
            else:
                keys = keys_result
            print(f"🔑 Remaining keys: {keys[:10]}...")  # Show first 10
            
            # Show key patterns
            patterns = {}
            for key in keys[:50]:  # Check first 50 keys
                prefix = key.split(':')[0] if ':' in key else key
                patterns[prefix] = patterns.get(prefix, 0) + 1
            
            print(f"📋 Key patterns found: {patterns}")
            return False
        else:
            print("✅ No keys found - Redis is completely empty!")
            
            # Get final memory usage
            info_result = redis_client.info()
            if hasattr(info_result, '__await__'):
                info = await info_result
            else:
                info = info_result
            
            used_memory = info.get('used_memory_human', 'unknown')
            print(f"📊 Final memory usage: {used_memory}")
            return True
        
    except Exception as e:
        print(f"❌ Verification failed: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 Starting Redis Complete Flush")
    print("🌐 Target: Redis Cloud Instance")
    
    async def main():
        success = await clear_all_redis_data()
        if success:
            empty = await verify_redis_empty()
            if empty:
                print(f"\n🎉 Redis flush completed successfully!")
                print(f"📝 All cached data has been permanently removed from Redis Cloud")
                print(f"🔄 Next natal interpreter call will fetch fresh data from AstroEngine")
            else:
                print(f"\n⚠️ Redis flush completed but some data may remain")
        else:
            print(f"\n💥 Redis flush failed!")
            print(f"🔧 Please check Redis connection and try again")
    
    asyncio.run(main())
