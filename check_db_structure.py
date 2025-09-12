#!/usr/bin/env python3
"""
Script to check and fix database structure for auth_sessions table.
"""

import sys
import os
from sqlalchemy import text, inspect

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal, engine

def check_and_fix_db_structure():
    """Check and fix database structure."""
    
    try:
        with engine.connect() as connection:
            # Check if auth_sessions table exists and its structure
            inspector = inspect(engine)
            
            if 'auth_sessions' in inspector.get_table_names():
                columns = inspector.get_columns('auth_sessions')
                column_names = [col['name'] for col in columns]
                
                print(f"Current auth_sessions columns: {column_names}")
                
                if 'is_revoked' not in column_names:
                    print("Adding missing is_revoked column...")
                    connection.execute(text("ALTER TABLE auth_sessions ADD COLUMN is_revoked BOOLEAN DEFAULT 0;"))
                    connection.commit()
                    print("✅ is_revoked column added successfully!")
                else:
                    print("✅ is_revoked column already exists")
                
                if 'last_used_at' not in column_names:
                    print("Adding missing last_used_at column...")
                    connection.execute(text("ALTER TABLE auth_sessions ADD COLUMN last_used_at DATETIME;"))
                    connection.commit()
                    print("✅ last_used_at column added successfully!")
                else:
                    print("✅ last_used_at column already exists")
                    
            else:
                print("auth_sessions table does not exist, creating it...")
                # Run the fix_auth_tables script
                from fix_auth_tables import fix_auth_tables
                fix_auth_tables()
                
        print("✅ Database structure check completed!")
        
    except Exception as e:
        print(f"❌ Error checking database structure: {e}")
        raise

if __name__ == "__main__":
    check_and_fix_db_structure()
