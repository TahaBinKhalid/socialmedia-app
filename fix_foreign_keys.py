# fix_foreign_keys.py
import sqlite3
from datetime import datetime

def fix_foreign_key_constraints():
    """Fix foreign key constraints by removing orphaned records"""
    
    db_path = 'backend/db.sqlite3'
    
    print("=== FIXING FOREIGN KEY CONSTRAINTS ===")
    print(f"Database: {db_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # ===== 1. Find and fix orphaned comments =====
    print("\n--- Fixing orphaned comments ---")
    
    # Find comments that reference non-existent posts
    cursor.execute("""
        SELECT c.id, c.post_id 
        FROM posts_comment c
        LEFT JOIN posts_post p ON c.post_id = p.id
        WHERE p.id IS NULL
    """)
    orphaned_comments = cursor.fetchall()
    
    print(f"Found {len(orphaned_comments)} orphaned comments")
    
    if orphaned_comments:
        # Delete orphaned comments
        cursor.execute("""
            DELETE FROM posts_comment 
            WHERE id IN (
                SELECT c.id 
                FROM posts_comment c
                LEFT JOIN posts_post p ON c.post_id = p.id
                WHERE p.id IS NULL
            )
        """)
        print(f"Deleted {cursor.rowcount} orphaned comments")
    
    # ===== 2. Find and fix orphaned likes =====
    print("\n--- Fixing orphaned likes ---")
    
    cursor.execute("""
        SELECT l.id, l.post_id 
        FROM posts_like l
        LEFT JOIN posts_post p ON l.post_id = p.id
        WHERE p.id IS NULL
    """)
    orphaned_likes = cursor.fetchall()
    
    print(f"Found {len(orphaned_likes)} orphaned likes")
    
    if orphaned_likes:
        # Delete orphaned likes
        cursor.execute("""
            DELETE FROM posts_like 
            WHERE id IN (
                SELECT l.id 
                FROM posts_like l
                LEFT JOIN posts_post p ON l.post_id = p.id
                WHERE p.id IS NULL
            )
        """)
        print(f"Deleted {cursor.rowcount} orphaned likes")
    
    # ===== 3. Remove duplicate posts (keep earliest) =====
    print("\n--- Removing duplicate posts ---")
    
    # Count before
    cursor.execute("SELECT COUNT(*) FROM posts_post")
    before_count = cursor.fetchone()[0]
    print(f"Posts before: {before_count}")
    
    # Create backup
    backup_name = f"posts_post_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    cursor.execute(f"CREATE TABLE {backup_name} AS SELECT * FROM posts_post")
    print(f"Created backup: {backup_name}")
    
    # Remove duplicates (keep the one with smallest ID = earliest)
    cursor.execute("""
        DELETE FROM posts_post 
        WHERE id IN (
            SELECT p2.id 
            FROM posts_post p1
            JOIN posts_post p2 ON 
                p1.user_id = p2.user_id AND 
                p1.content = p2.content AND 
                p1.id < p2.id
        )
    """)
    deleted_duplicates = cursor.rowcount
    print(f"Deleted {deleted_duplicates} duplicate posts")
    
    # Count after
    cursor.execute("SELECT COUNT(*) FROM posts_post")
    after_count = cursor.fetchone()[0]
    print(f"Posts after: {after_count}")
    print(f"Removed {before_count - after_count} posts total")
    
    # ===== 4. Show remaining posts =====
    print("\n--- Remaining posts ---")
    cursor.execute("""
        SELECT 
            p.id,
            u.username,
            SUBSTR(p.content, 1, 30) as preview,
            p.created_at
        FROM posts_post p
        JOIN auth_user u ON p.user_id = u.id
        ORDER BY p.created_at DESC
        LIMIT 10
    """)
    
    posts = cursor.fetchall()
    print("Recent posts:")
    for post_id, username, preview, created_at in posts:
        print(f"  {post_id}: {username} - '{preview}...' ({created_at[:19]})")
    
    # ===== 5. Show comments and likes counts =====
    print("\n--- Statistics ---")
    
    cursor.execute("SELECT COUNT(*) FROM posts_comment")
    comment_count = cursor.fetchone()[0]
    print(f"Total comments: {comment_count}")
    
    cursor.execute("SELECT COUNT(*) FROM posts_like")
    like_count = cursor.fetchone()[0]
    print(f"Total likes: {like_count}")
    
    # ===== 6. Add missing columns manually =====
    print("\n--- Adding missing columns ---")
    
    # Check if columns exist
    cursor.execute("PRAGMA table_info(posts_post)")
    columns = [col[1] for col in cursor.fetchall()]
    
    # Add content_hash if missing (note the typo 'ontent_hash' in your migration)
    if 'content_hash' not in columns and 'ontent_hash' not in columns:
        try:
            cursor.execute("ALTER TABLE posts_post ADD COLUMN content_hash TEXT")
            print("✓ Added content_hash column")
        except Exception as e:
            print(f"✗ Could not add content_hash: {e}")
    
    # Add request_id if missing
    if 'request_id' not in columns:
        try:
            cursor.execute("ALTER TABLE posts_post ADD COLUMN request_id TEXT")
            print("✓ Added request_id column")
        except Exception as e:
            print(f"✗ Could not add request_id: {e}")
    
    conn.commit()
    conn.close()
    
    print(f"\n=== FIX COMPLETE ===")
    print(f"Backup: {backup_name}")
    print("\nNow you can run migrations again.")

if __name__ == "__main__":
    fix_foreign_key_constraints()