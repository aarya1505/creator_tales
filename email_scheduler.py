from apscheduler.schedulers.background import BackgroundScheduler
from flask_mail import Message
from flask import url_for
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)


def update_post_statuses(app, db, ScheduledPost):
    with app.app_context():
        try:
            import pytz
            ist = pytz.timezone('Asia/Kolkata')
            now = datetime.now(ist)
        except ImportError:
            now = datetime.now()
        
        pending_posts = ScheduledPost.query.filter_by(status='pending').all()
        
        updated_count = 0
        for post in pending_posts:
            try:
                clean_time = post.post_time.replace(' IST', '').replace('IST', '').strip()
                post_datetime_str = f"{post.post_date} {clean_time}"

                try:
                    post_datetime = datetime.strptime(post_datetime_str, '%Y-%m-%d %I:%M %p')
                except ValueError:
                    post_datetime = datetime.strptime(post_datetime_str, '%Y-%m-%d %H:%M')
                
                try:
                    post_datetime = ist.localize(post_datetime)
                except:
                    pass
                
                if now > post_datetime:
                    post.status = 'missed'
                    updated_count += 1
                    logging.info(f"Post {post.id} marked as missed (scheduled: {post.post_date} {post.post_time})")
                    
            except Exception as e:
                logging.error(f"Error checking post {post.id}: {e}")
                continue
        
        if updated_count > 0:
            db.session.commit()
            logging.info(f"✅ Auto-updated {updated_count} posts to 'missed' status")


def send_post_reminders(app, db, mail, SmartCalendar, ScheduledPost, User):
    with app.app_context():
        update_post_statuses(app, db, ScheduledPost)
        
        try:
            import pytz
            ist = pytz.timezone('Asia/Kolkata')
            now = datetime.now(ist)
            one_hour_later = now + timedelta(hours=1)
        except ImportError:
            now = datetime.now()
            one_hour_later = now + timedelta(hours=1)
        
        pending_posts = ScheduledPost.query.filter_by(
            status='pending',
            reminder_sent=False
        ).all()
        
        for post in pending_posts:
            try:
                clean_time = post.post_time.replace(' IST', '').replace('IST', '').strip()
                post_datetime_str = f"{post.post_date} {clean_time}"

                try:
                    post_datetime = datetime.strptime(post_datetime_str, '%Y-%m-%d %I:%M %p')
                except ValueError:
                    post_datetime = datetime.strptime(post_datetime_str, '%Y-%m-%d %H:%M')
                
                try:
                    post_datetime = ist.localize(post_datetime)
                except:
                    pass
                
                if now < post_datetime <= one_hour_later:
                    calendar = SmartCalendar.query.get(post.calendar_id)
                    if calendar:
                        user = User.query.get(calendar.user_id)
                        if user and user.email:
                            try:
                                msg = Message(
                                    subject=f"📅 Reminder: Post in 1 Hour - {post.topic}",
                                    recipients=[user.email],
                                    html=f"""
                                    <div style="font-family:Inter,sans-serif;max-width:600px;margin:auto;padding:32px;background:#f8f9fa;border-radius:12px;">
                                      <h2 style="color:#0077B5;margin-bottom:16px;">⏰ Time to Create Your LinkedIn Post!</h2>
                                      <p style="color:#555;font-size:15px;">You have a post scheduled for <strong>{post.post_date.strftime('%B %d, %Y')} at {post.post_time}</strong> (in about 1 hour).</p>
                                      
                                      <div style="background:#e8f4fd;padding:20px;border-radius:8px;border-left:4px solid #0077B5;margin:20px 0;">
                                        <div style="display:flex;align-items:center;margin-bottom:12px;">
                                          <span style="background:#0077B5;color:white;padding:4px 12px;border-radius:20px;font-size:12px;font-weight:600;">{post.post_type}</span>
                                        </div>
                                        <h3 style="margin:0 0 8px 0;color:#0077B5;font-size:18px;">{post.topic}</h3>
                                        <p style="color:#666;margin:0;line-height:1.6;">{post.idea}</p>
                                      </div>
                                      
                                      <div style="margin:24px 0;">
                                        <a href="{url_for('view_smart_calendar', calendar_id=calendar.id, _external=True)}"
                                           style="display:inline-block;padding:14px 28px;background:#0077B5;color:#fff;border-radius:8px;text-decoration:none;font-weight:600;font-size:15px;">
                                          📝 View Your Calendar
                                        </a>
                                      </div>
                                      
                                      <p style="color:#999;font-size:13px;margin-top:24px;border-top:1px solid #ddd;padding-top:16px;">
                                        📅 Calendar: <strong>{calendar.title}</strong><br>
                                        💡 This is your 1-hour reminder. You'll receive another email at the scheduled time.
                                      </p>
                                    </div>"""
                                )
                                mail.send(msg)
                                post.reminder_sent = True
                                db.session.commit()
                                logging.info(f"✅ Sent 1-hour reminder for post {post.id}: {post.topic}")
                                
                            except Exception as e:
                                logging.error(f"❌ Error sending reminder for post {post.id}: {e}")
                                
            except Exception as e:
                logging.error(f"❌ Error processing post {post.id}: {e}")
                continue


def send_recovery_reminders(app, db, mail, SmartCalendar, ScheduledPost, User):
    with app.app_context():
        update_post_statuses(app, db, ScheduledPost)
        
        try:
            import pytz
            ist = pytz.timezone('Asia/Kolkata')
            now = datetime.now(ist)
        except ImportError:
            now = datetime.now()
        
        missed_posts = ScheduledPost.query.filter_by(status='missed').all()
        
        for post in missed_posts:
            try:
                clean_time = post.post_time.replace(' IST', '').replace('IST', '').strip()
                post_datetime_str = f"{post.post_date} {clean_time}"

                try:
                    post_datetime = datetime.strptime(post_datetime_str, '%Y-%m-%d %I:%M %p')
                except ValueError:
                    post_datetime = datetime.strptime(post_datetime_str, '%Y-%m-%d %H:%M')
                
                try:
                    post_datetime = ist.localize(post_datetime)
                except:
                    pass
                
                time_since_scheduled = (now - post_datetime).total_seconds() / 60
                
                if time_since_scheduled >= 15:
                    calendar = SmartCalendar.query.get(post.calendar_id)
                    if calendar:
                        user = User.query.get(calendar.user_id)
                        if user and user.email:
                            try:
                                hours_late = int(time_since_scheduled // 60)
                                mins_late = int(time_since_scheduled % 60)
                                late_text = f"{hours_late}h {mins_late}m" if hours_late > 0 else f"{mins_late} minutes"
                                
                                msg = Message(
                                    subject=f"⚠️ Missed Post Alert - {post.topic}",
                                    recipients=[user.email],
                                    html=f"""
                                    <div style="font-family:Inter,sans-serif;max-width:600px;margin:auto;padding:32px;background:#fff5f5;border-radius:12px;">
                                      <h2 style="color:#dc2626;margin-bottom:16px;">⚠️ You Missed a Scheduled Post</h2>
                                      <p style="color:#7f1d1d;font-size:15px;">You scheduled this post for <strong>{post.post_date.strftime('%B %d, %Y')} at {post.post_time}</strong>.</p>
                                      <p style="color:#dc2626;font-weight:600;font-size:16px;">⏰ It's been <strong>{late_text}</strong> since the scheduled time.</p>
                                      
                                      <div style="background:#fef2f2;padding:20px;border-radius:8px;border-left:4px solid #dc2626;margin:20px 0;">
                                        <div style="display:flex;align-items:center;margin-bottom:12px;">
                                          <span style="background:#dc2626;color:white;padding:4px 12px;border-radius:20px;font-size:12px;font-weight:600;">{post.post_type}</span>
                                        </div>
                                        <h3 style="margin:0 0 8px 0;color:#dc2626;font-size:18px;">{post.topic}</h3>
                                        <p style="color:#991b1b;margin:0;line-height:1.6;">{post.idea}</p>
                                      </div>
                                      
                                      <div style="margin:24px 0;">
                                        <a href="{url_for('view_smart_calendar', calendar_id=calendar.id, _external=True)}"
                                           style="display:inline-block;padding:14px 28px;background:#dc2626;color:#fff;border-radius:8px;text-decoration:none;font-weight:600;font-size:15px;">
                                          🚀 Create This Post Now
                                        </a>
                                      </div>
                                      
                                      <div style="background:#fef9c3;padding:16px;border-radius:8px;margin:20px 0;">
                                        <p style="color:#854d0e;margin:0;font-size:14px;line-height:1.6;">
                                          <strong>💡 Quick Recovery:</strong> Click "Recovery Post" in your calendar to generate a quick version you can post right away.
                                        </p>
                                      </div>
                                      
                                      <p style="color:#999;font-size:13px;margin-top:24px;border-top:1px solid #fecaca;padding-top:16px;">
                                        You'll keep receiving these reminders every 15 minutes until you mark the post as completed or posted.<br>
                                        📅 Calendar: <strong>{calendar.title}</strong>
                                      </p>
                                    </div>"""
                                )
                                mail.send(msg)
                                logging.info(f"✅ Sent recovery email for missed post {post.id} ({late_text} late)")
                                
                            except Exception as e:
                                logging.error(f"❌ Error sending recovery email for post {post.id}: {e}")
                                
            except Exception as e:
                logging.error(f"❌ Error processing missed post {post.id}: {e}")
                continue


def init_scheduler(app, db, mail, SmartCalendar, ScheduledPost, User):

    scheduler = BackgroundScheduler()

    scheduler.add_job(
        func=send_post_reminders,
        trigger='interval',
        minutes=5,
        args=[app, db, mail, SmartCalendar, ScheduledPost, User],
        id='post_reminders',
        replace_existing=True
    )

    scheduler.add_job(
        func=send_recovery_reminders,
        trigger='interval',
        minutes=15,
        args=[app, db, mail, SmartCalendar, ScheduledPost, User],
        id='recovery_reminders',
        replace_existing=True
    )

    scheduler.add_job(
        func=update_post_statuses,
        trigger='interval',
        minutes=5,
        args=[app, db, ScheduledPost],
        id='status_updater',
        replace_existing=True
    )
    
    scheduler.start()
    logging.info("=" * 70)
    logging.info("✅ EMAIL SCHEDULER STARTED")
    logging.info("=" * 70)
    logging.info("📧 Job 1: Post reminders (1 hour before) - Every 5 minutes")
    logging.info("⚠️  Job 2: Recovery emails (missed posts) - Every 15 minutes")
    logging.info("🔄 Job 3: Auto-update post statuses - Every 5 minutes")
    logging.info("=" * 70)
    
    return scheduler