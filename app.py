from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import db, User, Note, Feedback
import os
import random
import PyPDF2

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///notes.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'ppt', 'pptx'}

db.init_app(app)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

with app.app_context():
    db.create_all()

# HOME ROUTE (Naya Add Kiya Hai)
@app.route('/')
def home():
    # Website khulte hi user ko login page par bhej dega
    return redirect(url_for('login'))

# AUTHENTICATION ROUTES

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///notes.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'ppt', 'pptx'}

db.init_app(app)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

with app.app_context():
    db.create_all()

# MOCK OTP SENDER (File System)
def send_otp(mobile_no):
    otp = str(random.randint(100000, 999999))
    
    # Terminal mein print karne ke bajaye ek file mein likh rahe hain
    with open("mock_otp.txt", "w") as file:
        file.write(f"MOCK SMS SENT TO: {mobile_no}\n")
        file.write(f"OTP CODE: {otp}\n")
        
    return otp

@app.route('/')
def home():
    return redirect(url_for('login'))

# REGISTRATION & OTP VERIFICATION 
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        mobile = request.form['mobile']
        password = request.form['password']

        # Check if user already exists
        if User.query.filter_by(mobile=mobile).first():
            return "This Mobile Number is already registerd...!"
        

        # Generate OTP aur session me save.
        otp = send_otp(mobile)
        session['temp_user'] = {
            'username': username,
            'mobile': mobile,
            'password': generate_password_hash(password, method='pbkdf2:sha256'),
            'otp': otp
        }
        return redirect(url_for('verify_otp'))
        
    return render_template('register.html')

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if 'temp_user' not in session:
        return redirect(url_for('register'))
        
    if request.method == 'POST':
        user_otp = request.form['otp']
        temp_data = session['temp_user']
        
        if user_otp == temp_data['otp']: # OTP Match ho gaya
            new_user = User(username=temp_data['username'], mobile=temp_data['mobile'], password=temp_data['password'])
            db.session.add(new_user)
            db.session.commit()
            session.pop('temp_user', None) # Data clear.
            return redirect(url_for('login'))
        else:
            return "Galat OTP! Kripya dobara try karein."
            
    return render_template('verify_otp.html')

# LOGIN 
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first() 
        if user and check_password_hash(user.password, request.form['password']):
            session['user_id'] = user.id
            return redirect(url_for('dashboard'))
        else:
            return "Invalid Username or Password"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

# FORGOT PASSWORD
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        mobile = request.form['mobile']
        user = User.query.filter_by(mobile=mobile).first()
        
        if user:
            otp = send_otp(mobile)
            session['reset_mobile'] = mobile
            session['reset_otp'] = otp
            return redirect(url_for('reset_password'))
        else:
            return "Account nahi mila!"
            
    return render_template('forgot_password.html')

@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if 'reset_mobile' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        user_otp = request.form['otp']
        new_password = request.form['new_password']
        
        if user_otp == session['reset_otp']:
            user = User.query.filter_by(mobile=session['reset_mobile']).first()
            user.password = generate_password_hash(new_password, method='pbkdf2:sha256')
            db.session.commit()
            
            session.pop('reset_mobile', None)
            session.pop('reset_otp', None)
            return redirect(url_for('login'))
        else:
            return "Galat OTP!"
            
    return render_template('reset_password.html')

# FILE MANAGEMENT ROUTES
@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session: 
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        file = request.files['note_file']
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_ext = filename.rsplit('.', 1)[1].lower()
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            
            new_note = Note(title=request.form['title'], filename=filename, file_type=file_ext, user_id=session['user_id'])
            db.session.add(new_note)
            db.session.commit()
            
    notes = Note.query.all()
    return render_template('dashboard.html', notes=notes)

# FACIAL FEEDBACK API
@app.route('/api/feedback', methods=['POST'])
def save_feedback():
    data = request.json
    new_feedback = Feedback(note_id=data['note_id'], user_id=session['user_id'], emotion=data['emotion'])
    db.session.add(new_feedback)
    db.session.commit()
    return jsonify({"status": "success"})

# --- VIEW NOTE ROUTE ---
@app.route('/view_note/<int:note_id>')
def view_note(note_id):
    if 'user_id' not in session: 
        return redirect(url_for('login'))
    
    note = Note.query.get_or_404(note_id)
    
    # AI Audio ke liye PDF se text nikalna
    extracted_text = "Sorry, currently AI audio is only supported for PDF files."
    if note.file_type == 'pdf':
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], note.filename)
        try:
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                # Memory bachane ke liye sirf shuruwat ke 5 pages read karenge
                for page in reader.pages[:5]:
                    if page.extract_text():
                        text += page.extract_text() + " "
                
                # Agar text mil gaya toh usko set karo
                if text.strip():
                    extracted_text = text.replace('\n', ' ')
                else:
                    extracted_text = "This PDF seems to be an image. Text cannot be read."
        except Exception as e:
            extracted_text = "Error reading PDF text."

    return render_template('view_note.html', note=note, extracted_text=extracted_text)
# VIEW FEEDBACK / ANALYTICS ROUTE
@app.route('/analytics/<int:note_id>')
def analytics(note_id):
    if 'user_id' not in session: 
        return redirect(url_for('login'))
    
    note = Note.query.get_or_404(note_id)
    # Is note ke saare feedback database se nikalega.
    feedbacks = Feedback.query.filter_by(note_id=note_id, user_id=session['user_id']).order_by(Feedback.timestamp.desc()).all()
    
    return render_template('analytics.html', note=note, feedbacks=feedbacks)
if __name__ == '__main__':
    app.run(debug=True)