from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import sqlite3
import hashlib
import os
import base64
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'campuscare_secret_key_2026'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ============================================
# DATABASE HELPER
# ============================================
def get_db():
    conn = sqlite3.connect('campuscare.db')
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

# ============================================
# DECORATORS
# ============================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if session.get('role') != role:
                flash('Access denied. You do not have permission to view this page.', 'error')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.route('/')
def index():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'student':
            return redirect(url_for('student_home'))
        elif role == 'admin':
            return redirect(url_for('admin_dashboard', category=session.get('category')))
        elif role == 'superadmin':
            return redirect(url_for('super_dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        if not email or not password:
            flash('Please enter both email and password', 'error')
            return render_template('login.html')
        
        # Hash the password for comparison
        hashed_password = hash_password(password)
        
        db = get_db()
        user = db.execute(
            'SELECT * FROM users WHERE email = ? AND password = ?', 
            (email, hashed_password)
        ).fetchone()
        db.close()
        
        if user:
            # Store user info in session
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['email'] = user['email']
            session['role'] = user['role']
            
            # Only store category if it exists (for admins)
            if user['category']:
                session['category'] = user['category']
            else:
                session['category'] = None
            
            flash(f'Welcome back, {user["name"]}!', 'success')
            
            # Redirect based on role
            if user['role'] == 'student':
                return redirect(url_for('student_home'))
            elif user['role'] == 'admin':
                return redirect(url_for('admin_dashboard', category=user['category']))
            elif user['role'] == 'superadmin':
                return redirect(url_for('super_dashboard'))
        else:
            flash('Invalid email or password. Please try again.', 'error')
            return render_template('login.html')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        if not name or not email or not password:
            flash('All fields are required', 'error')
            return render_template('register.html')
        
        if len(password) < 4:
            flash('Password must be at least 4 characters long', 'error')
            return render_template('register.html')
        
        hashed_password = hash_password(password)
        
        db = get_db()
        # Check if email already exists
        existing = db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        if existing:
            flash('Email already registered. Please login or use a different email.', 'error')
            db.close()
            return render_template('register.html')
        
        try:
            db.execute(
                'INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)',
                (name, email, hashed_password, 'student')
            )
            db.commit()
            flash('Registration successful! Please login.', 'success')
            db.close()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already registered.', 'error')
            db.close()
            return render_template('register.html')
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# ============================================
# FIX MY ISSUES ROUTE
# ============================================

@app.route('/fix_my_issues')
@login_required
@role_required('student')
def fix_my_issues():
    db = get_db()
    
    # Get current user info
    current_user_id = session['user_id']
    current_email = session['email']
    
    # Update all issues with your email to have your user_id
    db.execute(
        'UPDATE issues SET user_id = ? WHERE user_email = ?',
        (current_user_id, current_email)
    )
    db.commit()
    
    # Get count of updated issues
    updated = db.execute('SELECT changes()').fetchone()[0]
    db.close()
    
    flash(f'✅ Fixed {updated} issue(s)! You can now delete them.', 'success')
    return redirect(url_for('student_home'))

# ============================================
# STUDENT ROUTES
# ============================================

@app.route('/student')
@login_required
@role_required('student')
def student_home():
    db = get_db()
    # Get ALL issues (not just user's own)
    issues = db.execute(
        'SELECT * FROM issues ORDER BY created_at DESC'
    ).fetchall()
    db.close()
    
    # Convert issues to list of dicts for template
    issues_list = []
    for issue in issues:
        issues_list.append(dict(issue))
    
    # Pass user data as a dictionary
    user_data = {
        'id': session.get('user_id'),
        'name': session.get('name'),
        'email': session.get('email'),
        'role': session.get('role'),
        'category': session.get('category')
    }
    
    return render_template('track.html', issues=issues_list, user=user_data)

@app.route('/report', methods=['GET', 'POST'])
@login_required
@role_required('student')
def report_issue():
    if request.method == 'POST':
        category = request.form.get('category', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip()
        
        if not category or not location or not description:
            flash('All fields are required', 'error')
            return render_template('report.html')
        
        # Handle camera photo (base64 data)
        photo = None
        camera_photo = request.form.get('camera_photo', '')
        
        if camera_photo and camera_photo.startswith('data:image'):
            try:
                # Remove the data URL prefix
                image_data = camera_photo.split(',')[1]
                # Decode base64
                image_bytes = base64.b64decode(image_data)
                # Generate filename
                filename = f"camera_{datetime.now().timestamp()}.jpg"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                # Save the image
                with open(filepath, 'wb') as f:
                    f.write(image_bytes)
                photo = filename
            except Exception as e:
                print(f"Error saving camera photo: {e}")
                flash('Error saving photo. Please try again.', 'error')
                return render_template('report.html')
        else:
            flash('Please take a photo of the issue.', 'error')
            return render_template('report.html')
        
        db = get_db()
        db.execute('''INSERT INTO issues 
                     (category, location, description, photo, status, user_id, user_email, created_at)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (category, location, description, photo, 'Pending', 
                   session['user_id'], session['email'], datetime.now().isoformat()))
        db.commit()
        db.close()
        
        flash('Issue reported successfully!', 'success')
        return redirect(url_for('student_home'))
    
    return render_template('report.html')

@app.route('/vote/<int:issue_id>', methods=['POST'])
@login_required
def vote_issue(issue_id):
    try:
        db = get_db()
        issue = db.execute('SELECT * FROM issues WHERE id = ?', (issue_id,)).fetchone()
        if not issue:
            db.close()
            return jsonify({'error': 'Issue not found'}), 404
        
        # Check if user already voted
        voters = issue['voters'] or ''
        voter_list = voters.split(',') if voters else []
        user_id_str = str(session['user_id'])
        
        if user_id_str in voter_list:
            # Remove vote (undo)
            voter_list.remove(user_id_str)
            new_votes = max(0, issue['votes'] - 1)
            voted = False
        else:
            # Add vote
            voter_list.append(user_id_str)
            new_votes = issue['votes'] + 1
            voted = True
        
        db.execute(
            'UPDATE issues SET votes = ?, voters = ? WHERE id = ?',
            (new_votes, ','.join(voter_list), issue_id)
        )
        db.commit()
        db.close()
        
        return jsonify({'votes': new_votes, 'voted': voted})
    except Exception as e:
        print(f"Error voting: {e}")
        return jsonify({'error': 'Failed to vote'}), 500

@app.route('/delete_issue/<int:issue_id>', methods=['POST'])
@login_required
@role_required('student')
def delete_issue(issue_id):
    try:
        db = get_db()
        # Check if the issue exists and belongs to the current user
        issue = db.execute(
            'SELECT * FROM issues WHERE id = ? AND user_id = ?', 
            (issue_id, session['user_id'])
        ).fetchone()
        
        if issue:
            # Delete the issue
            db.execute('DELETE FROM issues WHERE id = ?', (issue_id,))
            db.commit()
            db.close()
            return jsonify({
                'success': True, 
                'message': 'Issue deleted successfully'
            })
        else:
            db.close()
            return jsonify({
                'success': False, 
                'error': 'Issue not found or you are not authorized to delete it'
            }), 403
            
    except Exception as e:
        print(f"Error deleting issue: {e}")
        return jsonify({
            'success': False, 
            'error': 'An error occurred while deleting the issue'
        }), 500

# ============================================
# ADMIN ROUTES
# ============================================

@app.route('/admin/<category>')
@login_required
@role_required('admin')
def admin_dashboard(category):
    if session.get('category') != category:
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    
    db = get_db()
    issues = db.execute(
        'SELECT * FROM issues WHERE category = ? ORDER BY created_at DESC', 
        (category,)
    ).fetchall()
    db.close()
    
    # Convert issues to list of dicts
    issues_list = []
    for issue in issues:
        issues_list.append(dict(issue))
    
    # Pass user data as a dictionary
    user_data = {
        'id': session.get('user_id'),
        'name': session.get('name'),
        'email': session.get('email'),
        'role': session.get('role'),
        'category': session.get('category')
    }
    
    # Map category to template
    template_map = {
        'Electrical': 'electrical.html',
        'Plumbing': 'plumbing.html',
        'Cleanliness': 'clean.html',
        'Furniture': 'furniture.html'
    }
    
    template = template_map.get(category, 'electrical.html')
    return render_template(template, issues=issues_list, category=category, user=user_data)

@app.route('/update_status/<int:issue_id>', methods=['POST'])
@login_required
@role_required('admin')
def update_status(issue_id):
    status = request.form.get('status', '').strip()
    if status not in ['Pending', 'In Progress', 'Resolved']:
        flash('Invalid status', 'error')
        return redirect(url_for('admin_dashboard', category=session.get('category')))
    
    db = get_db()
    issue = db.execute('SELECT * FROM issues WHERE id = ?', (issue_id,)).fetchone()
    if issue and issue['category'] == session.get('category'):
        db.execute('UPDATE issues SET status = ? WHERE id = ?', (status, issue_id))
        db.commit()
        flash('Status updated successfully!', 'success')
    else:
        flash('Unauthorized or issue not found', 'error')
    db.close()
    return redirect(url_for('admin_dashboard', category=session.get('category')))

@app.route('/request_deletion/<int:issue_id>', methods=['POST'])
@login_required
@role_required('admin')
def request_deletion(issue_id):
    reason = request.form.get('reason', '').strip()
    if not reason:
        flash('Please provide a reason for deletion', 'error')
        return redirect(url_for('admin_dashboard', category=session.get('category')))
    
    db = get_db()
    issue = db.execute('SELECT * FROM issues WHERE id = ?', (issue_id,)).fetchone()
    if issue and issue['category'] == session.get('category'):
        db.execute('''INSERT INTO deletion_requests 
                     (issue_id, admin_id, reason, status, created_at)
                     VALUES (?, ?, ?, ?, ?)''',
                  (issue_id, session['user_id'], reason, 'Pending', datetime.now().isoformat()))
        db.commit()
        flash('Deletion request sent to Super Admin', 'success')
    else:
        flash('Unauthorized or issue not found', 'error')
    db.close()
    return redirect(url_for('admin_dashboard', category=session.get('category')))

# ============================================
# SUPER ADMIN ROUTES
# ============================================

@app.route('/super')
@login_required
@role_required('superadmin')
def super_dashboard():
    db = get_db()
    
    # Get all issues
    all_issues = db.execute('SELECT * FROM issues').fetchall()
    
    # Get deletion requests with admin info
    requests = db.execute('''SELECT dr.*, i.category, i.location, i.description, u.name as admin_name
                            FROM deletion_requests dr
                            JOIN issues i ON dr.issue_id = i.id
                            JOIN users u ON dr.admin_id = u.id
                            WHERE dr.status = 'Pending'
                            ORDER BY dr.created_at DESC''').fetchall()
    
    # Overall stats
    total_issues = len(all_issues)
    resolved_issues = len([i for i in all_issues if i['status'] == 'Resolved'])
    
    # Issues per admin category with detailed stats
    categories = ['Electrical', 'Plumbing', 'Cleanliness', 'Furniture']
    admin_stats = {}
    for cat in categories:
        cat_issues = [i for i in all_issues if i['category'] == cat]
        resolved_cat = len([i for i in cat_issues if i['status'] == 'Resolved'])
        pending_cat = len([i for i in cat_issues if i['status'] == 'Pending'])
        in_progress_cat = len([i for i in cat_issues if i['status'] == 'In Progress'])
        admin_stats[cat] = {
            'total': len(cat_issues), 
            'resolved': resolved_cat,
            'pending': pending_cat,
            'in_progress': in_progress_cat
        }
    
    db.close()
    
    # Pass user data as a dictionary
    user_data = {
        'id': session.get('user_id'),
        'name': session.get('name'),
        'email': session.get('email'),
        'role': session.get('role'),
        'category': session.get('category')
    }
    
    return render_template('super.html', 
                         requests=requests,
                         stats=admin_stats,
                         total_issues=total_issues,
                         resolved_issues=resolved_issues,
                         user=user_data)

@app.route('/approve_deletion/<int:request_id>', methods=['POST'])
@login_required
@role_required('superadmin')
def approve_deletion(request_id):
    try:
        db = get_db()
        req = db.execute('SELECT * FROM deletion_requests WHERE id = ?', (request_id,)).fetchone()
        if req:
            # Delete the issue
            db.execute('DELETE FROM issues WHERE id = ?', (req['issue_id'],))
            # Update request status
            db.execute('UPDATE deletion_requests SET status = ? WHERE id = ?', 
                      ('Approved', request_id))
            db.commit()
            flash('✅ Deletion approved and issue removed successfully!', 'success')
        else:
            flash('❌ Request not found', 'error')
        db.close()
    except Exception as e:
        print(f"Error approving deletion: {e}")
        flash('An error occurred', 'error')
    return redirect(url_for('super_dashboard'))

@app.route('/reject_deletion/<int:request_id>', methods=['POST'])
@login_required
@role_required('superadmin')
def reject_deletion(request_id):
    try:
        db = get_db()
        db.execute('UPDATE deletion_requests SET status = ? WHERE id = ?', 
                  ('Rejected', request_id))
        db.commit()
        db.close()
        flash('❌ Deletion request rejected', 'info')
    except Exception as e:
        print(f"Error rejecting deletion: {e}")
        flash('An error occurred', 'error')
    return redirect(url_for('super_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)