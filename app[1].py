"""
KRISHI MITRA 360° - Main Application Entrypoint & Backend Routing
Team: BhoomiByte | Small-Farm Planning & Market Assistant
"""

import os
import json
from datetime import datetime, date, timedelta
from flask import (
    Flask, render_template, request, redirect, url_for, flash,
    session, jsonify, g
)
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

load_dotenv()

from config import Config
from models import (
    db, User, FarmerProfile, Farm, CropRecommendation, DiseaseScan,
    WeatherRecord, SoilRecord, MarketPrice, FarmingTask, Livestock,
    Expense, CommunityPost, CommunityReply, Notification, GovernmentScheme,
    FarmCropRecord, CropPlan, InputPlan, MarketComparisonRecord,
    SellingDecision, HarvestSaleRecord, FarmMemoryLog
)
from database import init_db
from ai_models.crop_advisor import recommend_crops
from ai_models.disease_scanner import analyze_crop_image
from ai_models.chatbot_nlp import process_farmer_query
from services.weather_service import get_weather_data, KARNATAKA_DISTRICTS
from services.market_service import get_all_market_prices, get_commodity_comparison, compare_selling_options
from services.farm_memory import get_farm_context, record_memory_event, get_planning_history
from services.i18n import t, tr, get_current_lang
from agents.orchestrator import run_farm_assistant_workflow
from agents.financial_record_agent import compute_financial_summary

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Initialize database
db.init_app(app)
init_db(app)

# Helper: Authentication decorator
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('ದಯವಿಟ್ಟು ಲಾಗಿನ್ ಮಾಡಿ / Please login to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Access restricted to BhoomiByte Administrators.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Context processor for global templates variables
@app.context_processor
def inject_global_data():
    current_user = None
    unread_notifications = []
    preferred_lang = get_current_lang()

    if 'user_id' in session:
        current_user = db.session.get(User, session['user_id'])
        if current_user:
            unread_notifications = Notification.query.filter_by(
                user_id=current_user.id, is_read=False
            ).order_by(Notification.created_at.desc()).limit(5).all()

    return {
        'current_user': current_user,
        'unread_notifications': unread_notifications,
        'preferred_lang': preferred_lang,
        't': t,
        'tr': tr,
        'now': datetime.now(),
        'karnataka_districts': list(KARNATAKA_DISTRICTS.keys())
    }

# Language switcher
@app.route('/set-language/<lang>')
def set_language(lang):
    if lang in ['kn', 'en', 'hi', 'ml', 'ta', 'te', 'tcy', 'kok']:
        session['lang'] = lang
        if 'user_id' in session:
            u = db.session.get(User, session['user_id'])
            if u:
                u.preferred_language = lang
                db.session.commit()
    return redirect(request.referrer or url_for('index'))


# -----------------------------------------------------------------------------
# 1. LANDING PAGE
# -----------------------------------------------------------------------------
@app.route('/')
def index():
    weather_sample = get_weather_data("Mandya")
    market_sample = get_all_market_prices()
    top_schemes = GovernmentScheme.query.limit(3).all()
    return render_template(
        'index.html',
        weather=weather_sample,
        market=market_sample,
        top_schemes=top_schemes
    )


# -----------------------------------------------------------------------------
# 2. AUTHENTICATION (Register, Login, Logout, Forgot Password)
# -----------------------------------------------------------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '')
        district = request.form.get('district', 'Mandya')
        taluk = request.form.get('taluk', '')
        village = request.form.get('village', '')
        land_size = float(request.form.get('land_size', 2.0))
        primary_crops = request.form.get('primary_crops', 'Ragi, Paddy')
        preferred_lang = request.form.get('preferred_language', 'kn')

        if not full_name or not phone or not username or not password:
            flash('All mandatory fields must be filled.', 'danger')
            return redirect(url_for('register'))

        if User.query.filter((User.phone == phone) | (User.username == username)).first():
            flash('Phone number or username already registered. Please login.', 'warning')
            return redirect(url_for('login'))

        new_user = User(
            full_name=full_name,
            phone=phone,
            username=username,
            role='farmer',
            preferred_language=preferred_lang
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        # Create Profile & Default Farm
        profile = FarmerProfile(
            user_id=new_user.id,
            district=district,
            taluk=taluk,
            village=village,
            landholding_acres=land_size,
            primary_crops=primary_crops
        )
        farm = Farm(
            user_id=new_user.id,
            farm_name=f"{full_name}'s Farm",
            land_size_acres=land_size,
            soil_type="Red Loamy"
        )
        # Create Welcome notification
        note = Notification(
            user_id=new_user.id,
            title="ಸ್ವಾಗತ / Welcome to Krishi Mitra 360°!",
            message="Your smart digital farming journey begins. Explore crop advice, disease scanner and market rates.",
            category="general",
            link_url="/dashboard"
        )
        db.session.add_all([profile, farm, note])
        db.session.commit()

        flash('ಖಾತೆ ಯಶಸ್ವಿಯಾಗಿ ರಚನೆಯಾಗಿದೆ! Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()  # phone or username
        password = request.form.get('password', '')

        user = User.query.filter(
            (User.username == identifier.lower()) | (User.phone == identifier)
        ).first()

        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['full_name'] = user.full_name
            session['role'] = user.role
            session['lang'] = user.preferred_language or 'kn'

            flash(f"ನಮಸ್ಕಾರ, {user.full_name}! ಲಾಗಿನ್ ಯಶಸ್ವಿಯಾಗಿದೆ.", 'success')
            next_url = request.args.get('next')
            if user.role == 'admin':
                return redirect(next_url or url_for('admin_dashboard'))
            return redirect(next_url or url_for('dashboard'))
        else:
            flash('ಅಮಾನ್ಯ ವಿವರಗಳು! Invalid phone/username or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('ಯಶಸ್ವಿಯಾಗಿ ನಿರ್ಗಮಿಸಲಾಗಿದೆ. Successfully logged out.', 'info')
    return redirect(url_for('index'))


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        new_password = request.form.get('new_password', '')
        user = User.query.filter_by(phone=phone).first()
        if user:
            user.set_password(new_password)
            db.session.commit()
            flash('ಪಾಸ್‌ವರ್ಡ್ ಯಶಸ್ವಿಯಾಗಿ ಬದಲಾಗಿದೆ! Password updated successfully. Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('ಈ ಮೊಬೈಲ್ ಸಂಖ್ಯೆ ನೋಂದಣಿಯಾಗಿಲ್ಲ. Phone number not found.', 'danger')
    return render_template('forgot_password.html')


# -----------------------------------------------------------------------------
# 3. FARMER DASHBOARD
# -----------------------------------------------------------------------------
@app.route('/dashboard')
@login_required
def dashboard():
    user = db.session.get(User, session['user_id'])
    profile = user.profile or FarmerProfile.query.filter_by(user_id=user.id).first()
    district = profile.district if profile else "Mandya"

    weather = get_weather_data(district)
    tasks = FarmingTask.query.filter_by(user_id=user.id).order_by(FarmingTask.due_date.asc()).limit(4).all()
    recent_scans = DiseaseScan.query.filter_by(user_id=user.id).order_by(DiseaseScan.created_at.desc()).limit(3).all()
    recommendation = CropRecommendation.query.filter_by(user_id=user.id).order_by(CropRecommendation.created_at.desc()).first()
    rec_crops = json.loads(recommendation.recommendations_json) if recommendation else []
    
    market_summary = get_all_market_prices(district_filter=district)
    if not market_summary['items']:
        market_summary = get_all_market_prices()  # fallback to all mandis

    # Expense summary (clearly distinguishing actual recorded vs estimates)
    expenses = Expense.query.filter_by(user_id=user.id).all()
    total_income = sum(e.amount for e in expenses if e.transaction_type == 'Income' and not e.is_estimate)
    total_expense = sum(e.amount for e in expenses if e.transaction_type == 'Expense' and not e.is_estimate)
    net_profit = total_income - total_expense

    livestock_count = Livestock.query.filter_by(user_id=user.id).count()
    suggested_task_count = FarmingTask.query.filter_by(user_id=user.id, status='Suggested', is_completed=False).count()
    active_crops = FarmCropRecord.query.filter_by(user_id=user.id, status='Active').all()
    latest_selling_decision = SellingDecision.query.filter_by(user_id=user.id).order_by(SellingDecision.created_at.desc()).first()

    return render_template(
        'dashboard.html',
        user=user,
        profile=profile,
        weather=weather,
        tasks=tasks,
        recent_scans=recent_scans,
        rec_crops=rec_crops[:2],
        market_items=market_summary['items'][:4],
        total_income=total_income,
        total_expense=total_expense,
        net_profit=net_profit,
        livestock_count=livestock_count,
        suggested_task_count=suggested_task_count,
        active_crops=active_crops,
        latest_selling_decision=latest_selling_decision
    )


# -----------------------------------------------------------------------------
# 4. AI CROP ADVISOR
# -----------------------------------------------------------------------------
@app.route('/crop-advisor', methods=['GET', 'POST'])
@login_required
def crop_advisor():
    user = db.session.get(User, session['user_id'])
    profile = user.profile
    default_district = profile.district if profile else "Mandya"
    default_land = profile.landholding_acres if profile else 3.0

    recommendations = None
    input_data = {
        'location': default_district,
        'soil_type': 'Red Loamy',
        'soil_ph': 6.5,
        'n_val': 65,
        'p_val': 35,
        'k_val': 40,
        'land_size': default_land,
        'season': 'Kharif',
        'water_availability': 'Moderate'
    }

    if request.method == 'POST':
        input_data['location'] = request.form.get('location', default_district)
        input_data['soil_type'] = request.form.get('soil_type', 'Red Loamy')
        input_data['soil_ph'] = float(request.form.get('soil_ph', 6.5))
        input_data['n_val'] = request.form.get('n_val')
        input_data['p_val'] = request.form.get('p_val')
        input_data['k_val'] = request.form.get('k_val')
        input_data['land_size'] = float(request.form.get('land_size', default_land))
        input_data['season'] = request.form.get('season', 'Kharif')
        input_data['water_availability'] = request.form.get('water_availability', 'Moderate')

        recommendations = recommend_crops(
            location=input_data['location'],
            soil_type=input_data['soil_type'],
            soil_ph=input_data['soil_ph'],
            n_val=input_data['n_val'],
            p_val=input_data['p_val'],
            k_val=input_data['k_val'],
            land_size=input_data['land_size'],
            season=input_data['season'],
            water_source=input_data['water_availability']
        )

        # Save to database
        crop_rec = CropRecommendation(
            user_id=user.id,
            location=input_data['location'],
            soil_type=input_data['soil_type'],
            soil_ph=input_data['soil_ph'],
            n_value=float(input_data['n_val']) if input_data['n_val'] else None,
            p_value=float(input_data['p_val']) if input_data['p_val'] else None,
            k_value=float(input_data['k_val']) if input_data['k_val'] else None,
            land_size=input_data['land_size'],
            season=input_data['season'],
            water_availability=input_data['water_availability'],
            recommendations_json=json.dumps(recommendations)
        )
        db.session.add(crop_rec)
        db.session.commit()
        flash('AI ಬೆಳೆ ಶಿಫಾರಸು ಯಶಸ್ವಿಯಾಗಿ ಸಿದ್ಧವಾಗಿದೆ! Crop recommendations generated.', 'success')

    # Load history
    history = CropRecommendation.query.filter_by(user_id=user.id).order_by(CropRecommendation.created_at.desc()).limit(5).all()

    return render_template(
        'crop_advisor.html',
        input_data=input_data,
        recommendations=recommendations,
        history=history
    )


# -----------------------------------------------------------------------------
# 5. AI DISEASE SCANNER
# -----------------------------------------------------------------------------
@app.route('/disease-scanner', methods=['GET', 'POST'])
@login_required
def disease_scanner():
    user = db.session.get(User, session['user_id'])
    scan_result = None

    if request.method == 'POST':
        crop_name = request.form.get('crop_name', 'Tomato')
        file = request.files.get('leaf_image')

        if not file or file.filename == '':
            flash('ದಯವಿಟ್ಟು ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ / Please upload a leaf photo.', 'warning')
            return redirect(url_for('disease_scanner'))

        if file and allowed_file(file.filename):
            filename = f"scan_{user.id}_{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)

            # Computer vision image analysis
            scan_result = analyze_crop_image(file_path, crop_hint=crop_name)

            if scan_result.get('success'):
                # Save scan record
                new_scan = DiseaseScan(
                    user_id=user.id,
                    crop_name=crop_name,
                    image_path=filename,
                    detected_disease=scan_result['detected_disease'],
                    confidence_score=scan_result['confidence_score'],
                    severity=scan_result['severity'],
                    symptoms=scan_result['symptoms'],
                    chemical_treatment=scan_result['chemical_treatment'],
                    organic_treatment=scan_result['organic_treatment'],
                    prevention_tips=scan_result['prevention_tips'],
                    expert_consulted=False
                )
                db.session.add(new_scan)
                db.session.commit()
                scan_result['db_id'] = new_scan.id
                flash('ರೋಗ ಪರೀಕ್ಷೆ ಪೂರ್ಣಗೊಂಡಿದೆ! Crop health screening completed.', 'success')
            else:
                flash(f"Scanning failed: {scan_result.get('error')}", 'danger')

    scans = DiseaseScan.query.filter_by(user_id=user.id).order_by(DiseaseScan.created_at.desc()).all()
    return render_template('disease_scanner.html', scan_result=scan_result, scans=scans)


@app.route('/api/consult-expert/<int:scan_id>', methods=['POST'])
@login_required
def consult_expert(scan_id):
    scan = DiseaseScan.query.get_or_404(scan_id)
    scan.expert_consulted = True
    
    # Notify expert users
    note = Notification(
        user_id=session['user_id'],
        title="Expert Consultation Requested",
        message=f"Your request for '{scan.detected_disease}' has been forwarded to UAS Bangalore KVK scientists.",
        category="disease",
        link_url="/disease-scanner"
    )
    db.session.add(note)
    db.session.commit()
    return jsonify({"success": True, "message": "Consultation request dispatched to KVK Agricultural Extension Scientists."})


# -----------------------------------------------------------------------------
# 6. WEATHER ASSISTANT
# -----------------------------------------------------------------------------
@app.route('/api/location-weather')
@login_required
def location_weather():
    """Return reverse-geocoded address (when configured) and live weather for GPS coordinates."""
    import requests
    try:
        lat = float(request.args.get('lat', ''))
        lon = float(request.args.get('lon', ''))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError('Coordinates out of range')
    except (TypeError, ValueError):
        return jsonify({'success': False, 'error': 'Valid latitude and longitude are required.'}), 400

    result = {'success': True, 'latitude': lat, 'longitude': lon, 'address': None, 'weather': None}
    maps_key = app.config.get('GOOGLE_MAPS_API_KEY', '')
    if maps_key:
        try:
            geo = requests.get('https://maps.googleapis.com/maps/api/geocode/json',
                               params={'latlng': f'{lat},{lon}', 'key': maps_key}, timeout=10).json()
            if geo.get('status') == 'OK' and geo.get('results'):
                result['address'] = geo['results'][0].get('formatted_address')
            elif geo.get('status') not in ('ZERO_RESULTS',):
                result['geocoding_note'] = f"Google Geocoding: {geo.get('status', 'unknown status')}"
        except requests.RequestException:
            result['geocoding_note'] = 'Address lookup is temporarily unavailable.'

    try:
        wx = requests.get('https://api.open-meteo.com/v1/forecast', params={
            'latitude': lat, 'longitude': lon,
            'current': 'temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,rain,weather_code,wind_speed_10m',
            'daily': 'temperature_2m_max,temperature_2m_min,precipitation_probability_max',
            'timezone': 'auto', 'forecast_days': 5
        }, timeout=12)
        wx.raise_for_status()
        data = wx.json()
        result['weather'] = {'current': data.get('current', {}), 'daily': data.get('daily', {})}
    except requests.RequestException:
        result['weather_note'] = 'Live weather service is temporarily unavailable.'
    return jsonify(result)


@app.route('/weather')
@login_required
def weather():
    user = db.session.get(User, session['user_id'])
    profile = user.profile
    default_district = profile.district if profile else "Mandya"
    selected_district = request.args.get('district', default_district)

    weather_data = get_weather_data(selected_district)
    return render_template('weather.html', weather=weather_data, selected_district=selected_district, google_maps_api_key=app.config.get('GOOGLE_MAPS_API_KEY', ''))


# -----------------------------------------------------------------------------
# 7. SOIL AND FERTILIZER GUIDE
# -----------------------------------------------------------------------------
@app.route('/soil-guide', methods=['GET', 'POST'])
@login_required
def soil_guide():
    user = db.session.get(User, session['user_id'])
    soil_record = SoilRecord.query.filter_by(user_id=user.id).order_by(SoilRecord.test_date.desc()).first()

    calc_result = None
    if request.method == 'POST':
        crop = request.form.get('target_crop', 'Ragi')
        area = float(request.form.get('area_acres', 1.0))
        organic_pref = request.form.get('organic_preference', 'integrated')

        # NPK Fertilizer calculation per acre
        # Standards: Ragi N:P:K = 50:40:25 kg/acre; Paddy = 60:30:30; Sugarcane = 100:50:50
        dosages = {
            "Ragi": {"n": 40, "p": 25, "k": 20, "urea": 65, "dap": 55, "mop": 35, "fym_tonnes": 4.0},
            "Paddy": {"n": 50, "p": 25, "k": 25, "urea": 85, "dap": 55, "mop": 42, "fym_tonnes": 5.0},
            "Sugarcane": {"n": 100, "p": 50, "k": 50, "urea": 160, "dap": 110, "mop": 85, "fym_tonnes": 10.0},
            "Tomato": {"n": 60, "p": 45, "k": 50, "urea": 95, "dap": 98, "mop": 85, "fym_tonnes": 8.0},
            "Maize": {"n": 60, "p": 30, "k": 25, "urea": 100, "dap": 65, "mop": 42, "fym_tonnes": 4.0}
        }
        ref = dosages.get(crop, dosages["Ragi"])

        calc_result = {
            "crop": crop,
            "area": area,
            "organic_preference": organic_pref,
            "urea_kg": round(ref["urea"] * area, 1),
            "dap_kg": round(ref["dap"] * area, 1),
            "mop_kg": round(ref["mop"] * area, 1),
            "fym_tonnes": round(ref["fym_tonnes"] * area, 1),
            "vermicompost_kg": round(500 * area, 1),
            "jeevamrutha_litres": round(200 * area, 1),
            "neem_cake_kg": round(150 * area, 1)
        }

    return render_template('soil_guide.html', soil_record=soil_record, calc_result=calc_result)


# -----------------------------------------------------------------------------
# 8. MARKET CONNECT
# -----------------------------------------------------------------------------
@app.route('/market-connect')
@login_required
def market_connect():
    user = db.session.get(User, session['user_id'])
    profile = user.profile
    farmer_district = profile.district if profile else 'Mandya'
    farm_rec = Farm.query.filter_by(user_id=user.id).first()
    dist_coords = KARNATAKA_DISTRICTS.get(farmer_district, KARNATAKA_DISTRICTS['Mandya'])
    farmer_location = {
        'district': farmer_district,
        'label': farm_rec.farm_name if farm_rec else f"{user.full_name}'s Farm ({farmer_district})",
        'lat': farm_rec.latitude if (farm_rec and farm_rec.latitude) else dist_coords['lat'],
        'lng': farm_rec.longitude if (farm_rec and farm_rec.longitude) else dist_coords['lon'],
    }

    search = request.args.get('search', '')
    commodity = request.args.get('commodity', 'All')
    district = request.args.get('district', 'All')

    market_data = get_all_market_prices(
        search_query=search,
        commodity_filter=commodity,
        district_filter=district,
        farmer_district=farmer_district
    )
    comparison = get_commodity_comparison(commodity if commodity != 'All' else 'Tomato')

    # Pick trend series matching filter or first record
    trend_item = market_data['items'][0] if market_data['items'] else None
    return render_template(
        'market_prices.html',
        market_data=market_data,
        search=search,
        selected_commodity=commodity,
        selected_district=district,
        comparison=comparison,
        farmer_district=farmer_district,
        farmer_location=farmer_location,
        trend_item=trend_item
    )


# -----------------------------------------------------------------------------
# 9. MULTILINGUAL VOICE ASSISTANT
# -----------------------------------------------------------------------------
@app.route('/voice-assistant')
@login_required
def voice_assistant():
    return render_template('voice_assistant.html')


@app.route('/api/voice-query', methods=['POST'])
@login_required
def api_voice_query():
    data = request.get_json() or {}
    query_text = data.get('query', '')
    lang = data.get('language', session.get('lang', 'kn'))

    q_lower = query_text.lower()
    # Route English/natural multi-agent planning or selling queries through the StateGraph orchestrator
    if any(k in q_lower for k in ['which available market', 'better return', 'seasonal plan', 'plan my', 'input cost', 'harvested tomatoes']):
        qty = data.get('quantity_qtl', 25.0) if 'harvested' in q_lower or 'market' in q_lower else None
        wf = run_farm_assistant_workflow(
            user_id=session['user_id'],
            query_text=query_text,
            params={'quantity_qtl': qty} if qty else {}
        )
        return jsonify({
            "success": True,
            "response": wf.get("final_summary", "Workflow completed."),
            "intent": wf.get("intent"),
            "language": lang,
            "agents_executed": wf.get("agents_executed", []),
            "workflow": wf
        })

    result = process_farmer_query(query_text, language=lang)
    return jsonify(result)


# -----------------------------------------------------------------------------
# 10. SMART IRRIGATION
# -----------------------------------------------------------------------------
@app.route('/irrigation', methods=['GET', 'POST'])
@login_required
def irrigation():
    user = db.session.get(User, session['user_id'])
    profile = user.profile
    calc = None

    if request.method == 'POST':
        crop = request.form.get('crop', 'Ragi')
        growth_stage = request.form.get('growth_stage', 'Vegetative')
        soil_type = request.form.get('soil_type', 'Red Loamy')
        area_acres = float(request.form.get('area_acres', 1.0))
        irrigation_type = request.form.get('irrigation_type', 'Drip')

        # Water requirement estimation
        crop_kc = {
            "Ragi": {"Initial": 0.4, "Vegetative": 0.85, "Flowering": 1.1, "Maturity": 0.65},
            "Paddy": {"Initial": 1.1, "Vegetative": 1.25, "Flowering": 1.35, "Maturity": 0.95},
            "Sugarcane": {"Initial": 0.5, "Vegetative": 1.15, "Flowering": 1.25, "Maturity": 0.75},
            "Tomato": {"Initial": 0.45, "Vegetative": 0.9, "Flowering": 1.15, "Maturity": 0.8},
            "Maize": {"Initial": 0.4, "Vegetative": 0.95, "Flowering": 1.2, "Maturity": 0.6}
        }
        kc = crop_kc.get(crop, {}).get(growth_stage, 0.9)
        eto_daily_mm = 4.8  # Karnataka average reference evapotranspiration
        daily_water_litres = eto_daily_mm * kc * 4046.86 * area_acres  # 1 acre = 4046.86 m2

        if irrigation_type == "Drip":
            efficiency = 0.90
            hours_per_day = round((daily_water_litres / efficiency) / (area_acres * 4000), 1)  # approx emitter rate
        elif irrigation_type == "Sprinkler":
            efficiency = 0.75
            hours_per_day = round((daily_water_litres / efficiency) / (area_acres * 5500), 1)
        else:
            efficiency = 0.55
            hours_per_day = round((daily_water_litres / efficiency) / (area_acres * 8000), 1)

        calc = {
            "crop": crop,
            "stage": growth_stage,
            "soil": soil_type,
            "area": area_acres,
            "method": irrigation_type,
            "daily_litres": int(daily_water_litres / efficiency),
            "run_time_hours": max(0.5, hours_per_day),
            "interval_days": 1 if irrigation_type == "Drip" else (4 if soil_type == "Black Clayey" else 3),
            "savings_litres": int(daily_water_litres * 0.45) if irrigation_type == "Drip" else 0
        }

    return render_template('irrigation.html', calc=calc)


# -----------------------------------------------------------------------------
# 11. FARMING CALENDAR & INTELLIGENT ACTIVITY PLANNER
# -----------------------------------------------------------------------------
@app.route('/calendar', methods=['GET', 'POST'])
@login_required
def calendar():
    user = db.session.get(User, session['user_id'])

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        crop = request.form.get('crop', '')
        task_type = request.form.get('task_type', 'General')
        due_date_str = request.form.get('due_date')
        priority = request.form.get('priority', 'Medium')
        notes = request.form.get('notes', '')
        reason = request.form.get('reason', 'Farmer-scheduled farm activity')
        evidence_source = request.form.get('evidence_source', 'Farmer Entry')

        if title and due_date_str:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
            task = FarmingTask(
                user_id=user.id,
                title=title,
                crop=crop,
                task_type=task_type,
                due_date=due_date,
                priority=priority,
                status='Approved',
                approval_required=False,
                reason=reason,
                evidence_source=evidence_source,
                notes=notes
            )
            db.session.add(task)
            db.session.commit()
            record_memory_event(user.id, 'task_action', f"Added task: {title} ({crop}) for {due_date_str}")
            flash('ಕೃಷಿ ಕಾರ್ಯ ಯಶಸ್ವಿಯಾಗಿ ಸೇರಿಸಲಾಗಿದೆ! Task added to calendar.', 'success')

    tasks = FarmingTask.query.filter_by(user_id=user.id).order_by(FarmingTask.due_date.asc()).all()
    suggested_tasks = [t for t in tasks if t.status == 'Suggested' and not t.is_completed]
    active_tasks = [t for t in tasks if t.status != 'Suggested' and t.status != 'Rejected' and not t.is_completed]
    completed_tasks = [t for t in tasks if t.is_completed or t.status == 'Completed']

    return render_template(
        'calendar.html',
        tasks=tasks,
        suggested_tasks=suggested_tasks,
        active_tasks=active_tasks,
        completed_tasks=completed_tasks,
        today=date.today()
    )


@app.route('/calendar/generate', methods=['POST'])
@login_required
def generate_calendar_tasks():
    """Auto-suggests tasks from active farm context, sowing dates, and live weather."""
    user = db.session.get(User, session['user_id'])
    crop_name = request.form.get('crop_name') or None
    wf = run_farm_assistant_workflow(
        user_id=user.id,
        explicit_intent='task_generation',
        params={'crop_name': crop_name} if crop_name else {}
    )
    existing_titles = {
        t.title.lower() for t in FarmingTask.query.filter_by(user_id=user.id, is_completed=False).all()
    }
    added = 0
    for st in wf.get('suggested_tasks', []):
        if st['title'].lower() not in existing_titles:
            t = FarmingTask(
                user_id=user.id,
                title=st['title'],
                crop=st['crop'],
                task_type=st['task_type'],
                due_date=datetime.strptime(st['due_date'], '%Y-%m-%d').date(),
                priority=st['priority'],
                status='Suggested',
                approval_required=True,
                reason=st['reason'],
                evidence_source=st['evidence_source'],
                notes=f"AI-suggested for {st['crop']} ({st['evidence_source']}). Approve or edit before execution."
            )
            db.session.add(t)
            added += 1
    db.session.commit()
    if added:
        record_memory_event(user.id, 'task_action', f"Generated {added} AI-suggested task(s) awaiting farmer approval.")
        flash(f'{added} suggested farm activities added! Please review and approve.', 'success')
    else:
        flash('All suggested activities for your active crop are already on your calendar.', 'info')
    return redirect(url_for('calendar'))


@app.route('/task/approve/<int:task_id>', methods=['POST'])
@login_required
def approve_task(task_id):
    task = FarmingTask.query.get_or_404(task_id)
    if task.user_id == session['user_id']:
        task.status = 'Approved'
        task.approval_required = False
        db.session.commit()
        record_memory_event(session['user_id'], 'task_action', f"Approved suggested task: {task.title}")
        flash(f'Task "{task.title}" approved!', 'success')
    return redirect(url_for('calendar'))


@app.route('/task/postpone/<int:task_id>', methods=['POST'])
@login_required
def postpone_task(task_id):
    task = FarmingTask.query.get_or_404(task_id)
    if task.user_id == session['user_id']:
        new_date_str = request.form.get('new_due_date')
        reason = request.form.get('postponed_reason', 'Farmer postponed schedule')
        if new_date_str:
            task.due_date = datetime.strptime(new_date_str, '%Y-%m-%d').date()
        else:
            task.due_date = task.due_date + timedelta(days=2)
        task.status = 'Postponed'
        task.postponed_reason = reason
        db.session.commit()
        record_memory_event(session['user_id'], 'task_action', f"Postponed task '{task.title}' to {task.due_date}: {reason}")
        flash(f'Task "{task.title}" postponed to {task.due_date.strftime("%d %b %Y")}.', 'info')
    return redirect(url_for('calendar'))


@app.route('/task/edit/<int:task_id>', methods=['POST'])
@login_required
def edit_task(task_id):
    task = FarmingTask.query.get_or_404(task_id)
    if task.user_id == session['user_id']:
        task.title = request.form.get('title', task.title).strip() or task.title
        task.crop = request.form.get('crop', task.crop)
        task.task_type = request.form.get('task_type', task.task_type)
        due_str = request.form.get('due_date')
        if due_str:
            task.due_date = datetime.strptime(due_str, '%Y-%m-%d').date()
        task.priority = request.form.get('priority', task.priority)
        task.notes = request.form.get('notes', task.notes)
        db.session.commit()
        record_memory_event(session['user_id'], 'task_action', f"Edited task: {task.title}")
        flash('Task details updated.', 'success')
    return redirect(url_for('calendar'))


@app.route('/task/toggle/<int:task_id>', methods=['POST'])
@login_required
def toggle_task(task_id):
    task = FarmingTask.query.get_or_404(task_id)
    if task.user_id == session['user_id']:
        task.is_completed = not task.is_completed
        task.status = 'Completed' if task.is_completed else 'Approved'
        db.session.commit()
        if task.is_completed:
            record_memory_event(session['user_id'], 'task_action', f"Completed task: {task.title} ({task.crop})")
    return redirect(url_for('calendar'))


@app.route('/task/delete/<int:task_id>', methods=['POST'])
@login_required
def delete_task(task_id):
    task = FarmingTask.query.get_or_404(task_id)
    if task.user_id == session['user_id']:
        db.session.delete(task)
        db.session.commit()
        flash('ಕಾರ್ಯ ತೆಗೆದುಹಾಕಲಾಗಿದೆ. Task deleted.', 'info')
    return redirect(url_for('calendar'))


# -----------------------------------------------------------------------------
# 12. LIVESTOCK MANAGEMENT
# -----------------------------------------------------------------------------
@app.route('/livestock', methods=['GET', 'POST'])
@login_required
def livestock():
    user = db.session.get(User, session['user_id'])

    if request.method == 'POST':
        tag_id = request.form.get('tag_id', '').strip()
        animal_type = request.form.get('animal_type', 'Cattle')
        breed = request.form.get('breed', '').strip()
        age_months = int(request.form.get('age_months', 24))
        daily_milk = float(request.form.get('daily_milk_litres', 0.0))
        health_status = request.form.get('health_status', 'Healthy')
        last_vax = request.form.get('last_vaccination_date')
        notes = request.form.get('notes', '')

        if tag_id and breed:
            animal = Livestock(
                user_id=user.id,
                tag_id=tag_id,
                animal_type=animal_type,
                breed=breed,
                age_months=age_months,
                daily_milk_litres=daily_milk,
                health_status=health_status,
                last_vaccination_date=datetime.strptime(last_vax, '%Y-%m-%d').date() if last_vax else None,
                next_vaccination_date=datetime.strptime(last_vax, '%Y-%m-%d').date() + timedelta(days=180) if last_vax else date.today() + timedelta(days=60),
                notes=notes
            )
            db.session.add(animal)
            db.session.commit()
            flash('ಜಾನುವಾರು ವಿವರ ಯಶಸ್ವಿಯಾಗಿ ಸೇರಿಸಲಾಗಿದೆ! Livestock animal added.', 'success')

    animals = Livestock.query.filter_by(user_id=user.id).all()
    total_daily_milk = sum(a.daily_milk_litres for a in animals)
    return render_template('livestock.html', animals=animals, total_daily_milk=total_daily_milk)


# -----------------------------------------------------------------------------
# 13. FARMER COMMUNITY
# -----------------------------------------------------------------------------
@app.route('/community', methods=['GET', 'POST'])
@login_required
def community():
    user = db.session.get(User, session['user_id'])
    category_filter = request.args.get('category', 'All')

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        category = request.form.get('category', 'Crops & Seeds')
        file = request.files.get('post_image')

        image_filename = None
        if file and allowed_file(file.filename):
            image_filename = f"community_{user.id}_{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        if title and content:
            post = CommunityPost(
                user_id=user.id,
                title=title,
                content=content,
                category=category,
                image_path=image_filename
            )
            db.session.add(post)
            db.session.commit()
            flash('ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆ ಯಶಸ್ವಿಯಾಗಿ ಪ್ರಕಟವಾಗಿದೆ! Community question posted.', 'success')

    query = CommunityPost.query
    if category_filter != 'All':
        query = query.filter_by(category=category_filter)
    posts = query.order_by(CommunityPost.created_at.desc()).all()

    return render_template('community.html', posts=posts, selected_category=category_filter)


@app.route('/community/reply/<int:post_id>', methods=['POST'])
@login_required
def community_reply(post_id):
    content = request.form.get('content', '').strip()
    if content:
        reply = CommunityReply(
            post_id=post_id,
            user_id=session['user_id'],
            content=content,
            is_expert_reply=(session.get('role') in ['expert', 'admin'])
        )
        db.session.add(reply)
        db.session.commit()
        flash('ಉತ್ತರ ದಾಖಲಾಗಿದೆ! Reply posted.', 'success')
    return redirect(url_for('community'))


@app.route('/community/like/<int:post_id>', methods=['POST'])
@login_required
def like_post(post_id):
    post = CommunityPost.query.get_or_404(post_id)
    post.likes_count += 1
    db.session.commit()
    return jsonify({"success": True, "likes": post.likes_count})


# -----------------------------------------------------------------------------
# 14. GOVERNMENT SCHEME FINDER
# -----------------------------------------------------------------------------
@app.route('/schemes')
def schemes():
    category = request.args.get('category', 'All')
    query = GovernmentScheme.query
    if category != 'All':
        query = query.filter_by(category=category)
    all_schemes = query.all()
    return render_template('schemes.html', schemes=all_schemes, selected_category=category)


# -----------------------------------------------------------------------------
# 15. FARM EXPENSE TRACKER & PROFIT PLANNER
# -----------------------------------------------------------------------------
@app.route('/expense-tracker', methods=['GET', 'POST'])
@login_required
def expense_tracker():
    user = db.session.get(User, session['user_id'])
    profile = user.profile

    if request.method == 'POST':
        ttype = request.form.get('transaction_type', 'Expense')
        category = request.form.get('category', 'Seeds')
        amount = float(request.form.get('amount', 0.0))
        date_str = request.form.get('date')
        crop_act = request.form.get('crop_or_activity', 'General Farm')
        is_estimate = request.form.get('is_estimate') in ('1', 'true', 'on', 'estimate')
        quantity_unit = request.form.get('quantity_unit', '').strip()
        notes = request.form.get('notes', '')

        if amount > 0 and date_str:
            tdate = datetime.strptime(date_str, '%Y-%m-%d').date()
            exp = Expense(
                user_id=user.id,
                transaction_type=ttype,
                category=category,
                amount=amount,
                date=tdate,
                crop_or_activity=crop_act,
                is_estimate=is_estimate,
                quantity_unit=quantity_unit or None,
                notes=notes
            )
            db.session.add(exp)
            db.session.commit()
            label = "Estimate" if is_estimate else "Actual"
            record_memory_event(user.id, 'expense', f"Recorded {label} {ttype} ({category}): ₹{amount:,.0f} for {crop_act}")
            flash('ವಹಿವಾಟು ದಾಖಲಾಗಿದೆ! Transaction recorded.', 'success')

    crop_filter = request.args.get('crop', '').strip() or None
    cultivated_acres = profile.available_cultivated_acres if profile and profile.available_cultivated_acres else (profile.landholding_acres if profile else None)

    latest_decision = SellingDecision.query.filter_by(user_id=user.id).order_by(SellingDecision.created_at.desc()).first()
    expected_rev = latest_decision.expected_gross_revenue if latest_decision else None
    selling_cost = (latest_decision.estimated_transport_cost + latest_decision.estimated_handling_cost) if latest_decision else 0.0

    financials = compute_financial_summary(
        user_id=user.id,
        cultivated_acres=cultivated_acres,
        crop_filter=crop_filter,
        expected_revenue=expected_rev,
        selling_and_transport_cost=selling_cost,
    )

    transactions = Expense.query.filter_by(user_id=user.id).order_by(Expense.date.desc()).all()
    total_income = financials['actual_recorded']['total_recorded_income']
    total_expense = financials['actual_recorded']['total_recorded_expenses']
    net_profit = financials['actual_recorded']['recorded_net_profit_loss']
    categories = financials['actual_recorded']['category_breakdown']

    return render_template(
        'expense_tracker.html',
        transactions=transactions,
        total_income=total_income,
        total_expense=total_expense,
        net_profit=net_profit,
        categories=categories,
        financials=financials,
        latest_decision=latest_decision,
        crop_filter=crop_filter or ''
    )


@app.route('/expense/delete/<int:exp_id>', methods=['POST'])
@login_required
def delete_expense(exp_id):
    exp = Expense.query.get_or_404(exp_id)
    if exp.user_id == session['user_id']:
        db.session.delete(exp)
        db.session.commit()
        flash('ವಹಿವಾಟು ಅಳಿಸಲಾಗಿದೆ. Transaction deleted.', 'info')
    return redirect(url_for('expense_tracker'))


# -----------------------------------------------------------------------------
# 16. USER PROFILE & FARM CONTEXT INTELLIGENCE
# -----------------------------------------------------------------------------
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = db.session.get(User, session['user_id'])
    prof = user.profile

    if request.method == 'POST':
        user.full_name = request.form.get('full_name', user.full_name)
        user.preferred_language = request.form.get('preferred_language', user.preferred_language)
        session['lang'] = user.preferred_language

        if prof:
            prof.district = request.form.get('district', prof.district)
            prof.taluk = request.form.get('taluk', prof.taluk)
            prof.village = request.form.get('village', prof.village)
            prof.landholding_acres = float(request.form.get('landholding_acres', prof.landholding_acres))
            avail_str = request.form.get('available_cultivated_acres')
            if avail_str:
                prof.available_cultivated_acres = min(float(avail_str), prof.landholding_acres)
            prof.primary_crops = request.form.get('primary_crops', prof.primary_crops)
            prof.irrigation_source = request.form.get('irrigation_source', prof.irrigation_source)
            prof.farming_type = request.form.get('farming_type', prof.farming_type)
            prof.available_resources = request.form.get('available_resources', prof.available_resources)
            prof.farmer_preferences = request.form.get('farmer_preferences', prof.farmer_preferences)

        db.session.commit()
        record_memory_event(user.id, 'farm_context', f"Updated Farm Context Profile ({prof.district if prof else 'Karnataka'}).")
        flash('ಪ್ರೊಫೈಲ್ ಯಶಸ್ವಿಯಾಗಿ ನವೀಕರಿಸಲಾಗಿದೆ! Profile updated successfully.', 'success')

    farm_ctx = get_farm_context(user.id)
    crop_records = FarmCropRecord.query.filter_by(user_id=user.id).order_by(FarmCropRecord.created_at.desc()).all()
    latest_soil = SoilRecord.query.filter_by(user_id=user.id).order_by(SoilRecord.test_date.desc()).first()

    return render_template(
        'profile.html',
        user=user,
        profile=prof,
        farm_ctx=farm_ctx,
        crop_records=crop_records,
        latest_soil=latest_soil
    )


@app.route('/profile/crop-plot', methods=['POST'])
@login_required
def add_crop_plot():
    """Adds a persistent active, planned, or previous crop record to Farm Context."""
    user = db.session.get(User, session['user_id'])
    crop_name = request.form.get('crop_name', '').strip()
    variety = request.form.get('variety', '').strip()
    area_acres = float(request.form.get('area_acres', 1.0) or 1.0)
    sowing_str = request.form.get('sowing_date')
    growth_stage = request.form.get('growth_stage', 'Vegetative')
    status = request.form.get('status', 'Active')
    season = request.form.get('season', 'Kharif')
    irrigation_method = request.form.get('irrigation_method', 'Drip')
    notes = request.form.get('notes', '')

    if crop_name:
        sowing_dt = datetime.strptime(sowing_str, '%Y-%m-%d').date() if sowing_str else None
        rec = FarmCropRecord(
            user_id=user.id,
            crop_name=crop_name,
            variety=variety or None,
            area_acres=area_acres,
            sowing_date=sowing_dt,
            growth_stage=growth_stage,
            status=status,
            season=season,
            irrigation_method=irrigation_method,
            notes=notes
        )
        db.session.add(rec)
        db.session.commit()
        record_memory_event(user.id, 'farm_context', f"Added {status} crop plot: {crop_name} ({area_acres} ac, {growth_stage})")
        flash(f'Crop plot "{crop_name}" added to Farm Context!', 'success')
    return redirect(url_for('profile'))


@app.route('/profile/crop-plot/delete/<int:plot_id>', methods=['POST'])
@login_required
def delete_crop_plot(plot_id):
    rec = FarmCropRecord.query.get_or_404(plot_id)
    if rec.user_id == session['user_id']:
        db.session.delete(rec)
        db.session.commit()
        flash('Crop plot record removed.', 'info')
    return redirect(url_for('profile'))


@app.route('/profile/soil-test', methods=['POST'])
@login_required
def add_soil_test():
    """Saves a verified Soil Health Card test record into Farm Context."""
    user = db.session.get(User, session['user_id'])
    sample_name = request.form.get('sample_name', 'Main Field').strip()
    soil_type = request.form.get('soil_type', 'Red Loamy')
    ph_level = float(request.form.get('ph_level', 6.5))
    nitrogen = float(request.form.get('nitrogen', 60.0))
    phosphorus = float(request.form.get('phosphorus', 30.0))
    potassium = float(request.form.get('potassium', 40.0))
    organic_carbon = float(request.form.get('organic_carbon', 0.55))
    test_str = request.form.get('test_date')
    test_date = datetime.strptime(test_str, '%Y-%m-%d').date() if test_str else date.today()

    rec = SoilRecord(
        user_id=user.id,
        sample_name=sample_name,
        soil_type=soil_type,
        ph_level=ph_level,
        nitrogen=nitrogen,
        phosphorus=phosphorus,
        potassium=potassium,
        organic_carbon=organic_carbon,
        recommended_amendments=f"Farmer-entered Soil Health Card ({test_date}). Verify lime/gypsum needs with KVK if pH < 5.8 or > 7.8.",
        test_date=test_date
    )
    db.session.add(rec)
    if user.profile:
        user.profile.soil_test_status = 'Available'
        user.profile.soil_health_card = True
    db.session.commit()
    record_memory_event(user.id, 'farm_context', f"Recorded Soil Test ({sample_name}: pH {ph_level}, N:{nitrogen}, P:{phosphorus}, K:{potassium})")
    flash('Soil test record saved to Farm Context!', 'success')
    return redirect(url_for('profile'))


# -----------------------------------------------------------------------------
# 17. SMART CROP PLANNER (Multi-Agent Farm Planning)
# -----------------------------------------------------------------------------
@app.route('/crop-planner', methods=['GET', 'POST'])
@login_required
def crop_planner():
    user = db.session.get(User, session['user_id'])
    farm_ctx = get_farm_context(user.id)
    workflow_result = None

    form_data = {
        'crop_name': 'Tomato',
        'variety': 'Arka Rakshak (F1 Hybrid)',
        'area_acres': 1.0,
        'season': 'Kharif',
        'sowing_date': (date.today() + timedelta(days=5)).strftime('%Y-%m-%d'),
        'irrigation_method': 'Drip',
        'soil_type': farm_ctx['soil'].get('soil_type') or 'Red Loamy',
        'intent': 'full_seasonal_plan',
        'query_text': ''
    }

    if request.method == 'POST':
        form_data['crop_name'] = request.form.get('crop_name', 'Tomato').strip()
        form_data['variety'] = request.form.get('variety', '').strip()
        area_raw = request.form.get('area_acres', '').strip()
        form_data['area_acres'] = float(area_raw) if area_raw else None
        form_data['season'] = request.form.get('season', 'Kharif')
        form_data['sowing_date'] = request.form.get('sowing_date', '').strip()
        form_data['irrigation_method'] = request.form.get('irrigation_method', 'Drip')
        form_data['soil_type'] = request.form.get('soil_type', 'Red Loamy')
        form_data['intent'] = request.form.get('intent', 'full_seasonal_plan')
        form_data['query_text'] = request.form.get('query_text', '').strip()

        workflow_result = run_farm_assistant_workflow(
            user_id=user.id,
            query_text=form_data['query_text'],
            explicit_intent=form_data['intent'],
            params={
                'crop_name': form_data['crop_name'] or None,
                'variety': form_data['variety'] or None,
                'area_acres': form_data['area_acres'],
                'season': form_data['season'],
                'sowing_date': form_data['sowing_date'] or None,
                'irrigation_method': form_data['irrigation_method'],
                'soil_type': form_data['soil_type'],
            }
        )
    elif request.args.get('demo') == 'seasonal':
        form_data['query_text'] = 'Create a seasonal Kharif farm plan for 1 acre of Tomato with activity calendar and input budget'
        workflow_result = run_farm_assistant_workflow(
            user_id=user.id,
            query_text=form_data['query_text'],
            explicit_intent='full_seasonal_plan',
            params={
                'crop_name': 'Tomato',
                'variety': 'Arka Rakshak (F1 Hybrid)',
                'area_acres': 1.0,
                'season': 'Kharif',
                'sowing_date': (date.today() + timedelta(days=5)).strftime('%Y-%m-%d'),
                'irrigation_method': 'Drip',
                'soil_type': farm_ctx['soil'].get('soil_type') or 'Red Loamy',
            }
        )

    saved_plans = CropPlan.query.filter_by(user_id=user.id).order_by(CropPlan.created_at.desc()).limit(5).all()
    return render_template(
        'crop_planner.html',
        farm_ctx=farm_ctx,
        form_data=form_data,
        workflow=workflow_result,
        saved_plans=saved_plans
    )


@app.route('/crop-planner/save', methods=['POST'])
@login_required
def save_crop_plan():
    """Saves generated CropPlan and inserts AI-suggested tasks (awaiting approval) into Calendar."""
    user = db.session.get(User, session['user_id'])
    plan_json = request.form.get('plan_json', '{}')
    plan_data = json.loads(plan_json)

    sowing_str = plan_data.get('sowing_date')
    sowing_dt = datetime.strptime(sowing_str, '%Y-%m-%d').date() if sowing_str else None

    crop_plan = CropPlan(
        user_id=user.id,
        crop_name=plan_data.get('crop_name', 'Tomato'),
        variety=plan_data.get('variety'),
        area_acres=float(plan_data.get('area_acres', 1.0)),
        season=plan_data.get('season', 'Kharif'),
        sowing_date=sowing_dt,
        soil_type=request.form.get('soil_type', 'Red Loamy'),
        irrigation_method=plan_data.get('irrigation_method', 'Drip'),
        summary_json=plan_json,
        status='Approved'
    )
    db.session.add(crop_plan)
    db.session.commit()

    # Create suggested tasks in Farm Activity Calendar
    count = 0
    for act in plan_data.get('proposed_activities', []):
        due_dt = datetime.strptime(act['suggested_date'], '%Y-%m-%d').date()
        task = FarmingTask(
            user_id=user.id,
            title=act['task_name'],
            crop=act.get('crop', crop_plan.crop_name),
            task_type=act.get('task_type', 'General'),
            due_date=due_dt,
            priority=act.get('priority', 'Medium'),
            status='Suggested',
            approval_required=True,
            reason=act.get('reason'),
            evidence_source=act.get('evidence_source'),
            crop_plan_id=crop_plan.id,
            notes=f"From Crop Plan #{crop_plan.id}. Review and approve."
        )
        db.session.add(task)
        count += 1

    db.session.commit()
    record_memory_event(
        user.id,
        'crop_plan',
        f"Saved {crop_plan.season} plan for {crop_plan.crop_name} ({crop_plan.area_acres} ac) with {count} suggested calendar tasks."
    )
    flash(f'Crop plan saved! {count} suggested tasks added to Farm Activity Calendar for your approval.', 'success')
    return redirect(url_for('calendar'))


# -----------------------------------------------------------------------------
# 18. INPUT REQUIREMENT CALCULATOR (Input Planning Agent)
# -----------------------------------------------------------------------------
@app.route('/input-calculator', methods=['GET', 'POST'])
@login_required
def input_calculator():
    user = db.session.get(User, session['user_id'])
    farm_ctx = get_farm_context(user.id)
    workflow_result = None

    form_data = {
        'crop_name': 'Tomato',
        'area_acres': '1.0',
        'irrigation_method': 'Drip',
        'seed_unit_price': '',
        'urea_per_kg': '',
        'dap_per_kg': '',
        'mop_per_kg': '',
        'fym_per_tonne': '',
        'labour_per_day': '',
        'machinery_per_hour': '',
    }

    if request.method == 'POST':
        for k in form_data:
            form_data[k] = request.form.get(k, '').strip()

        custom_prices = {}
        for pk in ['seed_unit_price', 'urea_per_kg', 'dap_per_kg', 'mop_per_kg', 'fym_per_tonne', 'labour_per_day', 'machinery_per_hour']:
            if form_data[pk]:
                custom_prices[pk] = form_data[pk]

        area_val = float(form_data['area_acres']) if form_data['area_acres'] else None
        workflow_result = run_farm_assistant_workflow(
            user_id=user.id,
            explicit_intent='input_estimation',
            params={
                'crop_name': form_data['crop_name'] or None,
                'area_acres': area_val,
                'require_explicit_area': True,
                'irrigation_method': form_data['irrigation_method'],
                'custom_prices': custom_prices,
            }
        )

        if request.form.get('save_input_plan') == '1' and workflow_result.get('input_plan', {}).get('status') == 'ready':
            ip = workflow_result['input_plan']
            rec = InputPlan(
                user_id=user.id,
                crop_name=ip['crop_name'],
                area_acres=ip['area_acres'],
                irrigation_method=ip['irrigation_method'],
                inputs_json=json.dumps(ip),
                total_estimated_cost=ip['total_estimated_cost']
            )
            db.session.add(rec)
            db.session.commit()
            record_memory_event(user.id, 'input_plan', f"Calculated & saved input plan for {ip['crop_name']} ({ip['area_acres']} ac): ₹{ip['total_estimated_cost']:,.0f}")
            flash('Input requirement plan saved to Farm Memory!', 'success')

    saved_input_plans = InputPlan.query.filter_by(user_id=user.id).order_by(InputPlan.created_at.desc()).limit(5).all()
    return render_template(
        'input_calculator.html',
        farm_ctx=farm_ctx,
        form_data=form_data,
        workflow=workflow_result,
        saved_input_plans=saved_input_plans
    )


# -----------------------------------------------------------------------------
# 19. SELLING DECISION ASSISTANT (10-Step Market Decision Workflow)
# -----------------------------------------------------------------------------
@app.route('/selling-assistant', methods=['GET', 'POST'])
@login_required
def selling_assistant():
    user = db.session.get(User, session['user_id'])
    farm_ctx = get_farm_context(user.id)
    default_district = farm_ctx['location'].get('district') or 'Mandya'

    form_data = {
        'query_text': '',
        'crop_name': 'Tomato',
        'quantity_qtl': '25',
        'district': default_district,
        'transport_rate_per_km': '22',
        'transport_cost_per_qtl': '',
        'handling_cost_per_qtl': '45',
        'mandi_fee_pct': '1.0',
    }
    workflow_result = None
    comparison_record_id = None

    run_demo = request.args.get('demo') == 'tomato'
    if request.method == 'POST' or run_demo:
        if request.method == 'POST':
            for k in form_data:
                form_data[k] = request.form.get(k, '').strip()
        else:
            form_data['query_text'] = 'I have harvested tomatoes. Which available market gives me a better return?'
            form_data['crop_name'] = 'Tomato'
            form_data['quantity_qtl'] = '25'
            form_data['district'] = default_district

        qty = float(form_data['quantity_qtl']) if form_data['quantity_qtl'] else None
        t_km = float(form_data['transport_rate_per_km']) if form_data['transport_rate_per_km'] else None
        t_qtl = float(form_data['transport_cost_per_qtl']) if form_data['transport_cost_per_qtl'] else None
        h_qtl = float(form_data['handling_cost_per_qtl']) if form_data['handling_cost_per_qtl'] else 45.0
        fee = float(form_data['mandi_fee_pct']) if form_data['mandi_fee_pct'] else 1.0

        workflow_result = run_farm_assistant_workflow(
            user_id=user.id,
            query_text=form_data['query_text'],
            explicit_intent='selling_decision',
            params={
                'crop_name': form_data['crop_name'] or None,
                'quantity_qtl': qty,
                'district': form_data['district'] or default_district,
                'transport_rate_per_km': t_km,
                'transport_cost_per_qtl': t_qtl,
                'handling_cost_per_qtl': h_qtl,
                'mandi_fee_pct': fee,
                'filter_by_crop': True,
            }
        )

        mi = workflow_result.get('market_intelligence', {})
        if mi.get('status') == 'ready':
            comp_rec = MarketComparisonRecord(
                user_id=user.id,
                crop_name=mi['crop'],
                quantity_quintals=mi['quantity_qtl'],
                farmer_district=mi['farmer_district'],
                transport_rate_per_km_or_qtl=t_qtl or t_km or 22.0,
                handling_cost_per_qtl=h_qtl,
                comparison_json=json.dumps(mi),
                data_source='AGMARKNET / KSAMB Verified Dataset'
            )
            db.session.add(comp_rec)
            db.session.commit()
            comparison_record_id = comp_rec.id
            record_memory_event(
                user.id,
                'market_comparison',
                f"Compared {len(mi['options'])} mandis for {mi['quantity_qtl']} Qtl {mi['crop']} from {mi['farmer_district']}."
            )

    recent_decisions = SellingDecision.query.filter_by(user_id=user.id).order_by(SellingDecision.created_at.desc()).limit(5).all()
    active_district = form_data['district'] or default_district
    d_coords = KARNATAKA_DISTRICTS.get(active_district, KARNATAKA_DISTRICTS['Mandya'])
    farmer_location = {
        'district': active_district,
        'label': farm_ctx['land'].get('farm_name') or f"Your Farm ({active_district})",
        'lat': farm_ctx['location'].get('latitude') or d_coords['lat'],
        'lng': farm_ctx['location'].get('longitude') or d_coords['lon'],
    }
    return render_template(
        'selling_assistant.html',
        farm_ctx=farm_ctx,
        form_data=form_data,
        workflow=workflow_result,
        comparison_record_id=comparison_record_id,
        recent_decisions=recent_decisions,
        farmer_location=farmer_location
    )


@app.route('/selling-assistant/decide', methods=['POST'])
@login_required
def record_selling_decision():
    """Step 8 & 9 of Market Decision Workflow: Farmer chooses & records preferred selling option."""
    user = db.session.get(User, session['user_id'])
    crop_name = request.form.get('crop_name', 'Tomato')
    quantity_qtl = float(request.form.get('quantity_quintals', 0.0))
    chosen_mandi = request.form.get('chosen_mandi', '')
    chosen_district = request.form.get('chosen_district', '')
    quoted_modal = float(request.form.get('quoted_modal_price', 0.0))
    expected_gross = float(request.form.get('expected_gross_revenue', 0.0))
    est_transport = float(request.form.get('estimated_transport_cost', 0.0))
    est_handling = float(request.form.get('estimated_handling_cost', 0.0))
    indicative_net = float(request.form.get('indicative_net_realization', 0.0))
    price_source = request.form.get('price_source', 'AGMARKNET / KSAMB')
    price_timestamp = request.form.get('price_timestamp', '')
    assumptions = request.form.get('assumptions', '')
    farmer_notes = request.form.get('farmer_notes', '')
    comp_id_raw = request.form.get('comparison_id')
    comp_id = int(comp_id_raw) if comp_id_raw and comp_id_raw.isdigit() else None

    decision = SellingDecision(
        user_id=user.id,
        comparison_id=comp_id,
        crop_name=crop_name,
        quantity_quintals=quantity_qtl,
        chosen_mandi=chosen_mandi,
        chosen_district=chosen_district,
        quoted_modal_price=quoted_modal,
        expected_gross_revenue=expected_gross,
        estimated_transport_cost=est_transport,
        estimated_handling_cost=est_handling,
        indicative_net_realization=indicative_net,
        price_source=price_source,
        price_timestamp=price_timestamp,
        assumptions=assumptions,
        decision_status='Recorded',
        farmer_notes=farmer_notes
    )
    db.session.add(decision)
    db.session.commit()

    record_memory_event(
        user.id,
        'selling_decision',
        f"Farmer chose {chosen_mandi} for {quantity_qtl} Qtl {crop_name} (Indicative Net: ₹{indicative_net:,.0f})."
    )
    flash(f'Selling decision recorded for {chosen_mandi}! Update actual sale price & quantity in Harvest & Sales Records after selling.', 'success')
    return redirect(url_for('harvest_sales'))


# -----------------------------------------------------------------------------
# 20. HARVEST AND SALES RECORDS (Step 10 + Actual Post-Sale Tracking)
# -----------------------------------------------------------------------------
@app.route('/harvest-sales', methods=['GET', 'POST'])
@login_required
def harvest_sales():
    user = db.session.get(User, session['user_id'])

    if request.method == 'POST':
        crop_name = request.form.get('crop_name', '').strip()
        variety = request.form.get('variety', '').strip()
        harvest_date_str = request.form.get('harvest_date')
        harvest_date = datetime.strptime(harvest_date_str, '%Y-%m-%d').date() if harvest_date_str else date.today()
        harvested_qty = float(request.form.get('harvested_quantity_qtl', 0.0) or 0.0)
        sold_qty = float(request.form.get('sold_quantity_qtl', 0.0) or harvested_qty)
        actual_mandi = request.form.get('actual_mandi', '').strip()
        actual_price = float(request.form.get('actual_price_per_qtl', 0.0) or 0.0)
        actual_transport = float(request.form.get('actual_transport_cost', 0.0) or 0.0)
        actual_selling = float(request.form.get('actual_selling_cost', 0.0) or 0.0)
        feedback = request.form.get('farmer_feedback', '').strip()
        dec_id_raw = request.form.get('selling_decision_id')
        dec_id = int(dec_id_raw) if dec_id_raw and dec_id_raw.isdigit() else None
        post_to_ledger = request.form.get('post_to_ledger') == '1'

        if crop_name and harvested_qty > 0:
            gross = round(sold_qty * actual_price, 2) if actual_price > 0 else None
            net = round(gross - actual_transport - actual_selling, 2) if gross is not None else None

            rec = HarvestSaleRecord(
                user_id=user.id,
                selling_decision_id=dec_id,
                crop_name=crop_name,
                variety=variety or None,
                harvest_date=harvest_date,
                harvested_quantity_qtl=harvested_qty,
                sold_quantity_qtl=sold_qty if actual_price > 0 else None,
                actual_mandi=actual_mandi or None,
                actual_price_per_qtl=actual_price if actual_price > 0 else None,
                actual_gross_revenue=gross,
                actual_transport_cost=actual_transport,
                actual_selling_cost=actual_selling,
                actual_net_realization=net,
                farmer_feedback=feedback or None
            )
            db.session.add(rec)

            if dec_id:
                dec = SellingDecision.query.get(dec_id)
                if dec and dec.user_id == user.id:
                    dec.decision_status = 'Sold'

            if post_to_ledger and gross and gross > 0:
                db.session.add(Expense(
                    user_id=user.id,
                    transaction_type='Income',
                    category='Crop Sale',
                    amount=gross,
                    date=harvest_date,
                    crop_or_activity=f"{crop_name} Sale ({actual_mandi or 'Mandi'})",
                    is_estimate=False,
                    quantity_unit=f"{sold_qty} Qtl @ ₹{actual_price}/Qtl",
                    notes=feedback or "Recorded from Harvest & Sales Records"
                ))
                if actual_transport > 0:
                    db.session.add(Expense(
                        user_id=user.id,
                        transaction_type='Expense',
                        category='Transportation',
                        amount=actual_transport,
                        date=harvest_date,
                        crop_or_activity=f"{crop_name} Transport to {actual_mandi or 'Mandi'}",
                        is_estimate=False,
                        notes="Actual transport cost"
                    ))

            db.session.commit()
            record_memory_event(
                user.id,
                'harvest_sale',
                f"Logged {harvested_qty} Qtl {crop_name} harvest"
                + (f" — Sold {sold_qty} Qtl @ ₹{actual_price}/Qtl at {actual_mandi}" if actual_price > 0 else "")
            )
            flash('Harvest & sales record saved to Farm Memory!', 'success')

    pending_decisions = SellingDecision.query.filter_by(user_id=user.id, decision_status='Recorded').order_by(SellingDecision.created_at.desc()).all()
    all_decisions = SellingDecision.query.filter_by(user_id=user.id).order_by(SellingDecision.created_at.desc()).all()
    records = HarvestSaleRecord.query.filter_by(user_id=user.id).order_by(HarvestSaleRecord.harvest_date.desc()).all()

    return render_template(
        'harvest_sales.html',
        pending_decisions=pending_decisions,
        all_decisions=all_decisions,
        records=records,
        today=date.today().strftime('%Y-%m-%d')
    )


# -----------------------------------------------------------------------------
# 21. FARM PLANNING HISTORY (Farm Memory Module View)
# -----------------------------------------------------------------------------
@app.route('/planning-history')
@login_required
def planning_history():
    user = db.session.get(User, session['user_id'])
    history = get_planning_history(user.id)
    farm_ctx = get_farm_context(user.id)
    return render_template('planning_history.html', history=history, farm_ctx=farm_ctx)


@app.route('/planning-history/feedback/<int:plan_id>', methods=['POST'])
@login_required
def add_plan_feedback(plan_id):
    plan = CropPlan.query.get_or_404(plan_id)
    if plan.user_id == session['user_id']:
        fb = request.form.get('farmer_feedback', '').strip()
        if fb:
            plan.farmer_feedback = fb
            db.session.commit()
            record_memory_event(session['user_id'], 'feedback', f"Farmer feedback on {plan.crop_name} plan: {fb}")
            flash('Feedback recorded in Farm Memory.', 'success')
    return redirect(url_for('planning_history'))


# -----------------------------------------------------------------------------
# 22. MULTI-AGENT ORCHESTRATOR JSON API
# -----------------------------------------------------------------------------
@app.route('/api/multi-agent/run', methods=['POST'])
@login_required
def api_multi_agent_run():
    data = request.get_json() or {}
    query_text = data.get('query', '')
    explicit_intent = data.get('intent')
    params = data.get('params', {})

    result = run_farm_assistant_workflow(
        user_id=session['user_id'],
        query_text=query_text,
        explicit_intent=explicit_intent,
        params=params
    )
    return jsonify({"success": True, "workflow": result})


# -----------------------------------------------------------------------------
# 23. ADMIN DASHBOARD
# -----------------------------------------------------------------------------
@app.route('/admin')
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_scans = DiseaseScan.query.count()
    total_posts = CommunityPost.query.count()
    total_schemes = GovernmentScheme.query.count()

    users = User.query.order_by(User.created_at.desc()).limit(10).all()
    recent_scans = DiseaseScan.query.order_by(DiseaseScan.created_at.desc()).limit(8).all()

    return render_template(
        'admin.html',
        total_users=total_users,
        total_scans=total_scans,
        total_posts=total_posts,
        total_schemes=total_schemes,
        users=users,
        recent_scans=recent_scans
    )


# -----------------------------------------------------------------------------
# 18. NOTIFICATION API
# -----------------------------------------------------------------------------
@app.route('/api/notification/read/<int:note_id>', methods=['POST'])
@login_required
def mark_notification_read(note_id):
    note = Notification.query.get_or_404(note_id)
    if note.user_id == session['user_id']:
        note.is_read = True
        db.session.commit()
    return jsonify({"success": True})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
