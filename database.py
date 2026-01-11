import sqlite3
import os
from config import Config

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database with required tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create companies table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_code TEXT UNIQUE NOT NULL,
            company_name TEXT NOT NULL,
            api_endpoint TEXT NOT NULL,
            system_prompt TEXT DEFAULT 'You are a helpful assistant. Answer questions based on the provided document content only.',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create documents table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_type TEXT NOT NULL,
            extracted_text TEXT,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies (id) ON DELETE CASCADE
        )
    ''')
    
    # Create questionnaires table (for Excel Q&A)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questionnaires (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies (id) ON DELETE CASCADE
        )
    ''')
    
    # Create chat_logs table for analytics
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            user_question TEXT NOT NULL,
            bot_response TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies (id) ON DELETE CASCADE
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

def add_sample_data():
    """Add sample companies for testing"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    sample_companies = [
        ('CAMPUS_A', 'Alpha University', '/api/chat/CAMPUS_A', 'You are a helpful assistant for Alpha University. Answer questions about admissions, courses, and campus life based on the provided documents.'),
        ('CAMPUS_B', 'Beta College', '/api/chat/CAMPUS_B', 'You are a helpful assistant for Beta College. Answer questions about programs, facilities, and student services based on the provided documents.')
    ]
    
    for company in sample_companies:
        try:
            cursor.execute('''
                INSERT OR IGNORE INTO companies (company_code, company_name, api_endpoint, system_prompt)
                VALUES (?, ?, ?, ?)
            ''', company)
        except sqlite3.IntegrityError:
            pass
    
    conn.commit()
    conn.close()
    print("Sample data added successfully!")

if __name__ == '__main__':
    init_db()
    add_sample_data()
