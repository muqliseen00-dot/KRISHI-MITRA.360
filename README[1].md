# KRISHI MITRA 360° (ಕೃಷಿ ಮಿತ್ರ 360°)
### *Your Smart Digital Farming Companion*

**Team**: BhoomiByte  
**Platform**: Small-Farm Planning & Market Assistant  
**Problem**: A Digital Assistant for Small & Marginal Farmers in Karnataka  

---

## 🌾 Project Overview

**KRISHI MITRA 360°** is an intelligent, full-stack, responsive web application engineered specifically to solve the real-world agricultural challenges faced by small and marginal farmers across Karnataka. By bringing together AI agronomic recommendations, computer-vision leaf disease screening, live agrometeorological advisories, APMC market price intelligence, precision irrigation calculations, and a multilingual voice companion (Kannada, English, and Hindi), Krishi Mitra 360° empowers farmers with actionable, data-driven farming decisions at their fingertips.

---

## 🚀 Key Features & Modules

1. **Authentication & User Management**:
   - Secure farmer registration with Karnataka district, taluk, village, landholding acreage, and preferred language.
   - Password hashing via `werkzeug.security`.
   - Role-based access control (Farmer, Admin, KVK Agricultural Expert).
   - Password reset functionality.

2. **Farmer Dashboard**:
   - Personalized greeting in Kannada (*"ನಮಸ್ಕಾರ, ರಾಮಣ್ಣ ಗೌಡ!"*).
   - Real-time farm overview, live agrometeorology card, pending farming calendar reminders, net farm profit/loss widget, recent disease scans, and live APMC market prices.

3. **AI Crop Advisor**:
   - Multi-parameter agronomic matching engine calibrated against UAS Bangalore, UAS Dharwad, and ICAR guidelines.
   - Evaluates 8 factors: Karnataka agro-climatic district, soil texture (Red Loamy, Black Clayey, Sandy Loam, Laterite, Alluvial), soil pH (4.5 to 8.5), NPK levels (kg/ha), land size (acres), season (Kharif, Rabi, Summer), and water availability.
   - Outputs ranked crop recommendations with match percentage, agronomic rationale, estimated yield for farmer's acreage, and practical cultivation advice.

4. **AI Leaf Disease Scanner**:
   - Computer vision leaf image analyzer built with Pillow (colorimetric spectrum analysis, chlorosis yellowing, necrotic lesion segmentation, texture entropy).
   - Screens for major Karnataka crop diseases: Tomato Early/Late Blight, Rice Blast (*Benki Roga*), Rice Brown Spot, Potato Blight, Cotton Leaf Curl Virus, and Healthy Foliage.
   - Provides confidence scores (%), infection severity rating, chemical treatment dosages per litre of water, natural organic alternatives (Neem oil, Jeevamrutha, Trichoderma), preventive cultural practices, prominent uncertainty warnings, and direct connection with UAS Bangalore KVK scientists.

5. **Weather Assistant**:
   - Live meteorological forecasting powered by the Open-Meteo API for all major Karnataka agricultural districts.
   - Automatic graceful fallback to verified Karnataka State Natural Disaster Monitoring Centre (KSNDMC) agrometeorology benchmark data with clear data-source transparency badges.
   - Actionable farm advisories: pesticide spraying suitability windows, weather-adjusted irrigation holds, and field harvesting safety.

6. **Soil and Fertilizer Guide**:
   - Soil health card test record visualizer (pH, N, P, K, Organic Carbon %).
   - Crop-specific fertilizer dose calculator (Urea, DAP, MOP in kg and 45/50kg bags) according to acreage.
   - Rich organic alternatives: Farm Yard Manure (FYM), Vermicompost, Jeevamrutha, and Neem cake.
   - Soil health rejuvenation guide (Green manuring with Sunnhemp/Daincha, legume crop rotation).

7. **Market Connect (APMC)**:
   - Real-time APMC Mandi rates across Karnataka (Yeshwanthpur-Bengaluru, Mandya, Mysuru, Belagavi, Hubballi-Amaragol, Raichur, Shivamogga, Kolar, Davanagere).
   - Commodity and district filters with search.
   - Minimum, maximum, and modal prices per quintal with price trends (+2.4% Up, -3.2% Down).
   - Best Mandi Selling Destination comparator (recommends highest-paying mandi for the farmer's harvest).
   - 7-day price trajectory line charts powered by Chart.js.

8. **Multilingual Voice Assistant**:
   - Native voice interaction supporting **Kannada (ಕನ್ನಡ - kn-IN)**, **English (en-IN)**, and **Hindi (हिंदी - hi-IN)**.
   - Speech-to-Text via Web Speech Recognition API with visual audio wave pulse animation.
   - Spoken audio responses via Web Speech Synthesis API.
   - Domain-specific agricultural NLP chatbot with pre-built prompt chips.

9. **Smart Precision Irrigation**:
   - Evapotranspiration and crop coefficient ($K_c$) water requirement calculator based on growth stage (Initial, Vegetative, Flowering, Maturity) and soil texture.
   - Calculates daily water volume in litres and recommended pump run time in hours for Drip, Sprinkler, and Flood irrigation.
   - Drip maintenance guide (filter flushing, acid treatment for emitter descaling).

10. **Farming Calendar & Task Scheduler**:
    - Agricultural task planner (Sowing, Fertilizer application, Irrigation, Weeding, Pest control, Harvest).
    - Task due dates, priority tags, check-off toggles, and deletion.

11. **Livestock Management**:
    - Animal profiles for indigenous Karnataka breeds (Hallikar cattle, Murrah buffalo, goats, sheep).
    - Daily milk yield logging and revenue estimation with Mandya KMF Nandini Dairy benchmarks.
    - Bi-annual Foot & Mouth Disease (FMD) vaccination schedule reminders and dairy nutrition guide.

12. **Farmer Community Forum**:
    - Discussion forum for farmers to post farming questions with photo uploads.
    - Categorized into Crops & Seeds, Pest & Disease, Weather, Market, and Schemes.
    - Upvoting and replies with "Expert Verified" badge for UAS Bangalore agronomist responses.

13. **Government Scheme Finder**:
    - Searchable directory of Karnataka and Central agricultural schemes:
      - *Raitha Siri* (₹10,000/ha for millets)
      - *Krishi Bhagya* (80% farm pond subsidy)
      - *Ganga Kalyana* (Free borewell & pump)
      - *PM Fasal Bima Yojana (PMFBY)* (Crop insurance)
      - *Kisan Credit Card (KCC)* (4% subsidized interest)
      - *PM-KUSUM* (60% solar pump subsidy)
    - Eligibility criteria, subsidy benefits, required documents, and direct official portal links (FRUITS, Seva Sindhu, Samrakshane).

14. **Farm Expense & Financial Tracker**:
    - Double-entry farm ledger tracking inputs (Seeds, Fertilizer, Labour, Machinery, Pesticides) and income (Crop sales, Milk sales, Subsidies).
    - Financial summary cards (Total Income, Total Expense, Net Profit/Loss).
    - Interactive expense category breakdown donut chart (Chart.js).

15. **User Profile Management**:
    - Edit farmer personal details, acreage, village, taluk, primary crops, and language preference.

16. **Admin Dashboard**:
    - Telemetry overview: total farmers, scans, community discussions, and active schemes.
    - User management directory.
    - AI disease scan audit log with confidence scores and KVK expert consultation status.
    - System health monitoring (SQLite database, Pillow vision engine, Agrometeorology gateway).

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3, Chart.js, Font Awesome 6 |
| **Typography** | Google Fonts (`Inter` + `Noto Sans Kannada` + `Noto Sans Devanagari`) |
| **Backend** | Python 3.12, Flask 3.1.3, Werkzeug 3.1.9 |
| **Database** | SQLite, SQLAlchemy 2.0.x ORM (`flask-sqlalchemy`) |
| **AI / ML** | Computer Vision Leaf Analysis (Pillow/PIL), Agronomic Crop Recommendation Engine, Multilingual NLP Intent Classifier |
| **Speech APIs** | Web Speech API (`SpeechRecognition` / `SpeechSynthesis`) |
| **External APIs** | Open-Meteo Agrometeorology API, Verified KSNDMC & KSAMB Agmarknet Benchmark Datasets |

---

## 📂 Project Directory Structure

```text
KRISHI MITRA 360degree/
│
├── app.py                     # Main Flask application entrypoint & routing
├── config.py                  # Environment & database configuration
├── models.py                  # SQLAlchemy relational database models (13+ tables)
├── database.py                # Database initialization & demo data seeder
├── requirements.txt           # Python package dependencies
├── .env.example               # Example environment variables
├── .env                       # Local environment configuration
├── README.md                  # Comprehensive documentation
│
├── ai_models/                 # Artificial Intelligence & Agronomic Engines
│   ├── __init__.py
│   ├── crop_advisor.py        # Multi-factor crop recommendation engine
│   ├── disease_scanner.py     # Leaf disease computer vision image classifier
│   └── chatbot_nlp.py         # Multilingual Kannada/English/Hindi NLP chatbot
│
├── services/                  # Weather & Market Intelligence Services
│   ├── __init__.py
│   ├── weather_service.py     # Open-Meteo live API + KSNDMC benchmark fallback
│   └── market_service.py      # Karnataka APMC mandi prices & comparison engine
│
├── static/                    # Static Assets
│   ├── css/
│   │   └── style.css          # Agricultural green & white theme design system
│   ├── js/
│   │   ├── main.js            # General DOM interactions & notifications
│   │   ├── voice_assistant.js # Web Speech API recognition & voice synthesis
│   │   └── charts.js          # Chart.js line and donut chart helpers
│   └── uploads/               # Uploaded crop leaves & community images
│       └── sample_leaf.jpg    # Sample leaf reference image
│
└── templates/                 # 18 Jinja2 Responsive HTML Templates
    ├── base.html              # Master layout with topbar, sidebar & voice modal
    ├── index.html             # 1. Landing page with hero, testimonials & highlights
    ├── register.html          # 2. Farmer registration page
    ├── login.html             # 3. Farmer & Admin login page
    ├── forgot_password.html   # Forgot password page
    ├── dashboard.html         # 4. Farmer personalized dashboard
    ├── crop_advisor.html      # 5. AI Crop recommendation page
    ├── disease_scanner.html   # 6. AI Crop disease scanner page
    ├── weather.html           # 7. Live weather & farm advisory page
    ├── soil_guide.html        # 8. Soil health & fertilizer calculator page
    ├── market_prices.html     # 9. APMC market prices & mandi comparison page
    ├── voice_assistant.html   # 10. Multilingual voice assistant page
    ├── irrigation.html        # 11. Smart precision irrigation page
    ├── calendar.html          # 12. Farming calendar & task manager page
    ├── livestock.html         # 13. Livestock & dairy management page
    ├── community.html         # 14. Farmer community discussion forum
    ├── schemes.html           # 15. Karnataka & Central government scheme finder
    ├── expense_tracker.html   # 16. Farm income & expense financial tracker
    ├── profile.html           # 17. Farmer profile page
    └── admin.html             # 18. Administrator control panel
```

---

## ⚡ Setup & Execution Instructions

### 1. Prerequisites
- Python 3.10+ (Python 3.12 recommended)
- A modern web browser (Google Chrome, Microsoft Edge, or Mozilla Firefox)

### 2. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 3. Run the Application
```bash
python app.py
```
*The database (`krishi_mitra.db`) is automatically initialized and seeded with rich sample data on first run.*

### 4. Open in Browser
Navigate to:
```
http://127.0.0.1:5000/
```

---

## 🔑 Demo Credentials (For Hackathon Judges)

| Role | Username / Identifier | Password | Access / Profile Details |
|---|---|---|---|
| **Farmer (Demo)** | `ramanna` (or `9845012345`) | `farmer123` | Ramanna Gowda, Mandya (3.5 Acres, Ragi & Sugarcane) |
| **Administrator** | `admin` (or `9900011122`) | `admin123` | BhoomiByte System Admin, Full Telemetry & Moderation |
| **KVK Expert** | `expert` (or `9886054321`) | `expert123` | Dr. Mahadeva Swamy, Senior Agronomist (UAS Bangalore) |

*(Convenient one-click demo login buttons are also provided directly on the Login page).*

---

## 🧪 Testing & Verification Guide

1. **AI Crop Advisor**:
   - Go to **AI Crop Advisor** (`/crop-advisor`).
   - Select District *Mandya*, Soil *Red Loamy*, pH *6.5*, Season *Kharif*, Water *Moderate*.
   - Click **Get AI Recommendations** to view ranked crops (Finger Millet Ragi 96%, Tomato 92%, Sugarcane 88%) with yield estimates and agronomic reasoning.

2. **AI Disease Scanner**:
   - Go to **AI Disease Scanner** (`/disease-scanner`).
   - Select *Tomato* and upload any leaf image (or use `static/uploads/sample_leaf.jpg`).
   - Click **Scan & Analyze Disease** to view detected pathogen (*Tomato Early Blight*), confidence percentage, severity rating, colorimetric green/chlorosis/necrosis ratios, exact chemical spray dosages (Mancozeb @ 2g/L), organic remedies (Neem oil), model uncertainty warning, and one-click expert consultation request.

3. **Multilingual Voice Assistant**:
   - Go to **Voice Assistant** (`/voice-assistant`).
   - Select **ಕನ್ನಡ (Kannada)** and click the microphone button or click any of the prompt chips (e.g., *"ರಾಗಿ ಬಿತ್ತನೆ ಯಾವಾಗ ಮಾಡಬೇಕು?"*).
   - Observe the live audio wave animation, the spoken voice synthesis output, and the text response.

4. **Weather Assistant**:
   - Go to **Weather Assistant** (`/weather`).
   - Switch between districts (e.g. *Mandya*, *Mysuru*, *Belagavi*) to view current conditions, rainfall probability, and actionable spray/irrigation advisories.

5. **APMC Market Connect**:
   - Go to **Market Connect** (`/market-connect`).
   - Filter by *Ragi* or *Tomato* to view mandi prices, modal price trends, and destination price comparisons.

6. **Farm Expense Tracker**:
   - Go to **Expense Tracker** (`/expense-tracker`).
   - View the financial health metrics, the interactive Donut chart, and record a new income or expense entry.

7. **Admin Dashboard**:
   - Log in as `admin` / `admin123` and go to `/admin`.
   - Audit registered farmers, review disease scan logs, and verify system component health.

---

## ⚖️ Ethical AI & Data Transparency Disclosures

- **Clear Labeling of AI Models**: The Crop Recommendation engine uses rule-calibrated agronomic weighting based on official ICAR and Karnataka university packages of practice. The Disease Scanner utilizes colorimetric thresholding and lesion pattern extraction to provide preliminary screenings.
- **Uncertainty Warnings**: Every disease diagnosis displays a prominent disclaimer advising farmers to verify symptoms with their local Raitha Samparka Kendra (RSK) or KVK extension scientist before applying chemical fungicides.
- **Data Source Integrity**: Live weather uses Open-Meteo satellite/ground station telemetry with transparent tagging. Market prices are attributed to Karnataka State Agricultural Marketing Board (KSAMB / Agmarknet) benchmarks.

---

### *BhoomiByte • KRISHI MITRA 360°*
*Developed with dedication to Karnataka's farming community.*

## Exact GPS Location, Google Maps and Live Weather Setup

1. Create a Google Cloud project at https://console.cloud.google.com/.
2. Enable **Maps JavaScript API** and **Geocoding API** in APIs & Services → Library.
3. Set up billing if Google Cloud requests it, then create an API key in APIs & Services → Credentials.
4. Restrict the key: under Application restrictions choose **Websites (HTTP referrers)** and add `http://127.0.0.1:5000/*` and `http://localhost:5000/*` for local development. Under API restrictions allow only Maps JavaScript API and Geocoding API. For production, add your real HTTPS domain and remove development origins when no longer needed.
5. Copy `.env.example` to `.env` in the same folder as `app.py`.
6. In `.env`, replace `YOUR_GOOGLE_MAPS_API_KEY` with the key you created. Do not commit or share `.env`.
7. Install dependencies with `pip install -r requirements.txt`, then start the app with `python app.py`.
8. Open the Weather page, choose **Detect My Exact Location**, and allow location access in the browser. GPS works only on localhost or a secure HTTPS website and requires device location services to be enabled.

The browser GPS provides the device coordinates; it does not need an API key. Google Maps JavaScript API displays the map, and Google Geocoding API converts coordinates into a readable address. Coordinate-based current weather is retrieved from Open-Meteo and does not require an API key. The existing district weather card remains available as a separate view.
