import asyncio
import sys
import os
from datetime import datetime

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def final_redis_flush():
    """Final comprehensive Redis flush."""
    try:
        print(f"🔥 FINAL REDIS FLUSH")
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 50)
        
        # Connect to Redis
        from app.services.cache.redis_service import chart_cache
        await chart_cache._ensure_connected()
        
        # Check current state
        print(f"\n🔍 CHECKING CURRENT STATE...")
        
        # Get all keys
        keys_result = chart_cache.redis.keys("*")
        if hasattr(keys_result, '__await__'):
            keys = await keys_result
        else:
            keys = keys_result
            
        # Get total count
        total_keys_result = chart_cache.redis.dbsize()
        if hasattr(total_keys_result, '__await__'):
            total_keys = await total_keys_result
        else:
            total_keys = total_keys_result
            
        # Get memory usage
        memory_result = chart_cache.redis.info('memory')
        if hasattr(memory_result, '__await__'):
            memory_info = await memory_result
        else:
            memory_info = memory_result
            
        memory_usage = memory_info.get('used_memory_human', 'Unknown')
        
        print(f"📊 Total keys: {total_keys}")
        print(f"💾 Memory usage: {memory_usage}")
        
        if keys:
            print(f"🔑 Found keys:")
            for key in keys:
                print(f"   - {key}")
        else:
            print(f"✅ No keys found")
        
        # Perform flush
        print(f"\n🧹 EXECUTING FLUSHALL...")
        flush_result = chart_cache.redis.flushall()
        if hasattr(flush_result, '__await__'):
            flush_success = await flush_result
        else:
            flush_success = flush_result
            
        print(f"✅ FLUSHALL result: {flush_success}")
        
        # Verify flush
        print(f"\n🔍 VERIFYING FLUSH...")
        
        # Check keys after flush
        keys_after_result = chart_cache.redis.dbsize()
        if hasattr(keys_after_result, '__await__'):
            keys_after = await keys_after_result
        else:
            keys_after = keys_after_result
            
        # Check memory after flush
        memory_after_result = chart_cache.redis.info('memory')
        if hasattr(memory_after_result, '__await__'):
            memory_after_info = await memory_after_result
        else:
            memory_after_info = memory_after_result
            
        memory_after = memory_after_info.get('used_memory_human', 'Unknown')
        
        print(f"📊 Keys after flush: {keys_after}")
        print(f"💾 Memory after flush: {memory_after}")
        
        # Final verification
        if keys_after == 0:
            print(f"\n🎉 REDIS COMPLETELY FLUSHED!")
            print(f"✅ All data removed successfully")
            print(f"✅ Cache is now empty")
            print(f"✅ Ready for fresh data")
        else:
            print(f"\n⚠️ WARNING: {keys_after} keys still remain")
            
        # Additional check - try to get any remaining keys
        remaining_keys_result = chart_cache.redis.keys("*")
        if hasattr(remaining_keys_result, '__await__'):
            remaining_keys = await remaining_keys_result
        else:
            remaining_keys = remaining_keys_result
            
        if remaining_keys:
            print(f"🔑 Remaining keys: {remaining_keys}")
        else:
            print(f"✅ Confirmed: No keys remaining")
            
        return keys_after == 0
        
    except Exception as e:
        print(f"❌ Error during final flush: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 EXECUTING FINAL REDIS FLUSH")
    
    success = asyncio.run(final_redis_flush())
    
    if success:
        print(f"\n🎯 FINAL FLUSH COMPLETED SUCCESSFULLY!")
        print(f"🧹 Redis is completely clean")
        print(f"📝 All cached data permanently removed")
    else:
        print(f"\n💥 Final flush encountered issues!")
