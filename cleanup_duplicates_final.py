# cleanup_duplicates_final.py
import sqlite3
import hashlib
from datetime import datetime

def cleanup_duplicate_posts():
    """Clean up duplicate posts in posts_post table"""
    
    db_path = 'backend/db.sqlite3'
    
    print("=== DUPLICATE POST CLEANUP ===")
    print(f"Database: {db_path}")
    print(f"Table: posts_post")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Backup current table
    backup_name = f"posts_post_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    cursor.execute(f"CREATE TABLE {backup_name} AS SELECT * FROM posts_post")
    print(f"✓ Created backup: {backup_name}")
    
    # Count before cleanup
    cursor.execute("SELECT COUNT(*) FROM posts_post")
    total_before = cursor.fetchone()[0]
    print(f"✓ Total posts before cleanup: {total_before}")
    
    # ===== METHOD 1: Remove exact duplicates (same user, same content, within 5 seconds) =====
    print("\n--- METHOD 1: Removing exact duplicates ---")
    cursor.execute("""
        DELETE FROM posts_post 
        WHERE id IN (
            SELECT p2.id 
            FROM posts_post p1
            JOIN posts_post p2 ON 
                p1.user_id = p2.user_id AND 
                p1.content = p2.content AND 
                p1.image = p2.image AND
                ABS(strftime('%s', p1.created_at) - strftime('%s', p2.created_at)) < 5 AND
                p1.id < p2.id
        )
    """)
    method1_deleted = cursor.rowcount
    print(f"✓ Deleted {method1_deleted} exact duplicates")
    
    # ===== METHOD 2: Remove posts with same content by same user (keep earliest) =====
    print("\n--- METHOD 2: Removing content duplicates ---")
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
    method2_deleted = cursor.rowcount
    print(f"✓ Deleted {method2_deleted} content duplicates")
    
    # ===== METHOD 3: Remove posts with empty or very short content =====
    print("\n--- METHOD 3: Cleaning empty/short posts ---")
    cursor.execute("""
        DELETE FROM posts_post 
        WHERE content IS NULL OR TRIM(content) = '' OR LENGTH(TRIM(content)) < 2
    """)
    method3_deleted = cursor.rowcount
    print(f"✓ Deleted {method3_deleted} empty/short posts")
    
    # ===== METHOD 4: Remove duplicate images for same user =====
    print("\n--- METHOD 4: Removing duplicate images ---")
    cursor.execute("""
        DELETE FROM posts_post 
        WHERE id IN (
            SELECT p2.id 
            FROM posts_post p1
            JOIN posts_post p2 ON 
                p1.user_id = p2.user_id AND 
                p1.image = p2.image AND 
                p1.image != '' AND 
                p1.image IS NOT NULL AND
                p1.id < p2.id
        )
    """)
    method4_deleted = cursor.rowcount
    print(f"✓ Deleted {method4_deleted} duplicate image posts")
    
    # ===== Add missing columns for future duplicate prevention =====
    print("\n--- Adding duplicate prevention columns ---")
    
    # Check if columns exist
    cursor.execute("PRAGMA table_info(posts_post)")
    columns = [col[1] for col in cursor.fetchall()]
    
    # Add content_hash column
    if 'content_hash' not in columns:
        try:
            cursor.execute("ALTER TABLE posts_post ADD COLUMN content_hash TEXT")
            print("✓ Added content_hash column")
        except Exception as e:
            print(f"✗ Could not add content_hash: {e}")
    
    # Add request_id column with unique constraint
    if 'request_id' not in columns:
        try:
            cursor.execute("ALTER TABLE posts_post ADD COLUMN request_id TEXT")
            print("✓ Added request_id column")
        except Exception as e:
            print(f"✗ Could not add request_id: {e}")
    
    # Update content_hash for existing posts
    print("\n--- Calculating content hashes ---")
    cursor.execute("SELECT id, content FROM posts_post WHERE content IS NOT NULL AND content != ''")
    posts = cursor.fetchall()
    
    updated_count = 0
    for post_id, content in posts:
        if content:
            content_hash = hashlib.sha256(content.encode()).hexdigest()
            cursor.execute("UPDATE posts_post SET content_hash = ? WHERE id = ?", (content_hash, post_id))
            updated_count += 1
    
    print(f"✓ Updated content_hash for {updated_count} posts")
    
    # ===== Create indexes for better performance =====
    print("\n--- Creating indexes ---")
    
    try:
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_content ON posts_post(user_id, content_hash)")
        print("✓ Created index on user_id, content_hash")
    except Exception as e:
        print(f"✗ Could not create index: {e}")
    
    try:
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_request_id ON posts_post(request_id)")
        print("✓ Created index on request_id")
    except Exception as e:
        print(f"✗ Could not create index: {e}")
    
    # ===== Final statistics =====
    print("\n=== CLEANUP RESULTS ===")
    
    # Count after cleanup
    cursor.execute("SELECT COUNT(*) FROM posts_post")
    total_after = cursor.fetchone()[0]
    
    total_deleted = total_before - total_after
    print(f"Total posts before: {total_before}")
    print(f"Total posts after: {total_after}")
    print(f"Total deleted: {total_deleted}")
    print(f"Percentage reduced: {(total_deleted/total_before*100):.1f}%")
    
    # Show per-user statistics
    print("\n=== PER-USER STATISTICS ===")
    cursor.execute("""
        SELECT 
            u.username,
            COUNT(p.id) as post_count,
            MIN(p.created_at) as first_post,
            MAX(p.created_at) as last_post
        FROM posts_post p
        JOIN auth_user u ON p.user_id = u.id
        GROUP BY u.username
        ORDER BY post_count DESC
    """)
    
    users = cursor.fetchall()
    for username, count, first_post, last_post in users:
        print(f"{username}: {count} posts (First: {first_post[:19]}, Last: {last_post[:19]})")
    
    # Show remaining duplicates (if any)
    print("\n=== REMAINING POTENTIAL DUPLICATES ===")
    cursor.execute("""
        SELECT 
            u.username,
            p.content,
            COUNT(*) as duplicate_count,
            GROUP_CONCAT(p.id) as post_ids
        FROM posts_post p
        JOIN auth_user u ON p.user_id = u.id
        WHERE p.content IS NOT NULL AND p.content != ''
        GROUP BY u.username, p.content
        HAVING COUNT(*) > 1
        ORDER BY duplicate_count DESC
        LIMIT 10
    """)
    
    remaining_dups = cursor.fetchall()
    if remaining_dups:
        print(f"Found {len(remaining_dups)} sets of potential duplicates:")
        for username, content, count, post_ids in remaining_dups:
            print(f"  {username}: '{content[:50]}...' ({count} duplicates) - IDs: {post_ids}")
    else:
        print("✓ No remaining duplicates found!")
    
    # Commit changes
    conn.commit()
    conn.close()
    
    print(f"\n=== CLEANUP COMPLETE ===")
    print(f"Backup saved as: {backup_name}")
    print("To restore backup if needed:")
    print(f"  DROP TABLE posts_post;")
    print(f"  CREATE TABLE posts_post AS SELECT * FROM {backup_name};")
    
    return total_deleted

def add_database_triggers():
    """Add triggers to prevent future duplicates"""
    
    db_path = 'backend/db.sqlite3'
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n=== ADDING DATABASE TRIGGERS ===")
    
    # Trigger to prevent duplicate content for same user within 10 seconds
    try:
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS prevent_duplicate_posts
            BEFORE INSERT ON posts_post
            BEGIN
                SELECT RAISE(ABORT, 'Duplicate post detected: Similar content posted recently')
                WHERE EXISTS (
                    SELECT 1 FROM posts_post 
                    WHERE user_id = NEW.user_id 
                    AND content = NEW.content 
                    AND ABS(strftime('%s', created_at) - strftime('%s', NEW.created_at)) < 10
                );
            END;
        """)
        print("✓ Added trigger: prevent_duplicate_posts")
    except Exception as e:
        print(f"✗ Could not add trigger: {e}")
    
    # Trigger to auto-calculate content_hash
    try:
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS calculate_content_hash
            BEFORE INSERT ON posts_post
            BEGIN
                SET NEW.content_hash = CASE 
                    WHEN NEW.content IS NOT NULL AND NEW.content != '' 
                    THEN hex(sha256(NEW.content)) 
                    ELSE NULL 
                END;
            END;
        """)
        print("✓ Added trigger: calculate_content_hash")
    except Exception as e:
        print(f"✗ Could not add trigger: {e}")
    
    conn.commit()
    conn.close()
    print("✓ Triggers added successfully!")

def create_view_for_monitoring():
    """Create a view to monitor posts"""
    
    db_path = 'backend/db.sqlite3'
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n=== CREATING MONITORING VIEW ===")
    
    try:
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS vw_posts_dashboard AS
            SELECT 
                p.id,
                u.username,
                SUBSTR(p.content, 1, 50) as content_preview,
                p.created_at,
                p.content_hash,
                p.request_id,
                (SELECT COUNT(*) FROM posts_like l WHERE l.post_id = p.id) as like_count,
                (SELECT COUNT(*) FROM posts_comment c WHERE c.post_id = p.id) as comment_count
            FROM posts_post p
            JOIN auth_user u ON p.user_id = u.id
            ORDER BY p.created_at DESC;
        """)
        print("✓ Created view: vw_posts_dashboard")
        print("  Query: SELECT * FROM vw_posts_dashboard LIMIT 10;")
    except Exception as e:
        print(f"✗ Could not create view: {e}")
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    try:
        # Run cleanup
        deleted = cleanup_duplicate_posts()
        
        if deleted > 0:
            print("\nDo you want to add database triggers to prevent future duplicates? (y/n)")
            choice = input().strip().lower()
            
            if choice == 'y':
                add_database_triggers()
                create_view_for_monitoring()
        
        print("\n=== NEXT STEPS ===")
        print("1. Restart your Django server")
        print("2. Clear browser cache (Ctrl+Shift+R)")
        print("3. Test posting functionality")
        print("4. Check console for any remaining errors")
        
    except Exception as e:
        print(f"\n✗ Error during cleanup: {e}")
        import traceback
        traceback.print_exc()