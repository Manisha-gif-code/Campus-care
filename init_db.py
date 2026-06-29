import sqlite3
import hashlib
from datetime import datetime

def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def init_database():
    """Initialize the database with tables and sample data"""
    
    # Connect to database (creates if not exists)
    conn = sqlite3.connect('campuscare.db')
    cursor = conn.cursor()
    
    # ============================================
    # 1. DROP EXISTING TABLES IF THEY EXIST
    # ============================================
    
    cursor.execute('DROP TABLE IF EXISTS deletion_requests')
    cursor.execute('DROP TABLE IF EXISTS issues')
    cursor.execute('DROP TABLE IF EXISTS users')
    
    # ============================================
    # 2. CREATE TABLES WITH CORRECT SCHEMA
    # ============================================
    
    # Users table with category column
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            category TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Issues table
    cursor.execute('''
        CREATE TABLE issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            location TEXT NOT NULL,
            description TEXT NOT NULL,
            photo TEXT,
            status TEXT DEFAULT 'Pending',
            votes INTEGER DEFAULT 0,
            voters TEXT DEFAULT '',
            user_id INTEGER NOT NULL,
            user_email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # Deletion requests table
    cursor.execute('''
        CREATE TABLE deletion_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_id INTEGER NOT NULL,
            admin_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (issue_id) REFERENCES issues (id) ON DELETE CASCADE,
            FOREIGN KEY (admin_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # ============================================
    # 3. INSERT BUILT-IN ADMIN ACCOUNTS
    # ============================================
    
    # Super Admin
    cursor.execute('''
        INSERT INTO users (name, email, password, role, category)
        VALUES (?, ?, ?, ?, ?)
    ''', ('Super Admin', 'admin@super.com', hash_password('admin123'), 'superadmin', None))
    
    # Category Admins
    admins = [
        ('Electrical Admin', 'admin@electrical.com', 'Electrical'),
        ('Plumbing Admin', 'admin@plumbing.com', 'Plumbing'),
        ('Cleanliness Admin', 'admin@clean.com', 'Cleanliness'),
        ('Furniture Admin', 'admin@furniture.com', 'Furniture')
    ]
    
    for name, email, category in admins:
        cursor.execute('''
            INSERT INTO users (name, email, password, role, category)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, email, hash_password('admin123'), 'admin', category))
    
    # ============================================
    # 4. INSERT SAMPLE STUDENT
    # ============================================
    
    cursor.execute('''
        INSERT INTO users (name, email, password, role, category)
        VALUES (?, ?, ?, ?, ?)
    ''', ('John Student', 'student@uni.edu', hash_password('password123'), 'student', None))
    
    # ============================================
    # 5. GET USER IDs FOR SAMPLE ISSUES
    # ============================================
    
    student = cursor.execute('SELECT id FROM users WHERE email = ?', ('student@uni.edu',)).fetchone()
    admin_electrical = cursor.execute('SELECT id FROM users WHERE email = ?', ('admin@electrical.com',)).fetchone()
    admin_plumbing = cursor.execute('SELECT id FROM users WHERE email = ?', ('admin@plumbing.com',)).fetchone()
    admin_clean = cursor.execute('SELECT id FROM users WHERE email = ?', ('admin@clean.com',)).fetchone()
    admin_furniture = cursor.execute('SELECT id FROM users WHERE email = ?', ('admin@furniture.com',)).fetchone()
    
    # ============================================
    # 6. INSERT SAMPLE ISSUES
    # ============================================
    
    if student:
        now = datetime.now().isoformat()
        
        # Electrical issues
        cursor.execute('''
            INSERT INTO issues (category, location, description, status, user_id, user_email, votes, voters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Electrical', 'Room 201, 2nd Floor', 'Flickering lights in classroom, students unable to see properly', 
              'Pending', student[0], 'student@uni.edu', 3, '1,2,3', now))
        
        cursor.execute('''
            INSERT INTO issues (category, location, description, status, user_id, user_email, votes, voters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Electrical', 'Library - Section B', 'Power outlet not working near study area', 
              'In Progress', student[0], 'student@uni.edu', 1, '1', now))
        
        # Plumbing issues
        cursor.execute('''
            INSERT INTO issues (category, location, description, status, user_id, user_email, votes, voters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Plumbing', 'Floor 2 Men\'s Washroom', 'Leaking pipe under sink, water dripping continuously', 
              'Pending', student[0], 'student@uni.edu', 2, '2,3', now))
        
        cursor.execute('''
            INSERT INTO issues (category, location, description, status, user_id, user_email, votes, voters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Plumbing', 'Ground Floor - Water Fountain', 'Water fountain not dispensing water', 
              'Resolved', student[0], 'student@uni.edu', 0, '', now))
        
        # Cleanliness issues
        cursor.execute('''
            INSERT INTO issues (category, location, description, status, user_id, user_email, votes, voters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Cleanliness', 'Cafeteria - Main Hall', 'Trash overflowing near the entrance, bad smell', 
              'Pending', student[0], 'student@uni.edu', 1, '1', now))
        
        cursor.execute('''
            INSERT INTO issues (category, location, description, status, user_id, user_email, votes, voters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Cleanliness', 'Block A - Staircase', 'Spilled food on stairs, needs cleaning', 
              'In Progress', student[0], 'student@uni.edu', 0, '', now))
        
        # Furniture issues
        cursor.execute('''
            INSERT INTO issues (category, location, description, status, user_id, user_email, votes, voters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Furniture', 'Room 305', 'Broken chair in classroom, unsafe for students', 
              'Pending', student[0], 'student@uni.edu', 2, '2,3', now))
        
        cursor.execute('''
            INSERT INTO issues (category, location, description, status, user_id, user_email, votes, voters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Furniture', 'Library - Reading Area', 'Table leg broken, table wobbles', 
              'Pending', student[0], 'student@uni.edu', 0, '', now))
    
    # ============================================
    # 7. INSERT SAMPLE DELETION REQUESTS
    # ============================================
    
    if admin_electrical:
        # Get an electrical issue to request deletion
        issue = cursor.execute('SELECT id FROM issues WHERE category = ? LIMIT 1', ('Electrical',)).fetchone()
        if issue:
            cursor.execute('''
                INSERT INTO deletion_requests (issue_id, admin_id, reason, status, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (issue[0], admin_electrical[0], 'Duplicate report - already being handled', 
                  'Pending', datetime.now().isoformat()))
    
    if admin_plumbing:
        # Get a plumbing issue to request deletion
        issue = cursor.execute('SELECT id FROM issues WHERE category = ? LIMIT 1', ('Plumbing',)).fetchone()
        if issue:
            cursor.execute('''
                INSERT INTO deletion_requests (issue_id, admin_id, reason, status, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (issue[0], admin_plumbing[0], 'Resolved already, no longer needed', 
                  'Pending', datetime.now().isoformat()))
    
    # ============================================
    # 8. COMMIT CHANGES AND CLOSE
    # ============================================
    
    conn.commit()
    conn.close()
    
    # ============================================
    # 9. PRINT SUMMARY
    # ============================================
    
    print("=" * 60)
    print("✅ DATABASE INITIALIZED SUCCESSFULLY!")
    print("=" * 60)
    print("\n📋 BUILT-IN ADMIN ACCOUNTS:")
    print("   👑 Super Admin: admin@super.com / admin123")
    print("   ⚡ Electrical Admin: admin@electrical.com / admin123")
    print("   🔧 Plumbing Admin: admin@plumbing.com / admin123")
    print("   🧹 Cleanliness Admin: admin@clean.com / admin123")
    print("   🪑 Furniture Admin: admin@furniture.com / admin123")
    
   
    
    
    
    print("\n" + "=" * 60)
    print("✨ Database is ready! Run 'python app.py' to start the server.")
    print("=" * 60)

if __name__ == '__main__':
    init_database()