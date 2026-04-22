import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import db, User, Vehicle, Feedback, Response

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_super_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///feedback_system.db'
app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'uploads') if app.static_folder else 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'index'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def is_high_risk(vehicle):
    if len(vehicle.feedbacks) >= 3:
        avg = sum(f.rating for f in vehicle.feedbacks) / len(vehicle.feedbacks)
        if avg < 2.5:
            return True
    return False

# --- Public Routes ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search')
def search():
    query = request.args.get('q')
    if query:
        vehicle = Vehicle.query.filter_by(registration_number=query.upper()).first()
        if vehicle:
            # We pass is_high_risk check down to template via a helper flag or calculate in template
            high_risk = is_high_risk(vehicle)
            return render_template('search.html', vehicle=vehicle, high_risk=high_risk, is_high_risk=is_high_risk)
        else:
            flash("Vehicle record not found. Please verify the registration number.", "error")
            
    # Default: Show global ledger
    all_feedbacks = Feedback.query.order_by(Feedback.date.desc()).all()
    return render_template('search.html', all_feedbacks=all_feedbacks, is_high_risk=is_high_risk)

@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        # 1-3. Vehicle Details
        category = request.form.get('category')
        v_type = request.form.get('type')
        reg_num = request.form.get('vehicle_number').upper()
        
        # 4. User Details
        name = request.form.get('name')
        mobile = request.form.get('mobile')
        
        # 5. OTP
        otp = request.form.get('otp')
        if otp != "1234":
            flash("Verification failed. Invalid OTP code provided.", "error")
            return redirect(url_for('submit'))
            
        # 6-8. Feedback Details
        issue = request.form.get('issue')
        rating = request.form.get('rating')
        location = request.form.get('location')
        date_str = request.form.get('incident_date')
        
        try:
            incident_date = datetime.strptime(date_str, "%Y-%m-%d") if date_str else datetime.utcnow()
        except ValueError:
            incident_date = datetime.utcnow()
        
        # Vehicle Logic: Find or Create
        vehicle = Vehicle.query.filter_by(registration_number=reg_num).first()
        if not vehicle:
            vehicle = Vehicle(registration_number=reg_num, type=v_type, category=category)
            db.session.add(vehicle)
            db.session.commit()
            
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                unique_filename = f"{vehicle.id}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))
                image_path = f"uploads/{unique_filename}"
                
        new_feedback = Feedback(
            vehicle_id=vehicle.id,
            submitter_name=name,
            submitter_mobile=mobile,
            issue_description=issue,
            rating=int(rating),
            location=location,
            date=incident_date,
            image_path=image_path
        )
        db.session.add(new_feedback)
        db.session.commit()
        
        return render_template('success.html')

    return render_template('submit.html')


# --- Auth Routes ---
@login_manager.unauthorized_handler
def unauthorized():
    flash("Please authenticate through your respective portal to access this area.", "warning")
    return redirect(url_for('index'))

@app.route('/login/owner', methods=['GET', 'POST'])
def login_owner():
    if current_user.is_authenticated:
        return redirect(url_for('owner_dashboard'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email, role='owner').first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('owner_dashboard'))
        flash("Invalid Contractor credentials.", "error")
        
    return render_template('login_owner.html')

@app.route('/login/admin', methods=['GET', 'POST'])
def login_admin():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email, role='admin').first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('admin_dashboard'))
        flash("Invalid Authority credentials.", "error")
        
    return render_template('login_admin.html')

@app.route('/register/owner', methods=['GET', 'POST'])
def register_owner():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        contact = request.form.get('contact')
        
        if User.query.filter_by(email=email).first():
            flash("Account with this email already exists.", "error")
            return redirect(url_for('register_owner'))
            
        new_user = User(
            email=email,
            contact=contact,
            password_hash=generate_password_hash(password),
            role='owner'
        )
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful. You may now login.", "success")
        return redirect(url_for('login_owner'))
        
    return render_template('register_owner.html')

@app.route('/register/admin', methods=['GET', 'POST'])
def register_admin():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if User.query.filter_by(email=email).first():
            flash("Account with this email already exists.", "error")
            return redirect(url_for('register_admin'))
            
        new_user = User(
            username=name,
            email=email,
            password_hash=generate_password_hash(password),
            role='admin'
        )
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful. You may now login.", "success")
        return redirect(url_for('login_admin'))
        
    return render_template('register_admin.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# --- Owner Routes ---
@app.route('/owner', methods=['GET', 'POST'])
@login_required
def owner_dashboard():
    if current_user.role != 'owner':
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        # Add vehicle flow
        reg_num = request.form.get('vehicle_number').upper()
        category = request.form.get('category')
        v_type = request.form.get('type')
        
        # Check if vehicle exists (maybe someone filed a report before owner claimed it)
        vehicle = Vehicle.query.filter_by(registration_number=reg_num).first()
        if vehicle:
            if vehicle.owner_id:
                flash("Vehicle is already registered to an owner.", "error")
            else:
                vehicle.owner_id = current_user.id
                db.session.commit()
                flash("Vehicle claimed successfully.", "success")
        else:
            vehicle = Vehicle(registration_number=reg_num, type=v_type, category=category, owner_id=current_user.id)
            db.session.add(vehicle)
            db.session.commit()
            flash("Vehicle registered successfully.", "success")
        return redirect(url_for('owner_dashboard'))
        
    vehicles = Vehicle.query.filter_by(owner_id=current_user.id).all()
    return render_template('owner_dashboard.html', vehicles=vehicles)

@app.route('/owner/respond/<int:feedback_id>', methods=['POST'])
@login_required
def owner_respond(feedback_id):
    if current_user.role != 'owner':
        return redirect(url_for('index'))
    feedback = Feedback.query.get_or_404(feedback_id)
    if feedback.vehicle.owner_id != current_user.id:
        flash("Unauthorized access attempt documented.", "error")
        return redirect(url_for('owner_dashboard'))
        
    message = request.form.get('message')
    if message:
        response = Response(feedback_id=feedback.id, owner_id=current_user.id, message=message)
        feedback.status = "Responded"
        db.session.add(response)
        db.session.commit()
        flash("Official response logged successfully.", "success")
    return redirect(url_for('owner_dashboard'))

@app.route('/owner/vehicle/edit/<int:vehicle_id>', methods=['POST'])
@login_required
def owner_edit_vehicle(vehicle_id):
    if current_user.role != 'owner':
        return redirect(url_for('index'))
    
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    if vehicle.owner_id != current_user.id:
        flash("Unauthorized access attempt documented.", "error")
        return redirect(url_for('owner_dashboard'))
        
    reg_num = request.form.get('vehicle_number')
    category = request.form.get('category')
    v_type = request.form.get('type')
    
    if reg_num:
        vehicle.registration_number = reg_num.upper()
    if category:
        vehicle.category = category
    if v_type:
        vehicle.type = v_type
        
    db.session.commit()
    flash("Vehicle details updated successfully.", "success")
    return redirect(url_for('owner_dashboard'))

# --- Admin Routes ---
@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        return redirect(url_for('index'))
        
    # Filters
    f_reg = request.args.get('reg')
    f_loc = request.args.get('loc')
    f_rating = request.args.get('rating')
    
    query = Feedback.query
    if f_reg:
        query = query.join(Vehicle).filter(Vehicle.registration_number.ilike(f'%{f_reg}%'))
    if f_loc:
        query = query.filter(Feedback.location.ilike(f'%{f_loc}%'))
    if f_rating:
        query = query.filter(Feedback.rating == int(f_rating))
        
    feedbacks = query.order_by(Feedback.date.desc()).all()
    vehicles = Vehicle.query.all()
    
    # Reports analytics
    total_complaints = len(Feedback.query.all())
    avg_rating = sum(f.rating for f in Feedback.query.all()) / total_complaints if total_complaints > 0 else 0
    
    # Calculate problem vehicles (low rating or high count)
    problem_vehicles = [v for v in vehicles if is_high_risk(v)]
    
    return render_template('admin_dashboard.html', 
                           feedbacks=feedbacks, 
                           vehicles=vehicles,
                           total_complaints=total_complaints,
                           avg_rating=round(avg_rating, 1),
                           problem_vehicles=problem_vehicles,
                           is_high_risk=is_high_risk)

@app.route('/admin/action/<int:feedback_id>', methods=['POST'])
@login_required
def admin_action(feedback_id):
    if current_user.role != 'admin':
        return redirect(url_for('index'))
    action = request.form.get('action')
    feedback = Feedback.query.get_or_404(feedback_id)
    
    if action == 'resolve':
        feedback.status = 'Resolved'
        db.session.commit()
        flash(f"Feedback #{feedback.id} marked as Resolved.", "success")
    elif action == 'investigate':
        feedback.status = 'Under Investigation'
        db.session.commit()
        flash(f"Feedback #{feedback.id} marked Under Investigation.", "info")
    elif action == 'delete':
        db.session.delete(feedback)
        db.session.commit()
        flash(f"Feedback #{feedback.id} deleted (Fake).", "success")
        
    return redirect(url_for('admin_dashboard'))

def auto_init_db():
    if User.query.first():
        return
        
    admin = User(username='admin', email='admin@gov.in', password_hash=generate_password_hash('admin123'), role='admin')
    owner = User(username='owner', email='owner@fleet.com', password_hash=generate_password_hash('owner123'), role='owner', contact='9999999999')
    db.session.add_all([admin, owner])
    db.session.commit()
    
    v1 = Vehicle(registration_number='AP01AB1234', type='Bus', category='Government', owner_id=admin.id)
    v2 = Vehicle(registration_number='KA05CD5678', type='Car', category='Private', owner_id=owner.id)
    v3 = Vehicle(registration_number='MH12EF9012', type='Truck', category='Private', owner_id=owner.id)
    db.session.add_all([v1, v2, v3])
    db.session.commit()

    # Make v3 a high-risk vehicle
    f1 = Feedback(vehicle_id=v1.id, submitter_name='Ramesh K.', submitter_mobile='9876543210', issue_description='The bus was overcrowded but on time.', rating=3, location='Shivaji Terminus', date=datetime.utcnow() - timedelta(days=2))
    f2 = Feedback(vehicle_id=v3.id, submitter_name='Amit S.', submitter_mobile='6543210987', issue_description='Truck parked illegally blocking the main intersection.', rating=1, location='City Center Cross', date=datetime.utcnow() - timedelta(hours=2))
    f3 = Feedback(vehicle_id=v3.id, submitter_name='Vijay M.', submitter_mobile='9871236540', issue_description='Aggressive driving, nearly hit my car.', rating=1, location='Highway 45', date=datetime.utcnow() - timedelta(days=1))
    f4 = Feedback(vehicle_id=v3.id, submitter_name='Sara L.', submitter_mobile='8889997776', issue_description='Spilling gravel over the road.', rating=2, location='Industrial Park', date=datetime.utcnow() - timedelta(days=3))
    
    fo = Feedback(vehicle_id=v2.id, submitter_name='Priya T.', submitter_mobile='7654321098', issue_description='The cab driver was speeding.', rating=2, location='NH-44 Toll Plaza', date=datetime.utcnow() - timedelta(hours=5))
    
    db.session.add_all([f1, f2, f3, f4, fo])
    db.session.commit()
    
    r1 = Response(feedback_id=fo.id, owner_id=owner.id, message='Thank you for reporting. We suspended the driver. Safety is our priority.', timestamp=datetime.utcnow())
    fo.status = 'Resolved'
    db.session.add(r1)
    db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        auto_init_db()
    app.run(debug=True)
