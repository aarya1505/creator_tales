import os
import io
import json
import base64
from datetime import datetime
from functools import wraps
from dotenv import load_dotenv

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import bcrypt
from flask_mail import Mail, Message

from gemini_helper import (
    generate_linkedin_post,
    rewrite_content,
    generate_carousel,
    optimize_profile,
    generate_networking_message,
    generate_smart_calendar,
)
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv("SESSION_SECRET")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_HOST = os.getenv("DB_HOST")
DB_NAME = os.getenv("DB_NAME")

app.config['SQLALCHEMY_DATABASE_URI'] = (
    f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}?charset=utf8mb4"
)

app.config['SERVER_NAME'] = os.getenv("SERVER_NAME")
app.config['PREFERRED_URL_SCHEME'] = os.getenv("PREFERRED_URL_SCHEME")

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    drafts = db.relationship('Draft', backref='user', lazy=True, cascade='all, delete-orphan')
    calendars = db.relationship('ContentCalendar', backref='user', lazy=True, cascade='all, delete-orphan')
    smart_calendars = db.relationship('SmartCalendar', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))


class Draft(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ContentCalendar(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    niche = db.Column(db.String(100), nullable=False)
    duration = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class SmartCalendar(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    goal = db.Column(db.String(100), nullable=False)
    industry = db.Column(db.String(100), nullable=False)
    experience_level = db.Column(db.String(50), nullable=False)
    tone = db.Column(db.String(50), nullable=False)
    posts_per_week = db.Column(db.Integer, nullable=False)
    duration = db.Column(db.String(20), nullable=False)
    calendar_data = db.Column(db.Text, nullable=False)  
    email_templates = db.Column(db.Text, nullable=False)  
    recovery_data = db.Column(db.Text, nullable=False)  
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    posts = db.relationship('ScheduledPost', backref='calendar', lazy=True, cascade='all, delete-orphan')


class ScheduledPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    calendar_id = db.Column(db.Integer, db.ForeignKey('smart_calendar.id'), nullable=False)
    post_date = db.Column(db.Date, nullable=False)
    post_time = db.Column(db.String(20), nullable=False)
    post_type = db.Column(db.String(50), nullable=False)
    topic = db.Column(db.String(200), nullable=False)
    idea = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')  
    reminder_sent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)

class PasswordResetToken(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    token      = db.Column(db.String(120), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used       = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


app.config['MAIL_SERVER'] = os.getenv("MAIL_SERVER")
app.config['MAIL_PORT'] = int(os.getenv("MAIL_PORT"))
app.config['MAIL_USE_TLS'] = os.getenv("MAIL_USE_TLS").lower() == "true"
app.config['MAIL_USERNAME'] = os.getenv("MAIL_USERNAME")
app.config['MAIL_PASSWORD'] = os.getenv("MAIL_PASSWORD")
app.config['MAIL_DEFAULT_SENDER'] = os.getenv("MAIL_DEFAULT_SENDER")

mail = Mail(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not all([name, email, password, confirm_password]):
            flash('All fields are required.', 'error')
            return render_template('signup.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('signup.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('signup.html')

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('signup.html')

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            flash('Welcome back!', 'success')
            return redirect(next_page if next_page else url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'error')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    from datetime import date

    recent_drafts = Draft.query.filter_by(user_id=current_user.id).order_by(Draft.updated_at.desc()).limit(5).all()
    saved_calendars = SmartCalendar.query.filter_by(user_id=current_user.id).order_by(SmartCalendar.created_at.desc()).limit(3).all()
    total_drafts = Draft.query.filter_by(user_id=current_user.id).count()

    today = date.today()
    upcoming_posts = ScheduledPost.query\
        .join(SmartCalendar, ScheduledPost.calendar_id == SmartCalendar.id)\
        .filter(
            SmartCalendar.user_id == current_user.id,
            ScheduledPost.status == 'pending',
            ScheduledPost.post_date >= today
        )\
        .order_by(ScheduledPost.post_date.asc())\
        .limit(4).all()

    return render_template('dashboard.html',
                           recent_drafts=recent_drafts,
                           saved_calendars=saved_calendars,
                           total_drafts=total_drafts,
                           upcoming_posts=upcoming_posts)


@app.route('/post-generator', methods=['GET', 'POST'])
@login_required
def post_generator():
    result = None
    if request.method == 'POST':
        topic = request.form.get('topic', '')
        niche = request.form.get('niche', '')
        tone = request.form.get('tone', 'professional')
        length = request.form.get('length', 'medium')
        include_carousel = request.form.get('include_carousel') == 'on'

        if topic:
            result = generate_linkedin_post(topic, niche, tone, length, include_carousel)

    return render_template('post_generator.html', result=result)


@app.route('/content-rewriter', methods=['GET', 'POST'])
@login_required
def content_rewriter():
    result = None
    if request.method == 'POST':
        original_content = request.form.get('original_content', '')
        target_tone = request.form.get('target_tone', 'professional')

        if original_content:
            result = rewrite_content(original_content, target_tone)

    return render_template('content_rewriter.html', result=result)


@app.route('/carousel-generator', methods=['GET', 'POST'])
@login_required
def carousel_generator():
    result = None
    if request.method == 'POST':
        topic      = request.form.get('topic', '')
        niche      = request.form.get('niche', '')
        num_slides = int(request.form.get('num_slides', 5))
        style      = request.form.get('style', 'educational')

        if topic:
            result = generate_carousel(topic, niche, num_slides, style)

    return render_template('carousel_generator.html', result=result)


@app.route('/profile-optimizer', methods=['GET', 'POST'])
@login_required
def profile_optimizer():
    result = None
    if request.method == 'POST':
        about       = request.form.get('about', '')
        headline    = request.form.get('headline', '')
        experience  = request.form.get('experience', '')
        skills      = request.form.get('skills', '')
        target_role = request.form.get('target_role', '')
        industry    = request.form.get('industry', '')
        include_ssi = request.form.get('include_ssi') == 'true'

        if any([about, headline, experience, skills]):
            result = optimize_profile(about, headline, experience, skills, 
                                     target_role, industry, include_ssi)

    return render_template('profile_optimizer.html', result=result)

@app.route('/message-generator', methods=['GET', 'POST'])
@login_required
def message_generator():
    result = None
    if request.method == 'POST':
        message_type = request.form.get('message_type', 'recruiter_outreach')
        tone = request.form.get('tone', 'professional')
        context = request.form.get('context', '')
        recipient_info = request.form.get('recipient_info', '')

        result = generate_networking_message(message_type, tone, context, recipient_info)

    return render_template('message_generator.html', result=result)


@app.route('/smart-calendar', methods=['GET', 'POST'])
@login_required
def smart_calendar():
    result = None
    if request.method == 'POST':
        name = request.form.get('name', current_user.name)
        goal = request.form.get('goal', '')
        industry = request.form.get('industry', '')
        experience_level = request.form.get('experience_level', '')
        tone = request.form.get('tone', 'professional')
        posts_per_week = int(request.form.get('posts_per_week', 3))
        duration = request.form.get('duration', 'weekly')

        if all([goal, industry, experience_level]):
            result = generate_smart_calendar(
                name, goal, industry, experience_level, 
                tone, posts_per_week, duration
            )

    saved_calendars = SmartCalendar.query.filter_by(user_id=current_user.id).order_by(SmartCalendar.created_at.desc()).all()
    
    return render_template('smart_calendar.html', result=result, saved_calendars=saved_calendars)


@app.route('/save-smart-calendar', methods=['POST'])
@login_required
def save_smart_calendar():
    data = request.get_json()
    
    try:
        calendar = SmartCalendar(
            user_id=current_user.id,
            title=data.get('title', 'My Smart Calendar'),
            goal=data.get('goal', ''),
            industry=data.get('industry', ''),
            experience_level=data.get('experience_level', ''),
            tone=data.get('tone', 'professional'),
            posts_per_week=data.get('posts_per_week', 3),
            duration=data.get('duration', 'weekly'),
            calendar_data=json.dumps(data.get('calendar', [])),
            email_templates=json.dumps(data.get('email_templates', {})),
            recovery_data=json.dumps(data.get('missed_post_recovery', {}))
        )
        db.session.add(calendar)
        db.session.flush()  
        
        for post_data in data.get('calendar', []):
            clean_time = post_data['time'].replace(' IST', '').replace('IST', '').strip()
            scheduled_post = ScheduledPost(
                calendar_id=calendar.id,
                post_date=datetime.strptime(post_data['date'], '%Y-%m-%d').date(),
                post_time=clean_time,
                post_type=post_data['post_type'],
                topic=post_data['topic'],
                idea=post_data['idea']
            )
            db.session.add(scheduled_post)
        
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Smart calendar saved successfully!', 'calendar_id': calendar.id})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error saving calendar: {str(e)}'})


@app.route('/view-smart-calendar/<int:calendar_id>')
@login_required
def view_smart_calendar(calendar_id):
    from email_scheduler import update_post_statuses 
    calendar = SmartCalendar.query.get_or_404(calendar_id)
    
    if calendar.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('smart_calendar'))
    
    update_post_statuses(app, db, ScheduledPost)
    
    calendar_posts = json.loads(calendar.calendar_data)
    email_templates = json.loads(calendar.email_templates)
    recovery_data = json.loads(calendar.recovery_data)
    
    scheduled_posts = ScheduledPost.query.filter_by(calendar_id=calendar_id).order_by(ScheduledPost.post_date).all()
    
    return render_template('view_smart_calendar.html', 
                         calendar=calendar, 
                         calendar_posts=calendar_posts,
                         email_templates=email_templates,
                         recovery_data=recovery_data,
                         scheduled_posts=scheduled_posts)


@app.route('/update-post-status/<int:post_id>', methods=['POST'])
@login_required
def update_post_status(post_id):
    data = request.get_json()
    scheduled_post = ScheduledPost.query.get_or_404(post_id)
    
    if scheduled_post.calendar.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Access denied.'})
    
    new_status = data.get('status')
    if new_status in ['pending', 'completed', 'missed', 'recovered']:
        scheduled_post.status = new_status
        if new_status == 'completed':
            scheduled_post.completed_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'success': True, 'message': 'Post status updated!'})
    
    return jsonify({'success': False, 'message': 'Invalid status.'})


@app.route('/generate-recovery-post/<int:post_id>', methods=['POST'])
@login_required
def generate_recovery_post(post_id):
    scheduled_post = ScheduledPost.query.get_or_404(post_id)
    
    if scheduled_post.calendar.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Access denied.'})
    
    recovery_data = json.loads(scheduled_post.calendar.recovery_data)
    quick_post = recovery_data.get('quick_post', '')
    
    return jsonify({
        'success': True, 
        'post_content': quick_post,
        'topic': scheduled_post.topic,
        'idea': scheduled_post.idea
    })


@app.route('/delete-smart-calendar/<int:calendar_id>', methods=['POST'])
@login_required
def delete_smart_calendar(calendar_id):
    calendar = SmartCalendar.query.get_or_404(calendar_id)
    
    if calendar.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Access denied.'})
    
    db.session.delete(calendar)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Calendar deleted successfully!'})


@app.route('/save-calendar', methods=['POST'])
@login_required
def save_calendar():
    data = request.get_json()
    title = data.get('title', 'Untitled Calendar')
    niche = data.get('niche', '')
    duration = data.get('duration', 'weekly')
    content = data.get('content', '')

    calendar = ContentCalendar(
        user_id=current_user.id,
        title=title,
        niche=niche,
        duration=duration,
        content=content
    )
    db.session.add(calendar)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Calendar saved successfully!'})


@app.route('/drafts')
@login_required
def drafts():
    category = request.args.get('category', 'all')
    if category == 'all':
        user_drafts = Draft.query.filter_by(user_id=current_user.id).order_by(Draft.updated_at.desc()).all()
    else:
        user_drafts = Draft.query.filter_by(user_id=current_user.id, category=category).order_by(Draft.updated_at.desc()).all()
    return render_template('drafts.html', drafts=user_drafts, current_category=category)


@app.route('/save-draft', methods=['POST'])
@login_required
def save_draft():
    data = request.get_json()
    title = data.get('title', 'Untitled Draft')
    content = data.get('content', '')
    category = data.get('category', 'post')

    draft = Draft(
        user_id=current_user.id,
        title=title,
        content=content,
        category=category
    )
    db.session.add(draft)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Draft saved successfully!', 'draft_id': draft.id})


@app.route('/edit-draft/<int:draft_id>', methods=['GET', 'POST'])
@login_required
def edit_draft(draft_id):
    draft = Draft.query.get_or_404(draft_id)
    if draft.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('drafts'))

    if request.method == 'POST':
        draft.title = request.form.get('title', draft.title)
        draft.content = request.form.get('content', draft.content)
        draft.category = request.form.get('category', draft.category)
        db.session.commit()
        flash('Draft updated successfully!', 'success')
        return redirect(url_for('drafts'))

    return render_template('edit_draft.html', draft=draft)


@app.route('/delete-draft/<int:draft_id>', methods=['POST'])
@login_required
def delete_draft(draft_id):
    draft = Draft.query.get_or_404(draft_id)
    if draft.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Access denied.'})

    db.session.delete(draft)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Draft deleted successfully!'})

def send_reminder_email(user_email, subject, body):
    try:
        msg = Message(
            subject=subject,
            recipients=[user_email],
            body=body
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html')


@app.route('/change-password-request', methods=['POST'])
@login_required
def change_password_request():
    import secrets
    from datetime import timedelta
    # Store token in DB so it works even in new browser tabs
    raw_token = secrets.token_urlsafe(32)
    expires   = datetime.utcnow() + timedelta(hours=1)
    # Delete any existing unused tokens for this user
    PasswordResetToken.query.filter_by(user_id=current_user.id, used=False).delete()
    db.session.commit()
    prt = PasswordResetToken(
        user_id    = current_user.id,
        token      = raw_token,
        expires_at = expires
    )
    db.session.add(prt)
    db.session.commit()
    reset_link = url_for('change_password_verify', token=raw_token, _external=True)
    try:
        msg = Message(
            subject="Creator Tales – Verify Password Change",
            recipients=[current_user.email],
            html=f'''
            <div style="font-family:Inter,sans-serif;max-width:520px;margin:auto;
                        padding:32px;background:#f8f9fa;border-radius:12px;">
              <h2 style="color:#0077B5;margin-bottom:8px;">Password Change Request</h2>
              <p style="color:#555;">Hi {current_user.name},</p>
              <p style="color:#555;">Click below to set a new password.
                 This link expires in <strong>1 hour</strong>.</p>
              <a href="{reset_link}"
                 style="display:inline-block;margin:24px 0;padding:14px 28px;
                        background:#0077B5;color:#fff;border-radius:8px;
                        text-decoration:none;font-weight:600;">
                Verify &amp; Change Password
              </a>
              <p style="color:#999;font-size:13px;">
                If you didn't request this, you can safely ignore this email.
              </p>
            </div>'''
        )
        mail.send(msg)
        return jsonify({'success': True,
                        'message': f'Verification email sent to {current_user.email}'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error sending email: {str(e)}'})


@app.route('/change-password/<token>', methods=['GET', 'POST'])
@login_required
def change_password_verify(token):
    # Look up token in DB (works across browser tabs / email clients)
    prt = PasswordResetToken.query.filter_by(token=token, used=False).first()
    if not prt:
        flash('Invalid verification link. Please request a new one from your profile.', 'error')
        return redirect(url_for('profile'))
    if prt.user_id != current_user.id:
        flash('This link belongs to a different account.', 'error')
        return redirect(url_for('profile'))
    if datetime.utcnow() > prt.expires_at:
        prt.used = True
        db.session.commit()
        flash('Verification link has expired. Please request a new one.', 'error')
        return redirect(url_for('profile'))
    if request.method == 'POST':
        new_pw  = request.form.get('new_password', '')
        conf_pw = request.form.get('confirm_password', '')
        if len(new_pw) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('change_password.html', token=token)
        if new_pw != conf_pw:
            flash('Passwords do not match.', 'error')
            return render_template('change_password.html', token=token)
        current_user.set_password(new_pw)
        prt.used = True
        db.session.commit()
        flash('Password changed successfully! 🎉', 'success')
        return redirect(url_for('dashboard'))
    return render_template('change_password.html', token=token)


@app.route('/delete-account', methods=['POST'])
@login_required
def delete_account():
    data = request.get_json()
    password = data.get('password', '')
    if not current_user.check_password(password):
        return jsonify({'success': False, 'message': 'Incorrect password. Please try again.'})
    user = User.query.get(current_user.id)
    logout_user()
    db.session.delete(user)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Account deleted successfully.'})


@app.route('/submit-feedback', methods=['POST'])
@login_required
def submit_feedback():
    data     = request.get_json()
    category = data.get('category', 'General')
    rating   = data.get('rating', 'N/A')
    message  = data.get('message', '').strip()
    if not message:
        return jsonify({'success': False, 'message': 'Please write your feedback before submitting.'})
    try:
        msg = Message(
            subject=f"[Creator Tales Feedback] {category} · {rating}⭐",
            recipients=['creatortales1505@gmail.com'],
            html=f"""
            <div style="font-family:Inter,sans-serif;max-width:600px;margin:auto;
                        padding:32px;background:#f8f9fa;border-radius:12px;">
              <h2 style="color:#0077B5;">New Feedback Received</h2>
              <table style="width:100%;border-collapse:collapse;margin:16px 0;
                            background:#fff;border-radius:8px;overflow:hidden;">
                <tr style="background:#e8f4fd;">
                  <td style="padding:12px 16px;font-weight:600;color:#0077B5;width:120px;">From</td>
                  <td style="padding:12px 16px;color:#333;">{current_user.name} &lt;{current_user.email}&gt;</td>
                </tr>
                <tr>
                  <td style="padding:12px 16px;font-weight:600;color:#555;">Category</td>
                  <td style="padding:12px 16px;color:#333;">{category}</td>
                </tr>
                <tr style="background:#e8f4fd;">
                  <td style="padding:12px 16px;font-weight:600;color:#555;">Rating</td>
                  <td style="padding:12px 16px;color:#333;">{rating}/5 ⭐</td>
                </tr>
              </table>
              <div style="background:#fff;padding:20px;border-radius:8px;
                          border-left:4px solid #0077B5;margin-top:8px;">
                <p style="color:#333;line-height:1.7;margin:0;">{message}</p>
              </div>
              <p style="color:#bbb;font-size:12px;margin-top:20px;">
                Creator Tales · {datetime.utcnow().strftime('%d %b %Y, %H:%M UTC')}
              </p>
            </div>"""
        )
        mail.send(msg)
        return jsonify({'success': True, 'message': 'Thank you for your feedback! 🙏'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

with app.app_context():
    db.create_all()

from email_scheduler import init_scheduler
scheduler = init_scheduler(app, db, mail, SmartCalendar, ScheduledPost, User)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)