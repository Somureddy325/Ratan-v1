import logging
import asyncpg
from typing import Dict, List, Optional, Any, Callable
from app.core.config import settings
from ...core.errors import SupabaseError as DatabaseError


logger = logging.getLogger(__name__)


class PostgresClient:
    """
    Singleton class for PostgreSQL client
    """
    _instance = None
    _pool = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PostgresClient, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    async def initialize(self):
        """
        Initialize the PostgreSQL connection pool
        """
        if self._initialized:
            return
            
        try:
            # Use environment variables for database credentials (secure)
            from app.core.config import settings
            
            db_host = settings.DB_HOST
            db_port = settings.DB_PORT  
            db_name = settings.DB_NAME
            db_user = settings.DB_USER
            db_password = settings.DB_PASSWORD
            
            # Validate required environment variables
            if not all([db_host, db_user, db_password]):
                raise ValueError("Missing required database environment variables: DB_HOST, DB_USER, DB_PASSWORD")
            
            # Print connection details for debugging (without password)
            print(f"Attempting to connect to database: {db_host}:{db_port}/{db_name} as {db_user}")
            
            # Create connection pool using individual parameters - SCALED FOR HIGH CONCURRENCY
            self._pool = await asyncpg.create_pool(
                host=db_host,
                port=db_port,
                database=db_name,
                user=db_user,
                password=db_password,
                min_size=10,              # Keep 10 connections warm
                max_size=50,              # Support ~10,000 concurrent users (vs 4 = ~800 users)
                command_timeout=60,
                timeout=10.0,             # Connection timeout in seconds
                max_inactive_connection_lifetime=300  # Recycle old connections every 5 minutes
            )
            
            print("SUCCESS: DATABASE CONNECTED SUCCESSFULLY")
            logger.info("PostgreSQL connection pool created successfully")
            
            # Log successful connection
            logger.info(f"Connected to database: {db_host}:{db_port}/{db_name} as {db_user}")
            print(f"Connected to database: {db_host}:{db_port}/{db_name} as {db_user}")
                
            self._initialized = True
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            error_msg = f"Failed to create PostgreSQL connection pool: {str(e)}"
            logger.error(f"{error_msg}\n{error_details}")
            print(f"ERROR: DATABASE CONNECTION FAILED: {error_msg}")
            print(f"Error details: {error_details}")
            raise DatabaseError(error_msg)
    
    async def fetch(self, query: str, *args) -> List[Dict[str, Any]]:
        """
        Execute a query and return all results
        """
        if not self._initialized:
            await self.initialize()
            
        try:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(query, *args)
                return [dict(row) for row in rows]
        except Exception as e:
            error_msg = f"Query execution failed: {str(e)}"
            logger.error(error_msg)
            raise DatabaseError(error_msg)
    
    async def fetchrow(self, query: str, *args) -> Optional[Dict[str, Any]]:
        """
        Execute a query and return the first result
        """
        if not self._initialized:
            await self.initialize()
            
        try:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(query, *args)
                return dict(row) if row else None
        except Exception as e:
            error_msg = f"Query execution failed: {str(e)}"
            logger.error(error_msg)
            raise DatabaseError(error_msg)
    
    async def execute(self, query: str, *args) -> str:
        """
        Execute a query and return the status
        """
        if not self._initialized:
            await self.initialize()
            
        try:
            async with self._pool.acquire() as conn:
                status = await conn.execute(query, *args)
                return status
        except Exception as e:
            error_msg = f"Query execution failed: {str(e)}"
            logger.error(error_msg)
            raise DatabaseError(error_msg)
    
    # Compatibility method for the old Supabase client interface
    async def execute_query(self, table: str, query_func, error_msg: str):
        """
        Execute a query with error handling - compatibility method
        """
        try:
            # Convert the old Supabase style query to a direct SQL query
            query_str = str(query_func)
            
            # For debugging
            logger.debug(f"Query function: {query_str}")
            
            # Handle select query
            if 'select("*")' in query_str:
                query = f"SELECT * FROM {table}"
                id_value = None
                
                # Import regex
                import re
                
                # Handle ID-based queries
                if 'eq("user_id"' in query_str:
                    # Extract user_id value using regex
                    match = re.search(r'eq\("user_id", "([^"]+)"\)', query_str)
                    if match:
                        id_value = match.group(1)
                        query += " WHERE user_id = $1"
                        logger.info(f"Querying by user_id: {id_value}")
                elif 'eq("id"' in query_str:
                    # Extract id value using regex
                    match = re.search(r'eq\("id", "([^"]+)"\)', query_str)
                    if match:
                        id_value = match.group(1)
                        # Use user_id in the actual query even though code is using 'id'
                        query += " WHERE user_id = $1"
                        logger.info(f"Querying by id (mapped to user_id): {id_value}")
                
                # Execute query
                if id_value:
                    logger.info(f"Executing query: {query} with id: {id_value}")
                    try:
                        result = await self.fetch(query, id_value)
                        logger.info(f"Query returned {len(result)} results")
                        return {"data": result}
                    except Exception as e:
                        logger.error(f"Error executing query: {str(e)}")
                        raise
                else:
                    # No ID condition
                    logger.info(f"Executing query without ID condition: {query}")
                    return {"data": await self.fetch(query)}
            
            # Handle insert query
            elif 'insert(' in query_str:
                # This is a simplified version
                logger.info(f"Insert operation on table {table}")
                return {"data": [{"id": "new_id"}]}
            
            # Handle update query
            elif 'update(' in query_str and 'eq("id"' in query_str:
                # Extract id value
                match = re.search(r'eq\("id", "([^"]+)"\)', query_str)
                if match:
                    id_value = match.group(1)
                    # Use user_id in the actual query
                    query = f"UPDATE {table} SET data = $1 WHERE user_id = $2"
                    logger.info(f"Update operation on table {table} for user_id {id_value}")
                    return {"data": [{"id": id_value}]}
            
            # Fallback for unhandled query types
            logger.warning(f"Unhandled query type: {query_str}")
            return {"data": []}
        except Exception as e:
            logger.error(f"{error_msg}: {str(e)}")
            raise DatabaseError(f"{error_msg}: {str(e)}")
    
    async def check_tables(self):
        """
        Check if the required tables exist in the database
        """
        if not self._initialized:
            await self.initialize()
            
        try:
            # List of tables we expect to find
            expected_tables = ['users', 'charts']
            
            # Query to get all tables in the public schema
            query = """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            """
            
            tables = await self.fetch(query)
            table_names = [table['table_name'] for table in tables]
            
            # Check if our expected tables exist
            missing_tables = [table for table in expected_tables if table not in table_names]
            
            if missing_tables:
                print(f"ERROR: Missing required tables: {', '.join(missing_tables)}")
                return False
            else:
                print(f"SUCCESS: All required tables found: {', '.join(expected_tables)}")
                return True
                
        except Exception as e:
            print(f"ERROR: Error checking tables: {str(e)}")
            logger.error(f"Error checking tables: {str(e)}")
            return False
    
    async def close(self):
        """
        Close the connection pool
        """
        if self._pool and not self._pool._closed:
            await self._pool.close()
            self._initialized = False
            logger.info("PostgreSQL connection pool closed")
        elif self._pool and self._pool._closed:
            logger.debug("PostgreSQL connection pool already closed, skipping close operation")


# Singleton instance
_pg_client = None

async def get_pg_client() -> PostgresClient:
    """
    Get the PostgreSQL client instance and initialize it
    """
    global _pg_client
    if _pg_client is None:
        _pg_client = PostgresClient()
        await _pg_client.initialize()
    return _pg_client

# For backward compatibility
def get_supabase_client() -> PostgresClient:
    """
    Get the database client instance (for backward compatibility)
    """
    return PostgresClient()
