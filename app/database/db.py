import sqlite3
import asyncio
import aiosqlite
from typing import Dict, Any
from models.email_models import EmailVerificationResult
import logging

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self, db_path: str = "email_verifications.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the database with required tables and enable WAL mode."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL;")  # Enable WAL mode for better concurrency
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS email_verifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                is_valid_syntax BOOLEAN,
                is_valid_domain BOOLEAN,
                has_mx_record BOOLEAN,
                is_disposable BOOLEAN,
                verification_date TIMESTAMP,
                mx_details TEXT,
                UNIQUE(email, verification_date)
            )
        '''),
        #create another table for the mx details 
        c.execute('''
            CREATE TABLE IF NOT EXISTS mx_details (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                mx_server TEXT NOT NULL,
                ip_address TEXT NOT NULL,
                company_name TEXT,
                UNIQUE(email, mx_server)
            )
        '''),
        #create tab
        conn.commit()
        conn.close()

    async def save_verification(self, result: EmailVerificationResult):
        """Save email verification result to the database with retry logic."""
        max_retries = 5
        retry_delay = 0.1  # Initial delay in seconds

        for attempt in range(max_retries):
            try:
                async with aiosqlite.connect(self.db_path, timeout=5) as db:  # Add timeout to reduce lock issues
                    await db.execute('''
                        INSERT INTO email_verifications (email, is_valid_syntax, is_valid_domain, has_mx_record, is_disposable, verification_date, mx_details)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        result.email,
                        result.is_valid_syntax,
                        result.is_valid_domain,
                        result.has_mx_record,
                        result.is_disposable,
                        result.verification_date,
                        str(result.mx_details)
                    ))
                    await db.commit()
                return  # Exit if successful
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e):
                    logger.warning(f"Database is locked, retrying in {retry_delay} seconds (attempt {attempt + 1}/{max_retries})...")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    logger.error(f"Unexpected database error: {e}")
                    raise
            except Exception as e:
                logger.error(f"Unexpected error during save: {e}")
                raise
        logger.error("Max retries reached. Could not save verification result due to database lock.")
        raise sqlite3.OperationalError("Max retries reached. Database is locked.")

    async def get_verification_history(self, email: str) -> Dict[str, Any]:
        """Retrieve verification history for an email."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('SELECT * FROM email_verifications WHERE email = ?', (email,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
