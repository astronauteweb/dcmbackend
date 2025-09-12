#!/usr/bin/env python3
"""
Script to fix authentication tables by dropping and recreating them with correct structure.
"""

import sys
import os
from sqlalchemy import text

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal, engine

def fix_auth_tables():
    """Drop and recreate authentication tables with correct structure."""
    
    # Drop existing tables
    drop_tables_sql = [
        "DROP TABLE IF EXISTS audit_logs;",
        "DROP TABLE IF EXISTS auth_sessions;",
        "DROP TABLE IF EXISTS practitioner_users;"
    ]
    
    # Create tables with correct structure
    create_practitioner_users_sql = """
    CREATE TABLE practitioner_users (
        id INTEGER NOT NULL PRIMARY KEY,
        practitioner_id INTEGER NOT NULL,
        email VARCHAR NOT NULL UNIQUE,
        password_hash VARCHAR NOT NULL,
        is_active BOOLEAN DEFAULT 1,
        last_login DATETIME,
        failed_login_attempts INTEGER DEFAULT 0,
        locked_until DATETIME,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(practitioner_id) REFERENCES practitioners (id)
    );
    """
    
    create_auth_sessions_sql = """
    CREATE TABLE auth_sessions (
        id INTEGER NOT NULL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        token_hash VARCHAR NOT NULL UNIQUE,
        refresh_token_hash VARCHAR NOT NULL UNIQUE,
        expires_at DATETIME NOT NULL,
        refresh_expires_at DATETIME NOT NULL,
        is_active BOOLEAN DEFAULT 1,
        is_revoked BOOLEAN DEFAULT 0,
        ip_address VARCHAR,
        user_agent TEXT,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        last_used_at DATETIME,
        FOREIGN KEY(user_id) REFERENCES practitioner_users (id)
    );
    """
    
    create_audit_logs_sql = """
    CREATE TABLE audit_logs (
        id INTEGER NOT NULL PRIMARY KEY,
        user_id INTEGER,
        action VARCHAR NOT NULL,
        resource_type VARCHAR,
        resource_id INTEGER,
        details TEXT,
        ip_address VARCHAR,
        user_agent TEXT,
        success BOOLEAN NOT NULL,
        error_message TEXT,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES practitioner_users (id)
    );
    """
    
    # Create indexes
    create_indexes_sql = [
        "CREATE INDEX IF NOT EXISTS ix_practitioner_users_email ON practitioner_users (email);",
        "CREATE INDEX IF NOT EXISTS ix_practitioner_users_practitioner_id ON practitioner_users (practitioner_id);",
        "CREATE INDEX IF NOT EXISTS ix_auth_sessions_user_id ON auth_sessions (user_id);",
        "CREATE INDEX IF NOT EXISTS ix_auth_sessions_token_hash ON auth_sessions (token_hash);",
        "CREATE INDEX IF NOT EXISTS ix_audit_logs_user_id ON audit_logs (user_id);",
        "CREATE INDEX IF NOT EXISTS ix_audit_logs_action ON audit_logs (action);",
        "CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON audit_logs (created_at);"
    ]
    
    try:
        with engine.connect() as connection:
            # Drop existing tables
            print("Dropping existing authentication tables...")
            for drop_sql in drop_tables_sql:
                connection.execute(text(drop_sql))
            
            # Create tables with correct structure
            print("Creating practitioner_users table...")
            connection.execute(text(create_practitioner_users_sql))
            
            print("Creating auth_sessions table...")
            connection.execute(text(create_auth_sessions_sql))
            
            print("Creating audit_logs table...")
            connection.execute(text(create_audit_logs_sql))
            
            # Create indexes
            print("Creating indexes...")
            for index_sql in create_indexes_sql:
                connection.execute(text(index_sql))
            
            connection.commit()
            
        print("✅ Authentication tables fixed successfully!")
        
    except Exception as e:
        print(f"❌ Error fixing authentication tables: {e}")
        raise

if __name__ == "__main__":
    fix_auth_tables()
