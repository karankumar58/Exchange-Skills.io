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
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///skillswap.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('static', exist_ok=True)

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

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exchange_id = db.Column(db.Integer, db.ForeignKey('exchange.id'), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    reviewed_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    exchange = db.relationship('Exchange')
    reviewer = db.relationship('User', foreign_keys=[reviewer_id])
    reviewed = db.relationship('User', foreign_keys=[reviewed_id])

# Helper function for allowed file types
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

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
    return render_template('index.html', recent_skills=recent_skills)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        print("=== MAIN REGISTRATION ATTEMPT ===")
        
        # Get form data
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        print(f"Username: '{username}'")
        print(f"Email: '{email}'")
        print(f"Password length: {len(password)}")
        print(f"Form data keys: {list(request.form.keys())}")
        
        # Validation
        if not username or not email or not password:
            flash('All fields are required', 'danger')
            return render_template('register.html')
            
        if len(username) < 3:
            flash('Username must be at least 3 characters long', 'danger')
            return render_template('register.html')
            
        if len(password) < 4:
            flash('Password must be at least 4 characters long', 'danger')
            return render_template('register.html')
            
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('register.html')
        
        try:
            # Check existing users
            existing_user = User.query.filter_by(username=username).first()
            if existing_user:
                flash('Username already exists', 'danger')
                return render_template('register.html')
                
            existing_email = User.query.filter_by(email=email).first()
            if existing_email:
                flash('Email already registered', 'danger')
                return render_template('register.html')
            
            # Create new user
            hashed_password = generate_password_hash(password)
            new_user = User(
                username=username,
                email=email,
                password=hashed_password
            )
            
            db.session.add(new_user)
            db.session.commit()
            
            print(f"✓ User created successfully: {username} (ID: {new_user.id})")
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            print(f"✗ Registration error: {str(e)}")
            db.session.rollback()
            flash('Registration failed. Please try again.', 'danger')
            return render_template('register.html')
        
    return render_template('register.html')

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
            return render_template('login.html')
        
        if len(username) < 3:
            flash('Username must be at least 3 characters long', 'danger')
            return render_template('login.html')
            
        if len(password) < 4:
            flash('Password must be at least 4 characters long', 'danger')
            return render_template('login.html')
        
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
                    return render_template('login.html')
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
            return render_template('login.html')
        
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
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
    
    # Get unread messages count
    unread_count = Message.query.filter_by(receiver_id=user.id, is_read=False).count()
    
    return render_template('dashboard.html', user=user, 
                          pending_exchanges=pending_exchanges,
                          active_exchanges=active_exchanges,
                          unread_count=unread_count)

@app.route('/profile/<username>')
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    
    offered_skills = Skill.query.filter_by(user_id_offered=user.id).all()
    wanted_skills = Skill.query.filter_by(user_id_wanted=user.id).all()
    reviews = Review.query.filter_by(reviewed_id=user.id).all()
    
    avg_rating = sum(review.rating for review in reviews) / len(reviews) if reviews else 0
        
    return render_template('profile.html', user=user, 
                          offered_skills=offered_skills,
                          wanted_skills=wanted_skills,
                          reviews=reviews,
                          avg_rating=avg_rating)

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    print(f"\n=== EDIT PROFILE ===")
    print(f"Method: {request.method}")
    
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        print("Processing profile update...")
        
        # Get form data
        bio = request.form.get('bio', '').strip()
        location = request.form.get('location', '').strip()
        
        print(f"Bio: '{bio[:50]}...' (length: {len(bio)})")
        print(f"Location: '{location}'")
        
        try:
            # Update basic info
            user.bio = bio
            user.location = location
            
            # Handle profile picture upload
            if 'profile_pic' in request.files:
                file = request.files['profile_pic']
                print(f"File uploaded: {file.filename}")
                
                if file and file.filename != '' and allowed_file(file.filename):
                    # Generate unique filename
                    filename = f"{user.id}_{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    
                    print(f"Saving file to: {file_path}")
                    file.save(file_path)
                    
                    # Delete old profile picture if it exists and isn't default
                    if user.profile_pic and user.profile_pic != 'default.jpg':
                        old_file_path = os.path.join(app.config['UPLOAD_FOLDER'], user.profile_pic)
                        if os.path.exists(old_file_path):
                            os.remove(old_file_path)
                            print(f"Deleted old profile picture: {old_file_path}")
                    
                    user.profile_pic = filename
                    print(f"Profile picture updated: {filename}")
                elif file and file.filename != '' and not allowed_file(file.filename):
                    flash('Invalid file type. Please upload PNG, JPG, JPEG, or GIF files only.', 'danger')
                    return render_template('edit_profile.html', user=user)
            
            db.session.commit()
            print("✓ Profile updated successfully")
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('profile', username=user.username))
            
        except Exception as e:
            print(f"✗ Profile update error: {str(e)}")
            db.session.rollback()
            flash('Failed to update profile. Please try again.', 'danger')
            return render_template('edit_profile.html', user=user)
        
    return render_template('edit_profile.html', user=user)

@app.route('/add_skill', methods=['GET', 'POST'])
@login_required
def add_skill():
    if request.method == 'POST':
        name = request.form.get('name', '')
        category = request.form.get('category', '')
        description = request.form.get('description', '')
        skill_type = request.form.get('skill_type', '')
        
        if not name or not category or not description or not skill_type:
            flash('All fields are required', 'danger')
            return render_template('add_skill.html')
        
        new_skill = Skill(
            name=name,
            category=category,
            description=description
        )
        
        if skill_type == 'offered':
            new_skill.user_id_offered = session['user_id']
        else:
            new_skill.user_id_wanted = session['user_id']
            
        db.session.add(new_skill)
        db.session.commit()
        
        flash('Skill added successfully', 'success')
        return redirect(url_for('dashboard'))
        
    return render_template('add_skill.html')

@app.route('/search', methods=['GET', 'POST'])
def search():
    print(f"\n=== SEARCH ROUTE ===")
    print(f"Method: {request.method}")
    
    if request.method == 'POST':
        print("Processing search...")
        
        search_term = request.form.get('search_term', '').strip()
        category = request.form.get('category', '')
        skill_type = request.form.get('skill_type', 'both')
        
        print(f"Search term: '{search_term}'")
        print(f"Category: '{category}'")
        print(f"Skill type: '{skill_type}'")
        
        if not search_term:
            flash('Please enter a search term', 'danger')
            return render_template('search.html')
        
        if len(search_term) < 2:
            flash('Search term must be at least 2 characters long', 'danger')
            return render_template('search.html')
        
        try:
            # Build the query
            query = Skill.query
            
            # Filter by skill type
            if skill_type == 'offered':
                query = query.filter(Skill.user_id_offered.isnot(None))
            elif skill_type == 'wanted':
                query = query.filter(Skill.user_id_wanted.isnot(None))
            else:  # both
                query = query.filter(
                    (Skill.user_id_offered.isnot(None)) | (Skill.user_id_wanted.isnot(None))
                )
            
            # Filter by search term (search in name and description)
            search_filter = f"%{search_term}%"
            query = query.filter(
                (Skill.name.ilike(search_filter)) | 
                (Skill.description.ilike(search_filter))
            )
            
            # Filter by category if specified
            if category:
                query = query.filter(Skill.category == category)
            
            # Execute query
            skills = query.all()
            
            print(f"Found {len(skills)} skills")
            
            return render_template('search_results.html', 
                                 skills=skills, 
                                 search_term=search_term,
                                 category=category,
                                 skill_type=skill_type)
            
        except Exception as e:
            print(f"✗ Search error: {str(e)}")
            flash('Search failed. Please try again.', 'danger')
            return render_template('search.html')
    
    # GET request - show search form
    categories = db.session.query(Skill.category).distinct().all()
    categories = [category[0] for category in categories if category[0]]
    
    return render_template('search.html', categories=categories)

@app.route('/messages')
@login_required
def messages():
    print(f"\n=== MESSAGES ROUTE ===")
    user_id = session['user_id']
    
    # Get all users who have conversations with current user
    sent_messages = Message.query.filter_by(sender_id=user_id).with_entities(Message.receiver_id).distinct().all()
    received_messages = Message.query.filter_by(receiver_id=user_id).with_entities(Message.sender_id).distinct().all()
    
    conversation_user_ids = set([user_id[0] for user_id in sent_messages] + [user_id[0] for user_id in received_messages])
    conversation_users = User.query.filter(User.id.in_(conversation_user_ids)).all() if conversation_user_ids else []
    
    # Add unread count for each user
    for user in conversation_users:
        user.unread_count = Message.query.filter_by(
            sender_id=user.id, 
            receiver_id=user_id, 
            is_read=False
        ).count()
    
    print(f"Found {len(conversation_users)} conversations")
    
    return render_template('messages.html', conversation_users=conversation_users)

@app.route('/conversation/<int:user_id>', methods=['GET', 'POST'])
@login_required
def conversation(user_id):
    print(f"\n=== CONVERSATION ROUTE ===")
    print(f"Other user ID: {user_id}")
    
    current_user_id = session['user_id']
    other_user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        content = request.form.get('message', '')
        
        if content:
            new_message = Message(
                sender_id=current_user_id,
                receiver_id=user_id,
                content=content
            )
            
            db.session.add(new_message)
            db.session.commit()
            
            print(f"✓ Message sent: {content[:50]}...")
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({
                    'id': new_message.id,
                    'content': new_message.content,
                    'timestamp': new_message.timestamp.strftime('%H:%M | %b %d'),
                    'sender_id': new_message.sender_id
                })
    
    # Mark messages as read
    unread_messages = Message.query.filter_by(
        sender_id=user_id,
        receiver_id=current_user_id,
        is_read=False
    ).all()
    
    for message in unread_messages:
        message.is_read = True
    
    db.session.commit()
    
    # Get all messages between these users
    messages = Message.query.filter(
        ((Message.sender_id == current_user_id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user_id))
    ).order_by(Message.timestamp).all()
    
    # Check for active exchange between these users
    active_exchange = Exchange.query.filter(
        ((Exchange.user1_id == current_user_id) & (Exchange.user2_id == user_id)) |
        ((Exchange.user1_id == user_id) & (Exchange.user2_id == current_user_id))
    ).filter(Exchange.status == 'active').first()
    
    print(f"Messages: {len(messages)}, Active exchange: {active_exchange is not None}")
    
    return render_template('conversation.html', 
                          messages=messages, 
                          other_user=other_user,
                          active_exchange=active_exchange)

@app.route('/propose_exchange/<int:skill_id>', methods=['GET', 'POST'])
@login_required
def propose_exchange(skill_id):
    print(f"\n=== PROPOSE EXCHANGE ===")
    print(f"Skill ID: {skill_id}")
    print(f"Method: {request.method}")
    
    skill = Skill.query.get_or_404(skill_id)
    current_user_id = session['user_id']
    
    print(f"Skill: {skill.name} by user {skill.user_id_offered or skill.user_id_wanted}")
    
    # Determine if the skill is offered or wanted
    if skill.user_id_offered:
        other_user_id = skill.user_id_offered
        is_offered = True
    else:
        other_user_id = skill.user_id_wanted
        is_offered = False
    
    print(f"Other user ID: {other_user_id}, Is offered: {is_offered}")
    
    # Don't allow proposing exchange with yourself
    if other_user_id == current_user_id:
        flash('You cannot propose an exchange with yourself', 'danger')
        return redirect(url_for('search'))
    
    if request.method == 'POST':
        print("Processing exchange proposal...")
        
        my_skill_id = request.form.get('my_skill_id')
        print(f"My skill ID: {my_skill_id}")
        
        if not my_skill_id:
            flash('Please select a skill to offer in exchange', 'danger')
            return redirect(url_for('propose_exchange', skill_id=skill_id))
        
        try:
            # Verify the skill belongs to the current user
            my_skill = Skill.query.get(my_skill_id)
            if not my_skill:
                flash('Selected skill not found', 'danger')
                return redirect(url_for('propose_exchange', skill_id=skill_id))
            
            # Check if skill belongs to current user
            if my_skill.user_id_offered != current_user_id and my_skill.user_id_wanted != current_user_id:
                flash('You can only propose exchanges with your own skills', 'danger')
                return redirect(url_for('propose_exchange', skill_id=skill_id))
            
            # Check if exchange already exists
            existing_exchange = Exchange.query.filter(
                ((Exchange.user1_id == current_user_id) & (Exchange.user2_id == other_user_id) & 
                 (Exchange.skill1_id == my_skill_id) & (Exchange.skill2_id == skill_id)) |
                ((Exchange.user1_id == other_user_id) & (Exchange.user2_id == current_user_id) & 
                 (Exchange.skill1_id == skill_id) & (Exchange.skill2_id == my_skill_id))
            ).first()
            
            if existing_exchange:
                flash('An exchange proposal already exists for these skills', 'warning')
                return redirect(url_for('dashboard'))
            
            # Create a new exchange
            new_exchange = Exchange(
                user1_id=current_user_id,
                user2_id=other_user_id,
                skill1_id=my_skill_id,
                skill2_id=skill_id,
                status='pending'
            )
            
            db.session.add(new_exchange)
            db.session.commit()
            
            print(f"✓ Exchange created with ID: {new_exchange.id}")
            
            # Send a message to notify the other user
            current_user = User.query.get(current_user_id)
            notification = Message(
                sender_id=current_user_id,
                receiver_id=other_user_id,
                content=f"🤝 Hi! I've proposed a skill exchange: my '{my_skill.name}' for your '{skill.name}'. Check your dashboard to respond!"
            )
            
            db.session.add(notification)
            db.session.commit()
            
            print("✓ Notification message sent")
            flash('Exchange proposal sent successfully!', 'success')
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            print(f"✗ Exchange proposal error: {str(e)}")
            db.session.rollback()
            flash('Failed to send exchange proposal. Please try again.', 'danger')
            return redirect(url_for('propose_exchange', skill_id=skill_id))
    
    # Get current user's skills to offer in exchange
    if is_offered:
        # If the other user is offering a skill, show current user's offered skills
        my_skills = Skill.query.filter_by(user_id_offered=current_user_id).all()
    else:
        # If the other user wants a skill, show current user's offered skills (what we can teach them)
        my_skills = Skill.query.filter_by(user_id_offered=current_user_id).all()
    
    other_user = User.query.get(other_user_id)
    
    print(f"My skills count: {len(my_skills)}")
    print(f"Other user: {other_user.username}")
    
    return render_template('propose_exchange.html', 
                          skill=skill, 
                          my_skills=my_skills, 
                          other_user=other_user,
                          is_offered=is_offered)

@app.route('/respond_exchange/<int:exchange_id>/<action>')
@login_required
def respond_exchange(exchange_id, action):
    exchange = Exchange.query.get_or_404(exchange_id)
    current_user_id = session['user_id']
    
    # Verify the current user is part of this exchange
    if exchange.user2_id != current_user_id:
        flash('You are not authorized to respond to this exchange', 'danger')
        return redirect(url_for('dashboard'))
    
    if action == 'accept':
        exchange.status = 'active'
        message_content = "🎉 Great! I've accepted your exchange proposal! Let's start coordinating our skill exchange. When would be a good time for you?"
        flash('Exchange accepted!', 'success')
    else:  # decline
        exchange.status = 'declined'
        message_content = "Thanks for the proposal, but I'll have to decline this time. Maybe we can find another opportunity to exchange skills in the future!"
        flash('Exchange declined', 'info')
    
    # Send a message to notify the other user
    notification = Message(
        sender_id=current_user_id,
        receiver_id=exchange.user1_id,
        content=message_content
    )
    
    db.session.add(notification)
    db.session.commit()
    
    return redirect(url_for('dashboard'))

@app.route('/complete_exchange/<int:exchange_id>', methods=['GET', 'POST'])
@login_required
def complete_exchange(exchange_id):
    exchange = Exchange.query.get_or_404(exchange_id)
    current_user_id = session['user_id']
    
    # Verify the current user is part of this exchange
    if exchange.user1_id != current_user_id and exchange.user2_id != current_user_id:
        flash('You are not authorized to complete this exchange', 'danger')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        rating = int(request.form['rating'])
        comment = request.form['comment']
        
        # Determine who is being reviewed
        if current_user_id == exchange.user1_id:
            reviewed_id = exchange.user2_id
        else:
            reviewed_id = exchange.user1_id
        
        # Create the review
        new_review = Review(
            exchange_id=exchange_id,
            reviewer_id=current_user_id,
            reviewed_id=reviewed_id,
            rating=rating,
            comment=comment
        )
        
        db.session.add(new_review)
        
        # Check if both users have submitted reviews
        existing_review = Review.query.filter_by(
            exchange_id=exchange_id,
            reviewer_id=reviewed_id
        ).first()
        
        if existing_review:
            # Both users have reviewed, mark exchange as completed
            exchange.status = 'completed'
        
        db.session.commit()
        
        flash('Review submitted successfully', 'success')
        return redirect(url_for('dashboard'))
    
    # Determine who is being reviewed
    if current_user_id == exchange.user1_id:
        other_user = User.query.get(exchange.user2_id)
    else:
        other_user = User.query.get(exchange.user1_id)
    
    return render_template('complete_exchange.html', exchange=exchange, other_user=other_user)

# Test routes
@app.route('/test_register', methods=['GET', 'POST'])
def test_register():
    if request.method == 'POST':
        print("=== TEST REGISTRATION ===")
        print("Form data:", dict(request.form))
        
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        print(f"Username: '{username}'")
        print(f"Email: '{email}'")
        print(f"Password: '{password}'")
        print(f"Confirm: '{confirm_password}'")
        
        if not username or not email or not password:
            flash('All fields are required', 'danger')
            return render_template('test_register.html')
            
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('test_register.html')
        
        try:
            # Check existing users
            existing_user = User.query.filter_by(username=username).first()
            if existing_user:
                flash('Username already exists', 'danger')
                return render_template('test_register.html')
            
            # Create user
            hashed_password = generate_password_hash(password)
            new_user = User(
                username=username,
                email=email,
                password=hashed_password
            )
            
            db.session.add(new_user)
            db.session.commit()
            
            print(f"SUCCESS: User created with ID {new_user.id}")
            flash(f'User {username} created successfully!', 'success')
            return render_template('test_register.html')
            
        except Exception as e:
            print(f"ERROR: {str(e)}")
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
            return render_template('test_register.html')
    
    return render_template('test_register.html')

# Debug route
@app.route('/debug/users')
def debug_users():
    if app.debug:
        users = User.query.all()
        return {
            'total_users': len(users),
            'users': [{'id': u.id, 'username': u.username, 'email': u.email} for u in users]
        }
    return {'error': 'Debug mode not enabled'}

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
    
    print("Starting SkillSwap application...")
    app.run(debug=True)
