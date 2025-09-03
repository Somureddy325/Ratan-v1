from typing import Optional
from .db_utils import row_to_dict

class BaseService:
    table_name = None  # Set in subclass

    async def get_by_id(self, client, id_field, id_value):
        query = f"SELECT * FROM public.{self.table_name} WHERE {id_field} = $1"
        row = await client.fetchrow(query, id_value)
        return row_to_dict(row)

    async def get_latest_by_user(self, client, user_id):
        query = f"""
            SELECT * FROM public.{self.table_name}
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """
        row = await client.fetchrow(query, user_id)
        return row_to_dict(row)


    async def get_latest_by_fields(self, client, field1, value1, field2, value2):
        query = f"""
            SELECT * FROM public.{self.table_name}
            WHERE {field1} = $1 AND {field2} = $2
            ORDER BY created_at DESC
            LIMIT 1
        """
        row = await client.fetchrow(query, value1, value2)
        return row_to_dict(row)

    async def get_latest_by_field_values(self, client, user_field, user_value, code_field, code_values):
        """
        Fetch the latest record for each code_field value for a given user_field=user_value.
        Returns a dict mapping code_field value to row dict (or None if missing).
        """
        query = f"""
            SELECT DISTINCT ON ({code_field}) * FROM public.{self.table_name}
            WHERE {user_field} = $1 AND {code_field} = ANY($2)
            ORDER BY {code_field}, created_at DESC
        """
        rows = await client.fetch(query, user_value, code_values)
        found = {row[code_field]: row_to_dict(row) for row in rows}
        # Ensure all requested codes are present
        return {code: found.get(code) for code in code_values}

    async def get_latest_by_field_value(
        self, client, user_field: str, user_value: str,
        code_field: str, code_value: str
    ) -> Optional[dict]:
        """
        Fetch the latest record for a single code_field value for a given user_field=user_value.
        Returns a single row dict or None if not found.
        """
        query = f"""
            SELECT * FROM public.{self.table_name}
            WHERE {user_field} = $1 AND {code_field} = $2
            ORDER BY created_at DESC
            LIMIT 1
        """
        rows = await client.fetch(query, user_value, code_value)

        if not rows:
            return None

        return row_to_dict(rows[0])


