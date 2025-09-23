from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'debug_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///debug_login.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db = SQLAlchemy(app)

# Simple User model for testing
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

@app.route('/')
def index():
    return '''
    <h1>Login Debug App</h1>
    <a href="/register">Register</a> | 
    <a href="/login">Login</a> | 
    <a href="/users">View Users</a> |
    <a href="/test_session">Test Session</a>
    '''

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        print("=== REGISTRATION DEBUG ===")
        
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        print(f"Username: '{username}'")
        print(f"Email: '{email}'")
        print(f"Password length: {len(password)}")
        
        if not username or not email or not password:
            flash('All fields required', 'danger')
            return render_template('debug_register.html')
        
        try:
            existing = User.query.filter_by(username=username).first()
            if existing:
                flash('Username exists', 'danger')
                return render_template('debug_register.html')
            
            hashed_password = generate_password_hash(password)
            new_user = User(username=username, email=email, password=hashed_password)
            
            db.session.add(new_user)
            db.session.commit()
            
            print(f"SUCCESS: Created user {username} with ID {new_user.id}")
            flash(f'User {username} created successfully!', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            print(f"ERROR: {str(e)}")
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
    
    return render_template('debug_register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    print("=== LOGIN ROUTE ACCESSED ===")
    print(f"Method: {request.method}")
    print(f"Form data: {dict(request.form)}")
    
    if request.method == 'POST':
        print("=== LOGIN POST REQUEST ===")
        
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        print(f"Username: '{username}'")
        print(f"Password: '{password}'")
        print(f"Password length: {len(password)}")
        
        if not username or not password:
            print("ERROR: Missing username or password")
            flash('Username and password are required', 'danger')
            return render_template('debug_login.html')
        
        try:
            print("Querying database for user...")
            user = User.query.filter_by(username=username).first()
            print(f"User found: {user is not None}")
            
            if user:
                print(f"User ID: {user.id}")
                print(f"Stored password hash: {user.password[:20]}...")
                
                print("Checking password...")
                password_valid = check_password_hash(user.password, password)
                print(f"Password valid: {password_valid}")
                
                if password_valid:
                    print("Setting session...")
                    session['user_id'] = user.id
                    session['username'] = user.username
                    print(f"Session set: user_id={session.get('user_id')}, username={session.get('username')}")
                    
                    flash('Login successful!', 'success')
                    print("Redirecting to dashboard...")
                    return redirect(url_for('dashboard'))
                else:
                    print("Password check failed")
                    flash('Invalid password', 'danger')
            else:
                print("User not found")
                flash('User not found', 'danger')
                
        except Exception as e:
            print(f"LOGIN ERROR: {str(e)}")
            flash(f'Login error: {str(e)}', 'danger')
    
    print("Rendering login template...")
    return render_template('debug_login.html')

@app.route('/dashboard')
def dashboard():
    print("=== DASHBOARD ACCESSED ===")
    print(f"Session: {dict(session)}")
    
    if 'user_id' not in session:
        print("No user_id in session, redirecting to login")
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    if not user:
        print("User not found in database")
        session.clear()
        flash('User not found', 'danger')
        return redirect(url_for('login'))
    
    return f'''
    <h1>Dashboard</h1>
    <p>Welcome, {user.username}!</p>
    <p>User ID: {user.id}</p>
    <p>Email: {user.email}</p>
    <a href="/logout">Logout</a> | <a href="/">Home</a>
    '''

@app.route('/logout')
def logout():
    print("=== LOGOUT ===")
    print(f"Session before clear: {dict(session)}")
    session.clear()
    print(f"Session after clear: {dict(session)}")
    flash('Logged out successfully', 'info')
    return redirect(url_for('index'))

@app.route('/users')
def users():
    all_users = User.query.all()
    user_list = [{'id': u.id, 'username': u.username, 'email': u.email} for u in all_users]
    
    html = '<h1>All Users</h1>'
    html += f'<p>Total: {len(all_users)}</p>'
    html += '<ul>'
    for user in user_list:
        html += f"<li>ID: {user['id']}, Username: {user['username']}, Email: {user['email']}</li>"
    html += '</ul>'
    html += '<a href="/">Home</a> | <a href="/register">Register</a>'
    
    return html

@app.route('/test_session')
def test_session():
    return f'''
    <h1>Session Test</h1>
    <p>Session data: {dict(session)}</p>
    <p>Session ID: {session.get('_id', 'No session ID')}</p>
    <a href="/">Home</a>
    '''

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("Debug login database created!")
        
        # Create a test user if none exists
        if User.query.count() == 0:
            test_user = User(
                username='testuser',
                email='test@example.com',
                password=generate_password_hash('password123')
            )
            db.session.add(test_user)
            db.session.commit()
            print("Created test user: testuser / password123")
    
    app.run(debug=True, port=5003)
