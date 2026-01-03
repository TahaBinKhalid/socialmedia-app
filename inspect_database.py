# inspect_database.py
import sqlite3
import os

def inspect_database():
    db_path = 'backend/db.sqlite3'
    
    if not os.path.exists(db_path):
        print(f"Database not found at: {db_path}")
        # Try to find it
        for root, dirs, files in os.walk('.'):
            if 'db.sqlite3' in files:
                db_path = os.path.join(root, 'db.sqlite3')
                print(f"Found database at: {db_path}")
                break
    
    print(f"Connecting to: {db_path}")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = cursor.fetchall()
        
        print("\n=== ALL TABLES IN DATABASE ===")
        for table in tables:
            print(f"  - {table[0]}")
        
        # Look for post-related tables
        print("\n=== POST-RELATED TABLES ===")
        post_tables = [t for t in tables if 'post' in t[0].lower()]
        for table in post_tables:
            print(f"  - {table[0]}")
            
            # Show columns
            cursor.execute(f"PRAGMA table_info({table[0]})")
            columns = cursor.fetchall()
            print(f"    Columns: {[col[1] for col in columns]}")
            
            # Count rows
            cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
            count = cursor.fetchone()[0]
            print(f"    Row count: {count}")
        
        # Check for users table
        print("\n=== USER-RELATED TABLES ===")
        user_tables = [t for t in tables if 'user' in t[0].lower() or 'auth' in t[0].lower()]
        for table in user_tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
            count = cursor.fetchone()[0]
            print(f"  - {table[0]}: {count} rows")
        
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")

def find_post_table():
    """Find the actual post table name"""
    db_path = 'backend/db.sqlite3'
    
    if not os.path.exists(db_path):
        print("Database not found. Searching...")
        for root, dirs, files in os.walk('.'):
            if 'db.sqlite3' in files:
                db_path = os.path.join(root, 'db.sqlite3')
                print(f"Using database: {db_path}")
                break
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    tables = [t[0] for t in cursor.fetchall()]
    
    # Common Django table naming patterns
    possible_post_tables = [
        table for table in tables 
        if any(keyword in table.lower() for keyword in ['post', 'content', 'feed', 'status', 'message'])
    ]
    
    print("\n=== POSSIBLE POST TABLES ===")
    for table in possible_post_tables:
        print(f"\nTable: {table}")
        
        # Show structure
        try:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = cursor.fetchall()
            print("  Columns:")
            for col in columns:
                print(f"    - {col[1]} ({col[2]})")
            
            # Show sample data
            cursor.execute(f"SELECT * FROM {table} LIMIT 3")
            rows = cursor.fetchall()
            if rows:
                print(f"  Sample rows ({len(rows)}):")
                for row in rows[:3]:
                    print(f"    {row}")
        except:
            print("  Could not read table info")
    
    conn.close()
    
    return possible_post_tables

if __name__ == "__main__":
    print("=== DATABASE INSPECTION ===")
    inspect_database()
    print("\n" + "="*50 + "\n")
    find_post_table()