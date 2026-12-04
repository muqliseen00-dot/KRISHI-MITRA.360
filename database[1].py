"""
KRISHI MITRA 360° - Database Initialization and Data Seeder
Populates realistic Karnataka agricultural data for hackathon presentation and testing.
"""

from datetime import datetime, timedelta, date
from sqlalchemy import text
from models import (
    db, User, FarmerProfile, Farm, CropRecommendation, DiseaseScan,
    WeatherRecord, SoilRecord, MarketPrice, FarmingTask, Livestock,
    Expense, CommunityPost, CommunityReply, Notification, GovernmentScheme,
    FarmCropRecord, CropPlan, InputPlan, MarketComparisonRecord,
    SellingDecision, HarvestSaleRecord, FarmMemoryLog
)
import json

def _migrate_existing_schema():
    """Safely adds newly introduced columns to existing SQLite tables if missing."""
    migrations = {
        "farmer_profiles": [
            ("available_cultivated_acres", "FLOAT DEFAULT 3.5"),
            ("available_resources", "TEXT DEFAULT 'Power Sprayer, Drip Kit, Compost Pit, Shared Tractor Access'"),
            ("farmer_preferences", "TEXT DEFAULT 'Integrated nutrient management; prefers nearby APMC with transparent pricing'"),
            ("soil_test_status", "VARCHAR(50) DEFAULT 'Available'"),
        ],
        "farming_tasks": [
            ("status", "VARCHAR(30) DEFAULT 'Approved'"),
            ("approval_required", "BOOLEAN DEFAULT 0"),
            ("reason", "TEXT"),
            ("evidence_source", "VARCHAR(200)"),
            ("postponed_reason", "TEXT"),
            ("crop_plan_id", "INTEGER"),
        ],
        "expenses": [
            ("is_estimate", "BOOLEAN DEFAULT 0"),
            ("crop_plan_id", "INTEGER"),
            ("quantity_unit", "VARCHAR(60)"),
        ],
    }
    for table, cols in migrations.items():
        existing = {
            row[1] for row in db.session.execute(text(f"PRAGMA table_info({table})")).fetchall()
        }
        for col_name, col_def in cols:
            if col_name not in existing:
                db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))
    db.session.commit()


def ensure_planning_demo_seed():
    """Ensures existing demo farmer 'ramanna' has Small-Farm Planning & Market Assistant records."""
    farmer = User.query.filter_by(username="ramanna").first()
    if not farmer:
        return

    if not FarmCropRecord.query.filter_by(user_id=farmer.id).first():
        crop_records = [
            FarmCropRecord(
                user_id=farmer.id,
                crop_name="Tomato",
                variety="Arka Rakshak (F1 Hybrid)",
                area_acres=1.0,
                sowing_date=date.today() - timedelta(days=75),
                growth_stage="Maturity",
                status="Active",
                season="Kharif",
                irrigation_method="Drip",
                expected_harvest_date=date.today(),
                notes="1 acre raised-bed drip tomato plot ready for harvest and mandi sale."
            ),
            FarmCropRecord(
                user_id=farmer.id,
                crop_name="Ragi",
                variety="GPU-28",
                area_acres=1.5,
                sowing_date=date.today() - timedelta(days=40),
                growth_stage="Vegetative",
                status="Active",
                season="Kharif",
                irrigation_method="Rainfed",
                expected_harvest_date=date.today() + timedelta(days=70),
                notes="Main rainfed millet plot in Mandya red loamy soil."
            ),
            FarmCropRecord(
                user_id=farmer.id,
                crop_name="Sugarcane",
                variety="Co-86032",
                area_acres=1.0,
                sowing_date=date.today() - timedelta(days=180),
                growth_stage="Vegetative",
                status="Active",
                season="Kharif",
                irrigation_method="Canal & Borewell",
                expected_harvest_date=date.today() + timedelta(days=160),
                notes="Perennial cane plot under Cauvery canal irrigation."
            ),
            FarmCropRecord(
                user_id=farmer.id,
                crop_name="Ragi",
                variety="ML-365",
                area_acres=1.5,
                sowing_date=date.today() - timedelta(days=240),
                growth_stage="Harvested",
                status="Previous",
                season="Rabi",
                irrigation_method="Rainfed",
                expected_harvest_date=date.today() - timedelta(days=120),
                actual_yield_quintals=22.0,
                notes="Previous season harvest sold at Mandya APMC."
            ),
        ]
        for cr in crop_records:
            db.session.add(cr)

        # Add an AI-suggested task awaiting farmer approval
        suggested_task = FarmingTask(
            user_id=farmer.id,
            title="Harvest & Grade Ripe Tomatoes (Morning Pick)",
            crop="Tomato",
            task_type="Harvest Preparation",
            due_date=date.today() + timedelta(days=1),
            priority="High",
            is_completed=False,
            status="Suggested",
            approval_required=True,
            reason="Tomato crop is at 75+ days (Maturity stage) and Mandya forecast shows 40-65% rain probability in 3-4 days.",
            evidence_source="UAS Bangalore Horticulture Package + Weather Intelligence",
            notes="Pick early morning, grade into A/B crates, and compare Kolar vs Mandya APMC net realization before dispatch."
        )
        db.session.add(suggested_task)

        # Add Tomato cultivation expenses (Actual Recorded)
        tomato_expenses = [
            Expense(
                user_id=farmer.id,
                transaction_type="Expense",
                category="Seeds",
                amount=3200.0,
                date=date.today() - timedelta(days=75),
                crop_or_activity="Tomato Arka Rakshak Seedlings (1 Acre)",
                is_estimate=False,
                quantity_unit="6,500 seedlings",
                notes="Procured from certified nursery in Maddur."
            ),
            Expense(
                user_id=farmer.id,
                transaction_type="Expense",
                category="Fertilizer",
                amount=5400.0,
                date=date.today() - timedelta(days=60),
                crop_or_activity="Tomato Basal + Drip Fertigation Nutrients",
                is_estimate=False,
                quantity_unit="19:19:19 + DAP + MOP",
                notes="Actual PACS purchase bill."
            ),
            Expense(
                user_id=farmer.id,
                transaction_type="Expense",
                category="Labour",
                amount=7800.0,
                date=date.today() - timedelta(days=30),
                crop_or_activity="Tomato Staking, Weeding & Pruning",
                is_estimate=False,
                quantity_unit="13 person-days",
                notes="Local farm labour wages."
            ),
        ]
        for te in tomato_expenses:
            db.session.add(te)

        # Log initial Farm Memory entry
        db.session.add(FarmMemoryLog(
            user_id=farmer.id,
            event_type="farm_context",
            summary="Initialized persistent Small-Farm Context: 3.5 acres (1.0 ac Tomato, 1.5 ac Ragi, 1.0 ac Sugarcane) in Mandya.",
            details_json=json.dumps({"district": "Mandya", "active_crops": ["Tomato", "Ragi", "Sugarcane"]})
        ))
        db.session.commit()


def init_db(app):
    """Initializes tables, migrates legacy schema, and seeds initial data if empty."""
    with app.app_context():
        db.create_all()
        _migrate_existing_schema()
        seed_data()
        ensure_planning_demo_seed()


def seed_data():
    """Seeds rich sample data for demonstration."""
    if User.query.first():
        return  # Database already seeded

    # 1. Users
    farmer = User(
        phone="9845012345",
        username="ramanna",
        full_name="Ramanna Gowda (ರಾಮಣ್ಣ ಗೌಡ)",
        role="farmer",
        preferred_language="kn"
    )
    farmer.set_password("farmer123")
    db.session.add(farmer)

    admin = User(
        phone="9900011122",
        username="admin",
        full_name="BhoomiByte Admin",
        role="admin",
        preferred_language="en"
    )
    admin.set_password("admin123")
    db.session.add(admin)

    expert = User(
        phone="9886054321",
        username="expert",
        full_name="Dr. Mahadeva Swamy (Agronomist, UASB)",
        role="expert",
        preferred_language="kn"
    )
    expert.set_password("expert123")
    db.session.add(expert)

    db.session.commit()

    # 2. Farmer Profile & Farm
    profile = FarmerProfile(
        user_id=farmer.id,
        district="Mandya",
        taluk="Maddur",
        village="Shivapura",
        landholding_acres=3.5,
        primary_crops="Ragi, Sugarcane, Tomato",
        farming_type="Integrated Sustainable Farming",
        irrigation_source="Canal & Borewell",
        kisan_credit_card=True,
        soil_health_card=True
    )
    db.session.add(profile)

    farm = Farm(
        user_id=farmer.id,
        farm_name="Bhoomi Siri Farm (ಭೂಮಿ ಸಿರಿ ಕೃಷಿ ಕ್ಷೇತ್ರ)",
        land_size_acres=3.5,
        survey_number="104/3B",
        soil_type="Red Loamy",
        water_source="Canal & Borewell",
        latitude=12.5244,
        longitude=76.8958
    )
    db.session.add(farm)

    # 3. Soil Record
    soil = SoilRecord(
        user_id=farmer.id,
        sample_name="North Field Plot A",
        soil_type="Red Loamy",
        ph_level=6.6,
        nitrogen=68.0,      # Medium
        phosphorus=32.0,    # Medium
        potassium=45.0,     # Medium
        organic_carbon=0.58,
        recommended_amendments="Soil health is good. Apply 3 tonnes FYM and 200 kg Vermicompost before sowing. Top-dress with bio-fertilizer Azospirillum.",
        test_date=date.today() - timedelta(days=20)
    )
    db.session.add(soil)

    # 4. Crop Recommendations History
    rec_crops = [
        {
            "id": "ragi",
            "name": "Finger Millet (Ragi / ರಾಗಿ)",
            "match_percentage": 96,
            "duration": "105 - 120 days",
            "yield_per_acre": "14 - 18 Quintals",
            "estimated_total_yield": "For 3.5 acres: Approx 49 to 63 Quintals",
            "profit_potential": "High (Staple grain, guaranteed MSP ₹4,290)",
            "market_demand": "High (MSP: ₹4,290/quintal)",
            "advisory": "Ideal for Mandya red loamy soils. Recommended varieties: GPU-28, ML-365.",
            "reasons": ["Highly compatible with Red Loamy soil.", "Soil pH 6.6 is optimal.", "Matches moderate water availability."]
        },
        {
            "id": "tomato",
            "name": "Tomato (ಟೊಮೇಟೊ)",
            "match_percentage": 92,
            "duration": "90 - 120 days",
            "yield_per_acre": "180 - 250 Quintals",
            "estimated_total_yield": "For 3.5 acres: Approx 630 to 875 Quintals",
            "profit_potential": "Very High (Short duration cash crop)",
            "market_demand": "High (₹1,800 - ₹2,500/quintal)",
            "advisory": "Raised bed cultivation with drip irrigation. High demand in Mandya and Bangalore markets.",
            "reasons": ["Well suited for warm Kharif/Rabi seasons.", "High responsive yield in loam soil."]
        }
    ]

    crop_rec = CropRecommendation(
        user_id=farmer.id,
        location="Mandya, Karnataka",
        soil_type="Red Loamy",
        soil_ph=6.6,
        n_value=68.0,
        p_value=32.0,
        k_value=45.0,
        land_size=3.5,
        season="Kharif",
        water_availability="Moderate",
        recommendations_json=json.dumps(rec_crops)
    )
    db.session.add(crop_rec)

    # 5. Disease Scan Sample
    scan = DiseaseScan(
        user_id=farmer.id,
        crop_name="Tomato",
        image_path="sample_leaf.jpg",
        detected_disease="Tomato Early Blight (ಆರಂಭಿಕ ಎಲೆ ಅಂಗಮಾರಿ ರೋಗ)",
        confidence_score=91.4,
        severity="Moderate",
        symptoms="Dark brown circular target-board spots with yellow rings on lower leaves.",
        chemical_treatment="Spray Mancozeb 75 WP @ 2.0g/L or Azoxystrobin 23 SC @ 1.0ml/L of water.",
        organic_treatment="Spray 5% Neem Seed Kernel Extract (NSKE) or Neem oil 10,000 ppm @ 3ml/L.",
        prevention_tips="Avoid overhead sprinkling; mulch soil around base; remove infected leaves.",
        expert_consulted=False
    )
    db.session.add(scan)

    # 6. Farming Tasks (Calendar)
    tasks = [
        FarmingTask(
            user_id=farmer.id,
            title="Sow Ragi Nursery (GPU-28 seeds)",
            crop="Ragi",
            task_type="Sowing",
            due_date=date.today() + timedelta(days=2),
            priority="High",
            is_completed=False,
            notes="Treat seeds with Azospirillum @ 25g/kg seed before sowing on raised beds."
        ),
        FarmingTask(
            user_id=farmer.id,
            title="Sugarcane Top-Dressing with Urea & Potash",
            crop="Sugarcane",
            task_type="Fertilizer",
            due_date=date.today() + timedelta(days=5),
            priority="High",
            is_completed=False,
            notes="Apply 50 kg Urea + 25 kg MOP per acre along the ridges followed by light irrigation."
        ),
        FarmingTask(
            user_id=farmer.id,
            title="Drip Lateral Flushing & Filter Cleaning",
            crop="Tomato",
            task_type="Irrigation",
            due_date=date.today() + timedelta(days=7),
            priority="Medium",
            is_completed=False,
            notes="Check screen filter and flush end caps to prevent emitter clogging."
        ),
        FarmingTask(
            user_id=farmer.id,
            title="Intercultural Weeding in Plot B",
            crop="Ragi",
            task_type="Weeding",
            due_date=date.today() - timedelta(days=3),
            priority="Medium",
            is_completed=True,
            notes="Completed with manual bullock-drawn hoeing."
        )
    ]
    for t in tasks:
        db.session.add(t)

    # 7. Livestock
    animals = [
        Livestock(
            user_id=farmer.id,
            tag_id="KA-11-MND-401",
            animal_type="Cattle",
            breed="Hallikar (Native Indigenous / ನಾಟಿ ಹಳ್ಳಿಕಾರ್)",
            age_months=42,
            health_status="Healthy",
            daily_milk_litres=6.5,
            last_vaccination_date=date.today() - timedelta(days=90),
            next_vaccination_date=date.today() + timedelta(days=90),
            notes="High stamina native draught breed. Consuming 20 kg Super Napier + dry straw."
        ),
        Livestock(
            user_id=farmer.id,
            tag_id="KA-11-MND-402",
            animal_type="Buffalo",
            breed="Murrah Hybrid (ಮುರ್ರಾ ತಳಿ ಎಮ್ಮೆ)",
            age_months=48,
            health_status="Healthy",
            daily_milk_litres=9.8,
            last_vaccination_date=date.today() - timedelta(days=45),
            next_vaccination_date=date.today() + timedelta(days=135),
            notes="In 3rd month of lactation. High fat content (7.2%). Supplied to Mandya KMF Nandini Dairy."
        )
    ]
    for a in animals:
        db.session.add(a)

    # 8. Farm Expenses & Income
    records = [
        Expense(
            user_id=farmer.id,
            transaction_type="Income",
            category="Crop Sale",
            amount=38500.0,
            date=date.today() - timedelta(days=12),
            crop_or_activity="Ragi Harvest Sale",
            notes="Sold 9 Quintals of Ragi to Mandya APMC @ ₹4,277/Qtl."
        ),
        Expense(
            user_id=farmer.id,
            transaction_type="Income",
            category="Milk Sale",
            amount=14200.0,
            date=date.today() - timedelta(days=5),
            crop_or_activity="KMF Nandini Dairy",
            notes="Bi-weekly milk collection payout for 420 litres."
        ),
        Expense(
            user_id=farmer.id,
            transaction_type="Expense",
            category="Fertilizer",
            amount=4800.0,
            date=date.today() - timedelta(days=18),
            crop_or_activity="Urea & DAP for Sugarcane",
            notes="Purchased 2 bags DAP and 3 bags Urea from PACS Society."
        ),
        Expense(
            user_id=farmer.id,
            transaction_type="Expense",
            category="Labour",
            amount=6500.0,
            date=date.today() - timedelta(days=8),
            crop_or_activity="Weeding & Earthing Up",
            notes="5 laborers for 2 days field intercultural operations."
        ),
        Expense(
            user_id=farmer.id,
            transaction_type="Expense",
            category="Machinery Rental",
            amount=3200.0,
            date=date.today() - timedelta(days=22),
            crop_or_activity="Tractor Rotavator Tillage",
            notes="4 hours tractor deep ploughing @ ₹800/hour."
        ),
        Expense(
            user_id=farmer.id,
            transaction_type="Expense",
            category="Seeds",
            amount=1450.0,
            date=date.today() - timedelta(days=25),
            crop_or_activity="Certified GPU-28 Ragi Seeds",
            notes="Purchased from Raitha Samparka Kendra with subsidy."
        )
    ]
    for r in records:
        db.session.add(r)

    # 9. Community Posts & Scientific Replies
    post1 = CommunityPost(
        user_id=farmer.id,
        title="ರಾಗಿ ಪೈರಿನಲ್ಲಿ ಎಲೆ ತುದಿ ಒಣಗುತ್ತಿರುವುದಕ್ಕೆ ಪರಿಹಾರವೇನು? (Drying tips in Ragi)",
        content="ನನ್ನ 25 ದಿನದ ರಾಗಿ ಪೈರಿನಲ್ಲಿ ಎಲೆ ತುದಿಗಳು ಸ್ವಲ್ಪ ಹಳದಿ ಮತ್ತು ಒಣಗಿದಂತಾಗುತ್ತಿದೆ. ಮಣ್ಣಿನ ತೇವಾಂಶ ಚೆನ್ನಾಗಿದೆ. ಇದಕ್ಕೆ ಯಾವ ಲಘು ಪೋಷಕಾಂಶ ಅಥವಾ ಸಿಂಪರಣೆ ಅಗತ್ಯ?",
        category="Crops & Seeds",
        likes_count=8,
        is_expert_answered=True
    )
    db.session.add(post1)
    db.session.commit()

    reply1 = CommunityReply(
        post_id=post1.id,
        user_id=expert.id,
        content="ರಾಮಣ್ಣ ಅವರೇ, ಇದು ಪೊಟ್ಯಾಷಿಯಂ ಕೊರತೆ ಅಥವಾ ಆರಂಭಿಕ ಬ್ಲಾಸ್ಟ್ ಲಕ್ಷಣವಿರಬಹುದು. ಮೊದಲಿಗೆ ಲೀಟರ್ ನೀರಿಗೆ 19:19:19 ನೀರಿನಲ್ಲಿ ಕರಗುವ ಗೊಬ್ಬರ 5 ಗ್ರಾಂ ಮತ್ತು ಝಿಂಕ್ ಸಲ್ಫೇಟ್ 1 ಗ್ರಾಂ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ. ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿದು ಹೋಗಲು ಕಾಲುವೆ ಮಾಡಿ.",
        is_expert_reply=True
    )
    db.session.add(reply1)

    post2 = CommunityPost(
        user_id=farmer.id,
        title="Mandya APMC Tomato price trend for this weekend?",
        content="Will tomato arrivals increase next week? Is it better to harvest and sell right now at ₹2,100 or hold for 4 days?",
        category="Market & Prices",
        likes_count=5,
        is_expert_answered=False
    )
    db.session.add(post2)

    # 10. Government Schemes
    schemes = [
        GovernmentScheme(
            scheme_name="Raitha Siri Scheme (ರೈತ ಸಿರಿ ಯೋಜನೆ)",
            scheme_name_kannada="ರೈತ ಸಿರಿ ಸಿರಿಧಾನ್ಯ ಪ್ರೋತ್ಸಾಹಧನ ಯೋಜನೆ",
            category="Direct Benefit",
            description="Special incentive scheme by Karnataka Department of Agriculture to promote cultivation of nutritious millets (Ragi, Navane, Same, Haraka, Baragu, Oodalu).",
            eligibility="Small and marginal farmers cultivating eligible minor millets in Karnataka. Must have RTC in farmer's name.",
            benefits="₹10,000 per hectare (max 2 hectares) direct cash DBT transfer into farmer's Aadhaar-linked bank account.",
            required_documents="Aadhaar Card, Pahani (RTC), Bank Passbook copy, FRUITS ID.",
            official_link="https://fruits.karnataka.gov.in/",
            application_portal="FRUITS Portal / Raitha Samparka Kendra"
        ),
        GovernmentScheme(
            scheme_name="Krishi Bhagya Scheme (ಕೃಷಿ ಭಾಗ್ಯ ಯೋಜನೆ)",
            scheme_name_kannada="ಕೃಷಿ ಭಾಗ್ಯ ಜಲ ಸಂರಕ್ಷಣೆ ಯೋಜನೆ",
            category="Irrigation",
            description="Flagship scheme for rainfed agriculture in dry zones of Karnataka. Funds construction of farm ponds (Krishi Honda), polythene lining, diesel pumpsets, and micro-irrigation systems.",
            eligibility="Rainfed small/marginal farmers in targeted drought-prone taluks across Karnataka.",
            benefits="Up to 80% subsidy for SC/ST farmers and up to 50% for General farmers for farm ponds and shade nets.",
            required_documents="Land records (RTC), Caste certificate (for higher subsidy), Bank account details, FRUITS ID.",
            official_link="https://raitamitra.karnataka.gov.in/",
            application_portal="Raitha Samparka Kendra (RSK)"
        ),
        GovernmentScheme(
            scheme_name="Ganga Kalyana Scheme (ಗಂಗಾ ಕಲ್ಯಾಣ ಯೋಜನೆ)",
            scheme_name_kannada="ಗಂಗಾ ಕಲ್ಯಾಣ ಉಚಿತ ನೀರಾವರಿ ಯೋಜನೆ",
            category="Irrigation",
            description="Provides free borewells, submersible pump sets, and electrical energization for small/marginal farmers from backward classes and minorities.",
            eligibility="Small & marginal farmers owning 1.5 to 5 acres of dry land who belong to SC, ST, or notified backward classes.",
            benefits="100% free borewell drilling, motor pump installation, and line energization worth up to ₹3.5 Lakhs.",
            required_documents="Caste & Income Certificate (family income < ₹1.5 Lakhs), Land RTC, Mutation, Aadhaar card.",
            official_link="https://kmdc.karnataka.gov.in/",
            application_portal="Seva Sindhu Portal"
        ),
        GovernmentScheme(
            scheme_name="Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            scheme_name_kannada="ಪ್ರಧಾನ ಮಂತ್ರಿ ಫಸಲ್ ಬಿಮಾ ಬೆಳೆ ವಿಮೆ",
            category="Insurance",
            description="Comprehensive crop insurance safeguarding against non-preventable natural risks (drought, flood, unseasonal rainfall, pest epidemic).",
            eligibility="All Karnataka farmers growing notified crops in notified areas (both loanee and non-loanee farmers).",
            benefits="Very low farmer premium: 2% for Kharif crops, 1.5% for Rabi crops, 5% for horticultural crops; full sum insured coverage for losses.",
            required_documents="Land RTC, Sowing Certificate (Bithane Pramanapatra) from Village Accountant, Aadhaar, Bank Details.",
            official_link="https://samrakshane.karnataka.gov.in/",
            application_portal="Samrakshane Portal / Common Service Centre (CSC)"
        ),
        GovernmentScheme(
            scheme_name="Kisan Credit Card (KCC - ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್)",
            scheme_name_kannada="ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ಸುಲಭ ಕೃಷಿ ಸಾಲ",
            category="Credit",
            description="Provides timely, hassle-free credit to meet production credit requirements for crops, allied activities, and post-harvest expenses.",
            eligibility="All farmers, owner cultivators, tenant farmers, and oral lessees.",
            benefits="Loan up to ₹3 Lakhs at subsidized 4% interest rate (with 3% prompt repayment incentive). No collateral needed up to ₹1.6 Lakhs.",
            required_documents="Pahani / RTC copy, Aadhaar card, PAN card, Passport photo.",
            official_link="https://www.myscheme.gov.in/schemes/kcc",
            application_portal="Local Grameena Bank / Apex Co-operative Bank / PACS"
        ),
        GovernmentScheme(
            scheme_name="PM-KUSUM Solar Pump Scheme",
            scheme_name_kannada="ಪಿಎಂ-ಕುಸುಮ್ ಸೌರ ಪಂಪ್‌ಸೆಟ್ ಯೋಜನೆ",
            category="Irrigation",
            description="Subsidizes standalone solar-powered irrigation pumpsets (3HP, 5HP, 7.5HP) in off-grid rural areas of Karnataka.",
            eligibility="Individual farmers with agricultural land and borewell without grid electricity connection.",
            benefits="Up to 60% total capital subsidy (30% Central + 30% Karnataka KREDL state subsidy); farmer pays only 40%.",
            required_documents="Borewell yield certificate, RTC, Aadhaar, Bank passbook.",
            official_link="https://kredlinfo.in/",
            application_portal="KREDL Karnataka Portal"
        )
    ]
    for s in schemes:
        db.session.add(s)

    # 11. Notifications
    notes = [
        Notification(
            user_id=farmer.id,
            title="Weather Alert: Rainfall expected on Day 4",
            message="Light to moderate rain showers (65% probability) forecast for Mandya district in 48 hours. Secure stored grains.",
            category="weather",
            link_url="/weather",
            is_read=False
        ),
        Notification(
            user_id=farmer.id,
            title="Market Update: Ragi price up 2.4%",
            message="Ragi modal price reached ₹4,200/Qtl in Yeshwanthpur APMC. High demand reported.",
            category="market",
            link_url="/market-connect",
            is_read=False
        ),
        Notification(
            user_id=farmer.id,
            title="Task Due: Sowing Ragi Nursery in 2 days",
            message="Reminder to treat GPU-28 seeds with bio-fertilizer and prepare raised seedbeds.",
            category="task",
            link_url="/calendar",
            is_read=True
        )
    ]
    for n in notes:
        db.session.add(n)

    db.session.commit()
    print(">>> KRISHI MITRA 360° database successfully initialized and seeded.")
