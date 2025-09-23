from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
from functools import wraps

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'skillswap_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///skillswap_simple.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize database
db = SQLAlchemy(app)

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    bio = db.Column(db.Text)
    location = db.Column(db.String(100))
    profile_pic = db.Column(db.String(200), default='default.jpg')
    join_date = db.Column(db.DateTime, default=datetime.utcnow)

class Skill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    user_id_offered = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    user_id_wanted = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    
    # Relationships
    offered_by = db.relationship('User', foreign_keys=[user_id_offered], backref='skills_offered')
    wanted_by = db.relationship('User', foreign_keys=[user_id_wanted], backref='skills_wanted')

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)
    
    sender = db.relationship('User', foreign_keys=[sender_id])
    receiver = db.relationship('User', foreign_keys=[receiver_id])

class Exchange(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user1_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user2_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    skill1_id = db.Column(db.Integer, db.ForeignKey('skill.id'), nullable=False)
    skill2_id = db.Column(db.Integer, db.ForeignKey('skill.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user1 = db.relationship('User', foreign_keys=[user1_id])
    user2 = db.relationship('User', foreign_keys=[user2_id])
    skill1 = db.relationship('Skill', foreign_keys=[skill1_id])
    skill2 = db.relationship('Skill', foreign_keys=[skill2_id])

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    recent_skills = Skill.query.order_by(Skill.id.desc()).limit(6).all()
    return render_template('simple_index.html', recent_skills=recent_skills)

@app.route('/login', methods=['GET', 'POST'])
def login():
    print(f"\n=== LOGIN ROUTE ===")
    print(f"Method: {request.method}")
    print(f"Session: {dict(session)}")
    
    if request.method == 'POST':
        print("Processing login...")
        
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        print(f"Username: '{username}'")
        print(f"Password length: {len(password)}")
        
        if not username or not password:
            flash('Username and password are required', 'danger')
            return render_template('simple_login_main.html')
        
        if len(username) < 3:
            flash('Username must be at least 3 characters long', 'danger')
            return render_template('simple_login_main.html')
            
        if len(password) < 4:
            flash('Password must be at least 4 characters long', 'danger')
            return render_template('simple_login_main.html')
        
        try:
            # Check if user exists
            user = User.query.filter_by(username=username).first()
            
            if user:
                # User exists - verify password
                print(f"User exists, checking password...")
                if check_password_hash(user.password, password):
                    # Correct password - login
                    session['user_id'] = user.id
                    session['username'] = user.username
                    print(f"✓ Login successful: {username}")
                    flash(f'Welcome back, {username}!', 'success')
                    return redirect(url_for('dashboard'))
                else:
                    # Wrong password
                    print(f"✗ Wrong password for existing user: {username}")
                    flash('Incorrect password for this username', 'danger')
                    return render_template('simple_login_main.html')
            else:
                # User doesn't exist - create new account automatically
                print(f"Creating new user: {username}")
                
                email = f"{username}@skillswap.local"
                hashed_password = generate_password_hash(password)
                new_user = User(
                    username=username,
                    email=email,
                    password=hashed_password
                )
                
                db.session.add(new_user)
                db.session.commit()
                
                # Auto-login the new user
                session['user_id'] = new_user.id
                session['username'] = new_user.username
                
                print(f"✓ New user created and logged in: {username} (ID: {new_user.id})")
                flash(f'Welcome to SkillSwap, {username}! Your account has been created.', 'success')
                return redirect(url_for('dashboard'))
                
        except Exception as e:
            print(f"✗ Login error: {str(e)}")
            db.session.rollback()
            flash('Login failed. Please try again.', 'danger')
            return render_template('simple_login_main.html')
        
    return render_template('simple_login_main.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    print(f"\n=== DASHBOARD ===")
    print(f"Session: {dict(session)}")
    
    user = User.query.get(session['user_id'])
    
    # Get exchanges
    pending_exchanges = Exchange.query.filter(
        ((Exchange.user1_id == user.id) | (Exchange.user2_id == user.id)) & 
        (Exchange.status == 'pending')
    ).all()
    
    active_exchanges = Exchange.query.filter(
        ((Exchange.user1_id == user.id) | (Exchange.user2_id == user.id)) & 
        (Exchange.status == 'active')
    ).all()
    
    print(f"Dashboard loaded for: {user.username}")
    return render_template('simple_dashboard.html', user=user, 
                          pending_exchanges=pending_exchanges,
                          active_exchanges=active_exchanges)

# Placeholder routes for other features
@app.route('/add_skill')
@login_required
def add_skill():
    return "<h1>Add Skill</h1><p>Feature coming soon!</p><a href='/dashboard'>Back to Dashboard</a>"

@app.route('/search')
def search():
    return "<h1>Search Skills</h1><p>Feature coming soon!</p><a href='/'>Back to Home</a>"

@app.route('/edit_profile')
@login_required
def edit_profile():
    return "<h1>Edit Profile</h1><p>Feature coming soon!</p><a href='/dashboard'>Back to Dashboard</a>"

@app.route('/messages')
@login_required
def messages():
    return "<h1>Messages</h1><p>Feature coming soon!</p><a href='/dashboard'>Back to Dashboard</a>"

if __name__ == '__main__':
    with app.app_context():
        try:
            db.create_all()
            print("✓ Database initialized successfully!")
            
            # Test database
            user_count = User.query.count()
            print(f"✓ Current users in database: {user_count}")
            
        except Exception as e:
            print(f"✗ Database error: {str(e)}")
    
    print("Starting SkillSwap Simple...")
    app.run(debug=True, port=5005)
