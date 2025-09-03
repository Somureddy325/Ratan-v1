from .client import get_pg_client
from .base_service import BaseService
from .db_utils import handle_not_found, format_datetime_fields
from typing import Dict, Any, Optional

class UserService(BaseService):
    table_name = "users"

    async def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        client = await get_pg_client()
        record = await self.get_by_id(client, "user_id", user_id)
        handle_not_found(record, f"User {user_id} not found")
        # Format date/datetime fields as needed
        date_fields = ["date_of_birth", "created_at", "updated_at", "last_login"]
        record = format_datetime_fields(record, date_fields)
        # Optionally format time_of_birth if present
        if record.get('time_of_birth') and hasattr(record['time_of_birth'], 'strftime'):
            record['time_of_birth'] = record['time_of_birth'].strftime("%H:%M:%S")
        # Optionally convert numeric fields
        for field in ["latitude", "longitude", "timezone_offset"]:
            if record.get(field) is not None:
                record[field] = float(record[field])
        return record

    async def get_user_by_phone_number(self, phone_number: str) -> Optional[Dict[str, Any]]:
        """
        Get user by phone number and return user_id and all user details.
        
        Args:
            phone_number: User's phone number (e.g., "+919876543210")
            
        Returns:
            Dict containing user_id and all user details, or None if not found
        """
        client = await get_pg_client()
        
        query = f"SELECT * FROM public.{self.table_name} WHERE phone_number = $1"
        row = await client.fetchrow(query, phone_number)
        
        if not row:
            return None
            
        # Convert row to dict and format fields
        from .db_utils import row_to_dict
        record = row_to_dict(row)
        
        # Format date/datetime fields as needed
        date_fields = ["date_of_birth", "created_at", "updated_at", "last_login"]
        record = format_datetime_fields(record, date_fields)
        
        # Optionally format time_of_birth if present
        if record.get('time_of_birth') and hasattr(record['time_of_birth'], 'strftime'):
            record['time_of_birth'] = record['time_of_birth'].strftime("%H:%M:%S")
            
        # Optionally convert numeric fields
        for field in ["latitude", "longitude", "timezone_offset"]:
            if record.get(field) is not None:
                record[field] = float(record[field])
                
        return record

    async def create_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new user in the database.
        
        Args:
            user_data: Dictionary containing user details (user_id will be auto-generated)
            
        Required fields:
            - phone_number: User's phone number
            - full_name: User's full name  
            - gender: User's gender
            - date_of_birth: User's date of birth (YYYY-MM-DD)
            - time_of_birth: User's time of birth (HH:MM:SS)
            - place_of_birth: User's place of birth
            - birth_timezone: User's birth timezone
            - timezone_offset: Timezone offset in hours
            - user_role: User's role
            
        Returns:
            Dict containing the created user's details including the generated user_id
        """
        client = await get_pg_client()
        
        # Define required fields (NOT NULL without defaults)
        required_fields = [
            "phone_number", "full_name", "gender", "date_of_birth", 
            "time_of_birth", "place_of_birth", "birth_timezone", 
            "timezone_offset", "user_role", "created_at", "updated_at"
        ]
        
        # Define all possible fields (excluding user_id as it's auto-generated)
        allowed_fields = required_fields + [
            "email", "latitude", "longitude", "profile_picture_url",
            "preferred_language", "last_login", "account_status",
            "notification_preferences", "subscriptionType"
        ]
        
        # Check for required fields (except timestamps which we'll auto-generate)
        user_required_fields = [field for field in required_fields if field not in ["created_at", "updated_at"]]
        missing_fields = [field for field in user_required_fields if field not in user_data or user_data[field] is None]
        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")
        
        # Filter only provided fields
        filtered_data = {k: v for k, v in user_data.items() if k in allowed_fields and v is not None}
        
        # Add current timestamp for created_at and updated_at
        from datetime import datetime
        now = datetime.utcnow()
        filtered_data['created_at'] = now
        filtered_data['updated_at'] = now
        
        if not filtered_data:
            raise ValueError("No valid user data provided")
        
        # Convert date strings to proper date objects if needed
        from datetime import datetime, date, time
        if 'date_of_birth' in filtered_data and isinstance(filtered_data['date_of_birth'], str):
            filtered_data['date_of_birth'] = datetime.strptime(filtered_data['date_of_birth'], '%Y-%m-%d').date()
        
        if 'time_of_birth' in filtered_data and isinstance(filtered_data['time_of_birth'], str):
            filtered_data['time_of_birth'] = datetime.strptime(filtered_data['time_of_birth'], '%H:%M:%S').time()
        
        # Build dynamic INSERT query
        columns = list(filtered_data.keys())
        placeholders = [f"${i+1}" for i in range(len(columns))]
        values = list(filtered_data.values())
        
        # Quote column names to preserve case sensitivity
        quoted_columns = [f'"{col}"' for col in columns]
        
        query = f"""
            INSERT INTO public.{self.table_name} ({', '.join(quoted_columns)})
            VALUES ({', '.join(placeholders)})
            RETURNING *
        """
        
        row = await client.fetchrow(query, *values)
        
        if not row:
            raise Exception("Failed to create user")
        
        # Convert row to dict and format fields
        from .db_utils import row_to_dict
        record = row_to_dict(row)
        
        # Format date/datetime fields as needed
        date_fields = ["date_of_birth", "created_at", "updated_at", "last_login"]
        record = format_datetime_fields(record, date_fields)
        
        # Optionally format time_of_birth if present
        if record.get('time_of_birth') and hasattr(record['time_of_birth'], 'strftime'):
            record['time_of_birth'] = record['time_of_birth'].strftime("%H:%M:%S")
            
        # Optionally convert numeric fields
        for field in ["latitude", "longitude", "timezone_offset"]:
            if record.get(field) is not None:
                record[field] = float(record[field])
                
        return record
# Factory function for dependency injection
def get_user_service() -> UserService:
    """
    Factory function for UserService dependency injection.
    
    Returns:
        UserService: Instance of UserService for database operations
    """
    return UserService()
