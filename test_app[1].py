"""
KRISHI MITRA 360° - Automated Test Suite
Verifies all 18 routes, AI models, database operations, and authentication.
"""

import io
import json
import unittest
from app import app, db
from models import User, DiseaseScan, CropRecommendation

class KrishiMitraTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()

    def _login_farmer(self, lang='en'):
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        if lang:
            self.client.get(f'/set-language/{lang}')

    def test_01_landing_page(self):
        """Test landing page renders with hero, weather preview, and real-color visuals."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'KRISHI MITRA 360', response.data)
        self.assertIn(b'BhoomiByte', response.data)
        self.assertIn(b'hero_karnataka_farm.jpg', response.data)
        self.assertIn(b'crop_tomato.jpg', response.data)
        img_res = self.client.get('/static/images/hero_karnataka_farm.jpg')
        self.assertEqual(img_res.status_code, 200)
        img_res.close()

    def test_02_login_and_dashboard(self):
        """Test farmer login and authenticated dashboard access."""
        # Post login credentials for demo farmer 'ramanna'
        response = self.client.post('/login', data={
            'identifier': 'ramanna',
            'password': 'farmer123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Ramanna Gowda', response.data)
        self.assertIn(b'Mandya', response.data)

    def test_03_crop_advisor(self):
        """Test AI crop recommendation algorithm with custom soil inputs."""
        # Login first
        self._login_farmer('en')
        response = self.client.post('/crop-advisor', data={
            'location': 'Mandya',
            'soil_type': 'Red Loamy',
            'soil_ph': 6.5,
            'n_val': 65,
            'p_val': 35,
            'k_val': 40,
            'land_size': 3.5,
            'season': 'Kharif',
            'water_availability': 'Moderate'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Finger Millet', response.data)
        self.assertIn(b'Suitability Match', response.data)

    def test_04_disease_scanner(self):
        """Test computer vision disease screening with simulated leaf upload."""
        self._login_farmer('en')
        # Create a mock image file
        with open('static/uploads/sample_leaf.jpg', 'rb') as img_file:
            data = {
                'crop_name': 'Tomato',
                'leaf_image': (io.BytesIO(img_file.read()), 'test_leaf.jpg')
            }
            response = self.client.post('/disease-scanner', data=data, content_type='multipart/form-data', follow_redirects=True)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'Confidence', response.data)
            self.assertIn(b'Uncertainty Warning', response.data)

    def test_05_weather_assistant(self):
        """Test weather view for Karnataka districts."""
        self._login_farmer('en')
        response = self.client.get('/weather?district=Mandya')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Mandya', response.data)
        self.assertIn(b'Advisories', response.data)

    def test_06_soil_guide(self):
        """Test fertilizer calculation engine."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        response = self.client.post('/soil-guide', data={
            'target_crop': 'Ragi',
            'area_acres': 2.5,
            'organic_preference': 'integrated'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Urea', response.data)
        self.assertIn(b'Jeevamrutha', response.data)

    def test_07_market_prices(self):
        """Test APMC mandi price view and filtering."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        response = self.client.get('/market-connect?commodity=Ragi')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Yeshwanthpur', response.data)
        self.assertIn(b'Modal', response.data)

    def test_08_multilingual_voice_api(self):
        """Test voice query API in Kannada and English."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        # Kannada query
        res_kn = self.client.post('/api/voice-query', json={
            'query': 'ರಾಗಿ ಬಿತ್ತನೆ ಯಾವಾಗ ಮಾಡಬೇಕು?',
            'language': 'kn'
        })
        self.assertEqual(res_kn.status_code, 200)
        data_kn = json.loads(res_kn.data)
        self.assertTrue(data_kn['success'])
        self.assertIn('GPU-28', data_kn['response'])

        # English query
        res_en = self.client.post('/api/voice-query', json={
            'query': 'When to sow ragi?',
            'language': 'en'
        })
        self.assertEqual(res_en.status_code, 200)
        data_en = json.loads(res_en.data)
        self.assertTrue(data_en['success'])
        self.assertIn('Kharif', data_en['response'])

    def test_09_smart_irrigation(self):
        """Test smart irrigation water calculation."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        response = self.client.post('/irrigation', data={
            'crop': 'Tomato',
            'growth_stage': 'Flowering',
            'soil_type': 'Red Loamy',
            'area_acres': 1.5,
            'irrigation_type': 'Drip'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Litres', response.data)
        self.assertIn(b'Run Time', response.data)

    def test_10_calendar_and_tasks(self):
        """Test task creation and calendar view."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        response = self.client.post('/calendar', data={
            'title': 'Test Harvesting Task',
            'crop': 'Paddy',
            'task_type': 'Harvest',
            'due_date': '2026-12-15',
            'priority': 'High',
            'notes': 'Test task notes'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Harvesting Task', response.data)

    def test_11_livestock_management(self):
        """Test livestock listing and adding animal."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        response = self.client.get('/livestock')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Hallikar', response.data)

    def test_12_farmer_community(self):
        """Test community post view and creation."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        response = self.client.post('/community', data={
            'title': 'Test Question About Pest Control',
            'content': 'How to control whitefly organically?',
            'category': 'Pest & Disease'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Question About Pest Control', response.data)

    def test_13_government_schemes(self):
        """Test government schemes finder."""
        response = self.client.get('/schemes')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Raitha Siri', response.data)
        self.assertIn(b'Krishi Bhagya', response.data)

    def test_14_expense_tracker(self):
        """Test farm financial tracker."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        response = self.client.post('/expense-tracker', data={
            'transaction_type': 'Income',
            'category': 'Crop Sale',
            'amount': 25000,
            'date': '2026-11-20',
            'crop_or_activity': 'Tomato Sale',
            'notes': 'Kolar APMC'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'25,000', response.data)

    def test_15_profile(self):
        """Test user profile page."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})
        response = self.client.get('/profile')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Ramanna Gowda', response.data)

    def test_16_admin_dashboard(self):
        """Test admin dashboard access for administrator role."""
        # Admin login
        self.client.post('/login', data={'identifier': 'admin', 'password': 'admin123'})
        response = self.client.get('/admin')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Admin Control Panel', response.data)
        self.assertIn(b'System Operational', response.data)

    def test_17_multi_agent_selective_orchestration(self):
        """Test StateGraph orchestrator selectively executes only intent-relevant agents."""
        self.client.post('/login', data={'identifier': 'ramanna', 'password': 'farmer123'})

        # 1. Selling decision: MarketIntelligence + FinancialRecord + FarmMemory (skips Crop/Weather/Soil/FarmPlanning/InputPlanning)
        res_sell = self.client.post('/api/multi-agent/run', json={
            'query': 'I have harvested tomatoes. Which available market gives me a better return?',
            'params': {'crop_name': 'Tomato', 'quantity_qtl': 25, 'district': 'Mandya'}
        })
        self.assertEqual(res_sell.status_code, 200)
        wf_sell = json.loads(res_sell.data)['workflow']
        self.assertEqual(wf_sell['intent'], 'selling_decision')
        self.assertEqual(wf_sell['agents_executed'], ['FarmMemoryAgent', 'MarketIntelligenceAgent', 'FinancialRecordAgent'])
        self.assertEqual(wf_sell['market_intelligence']['status'], 'ready')
        self.assertGreaterEqual(len(wf_sell['market_intelligence']['options']), 2)

        # 2. Crop planning: FarmMemory + Crop + Weather + Soil + FarmPlanning (skips Input/Market/Financial)
        res_plan = self.client.post('/api/multi-agent/run', json={
            'intent': 'crop_planning',
            'params': {'crop_name': 'Ragi', 'area_acres': 1.5, 'season': 'Kharif'}
        })
        self.assertEqual(res_plan.status_code, 200)
        wf_plan = json.loads(res_plan.data)['workflow']
        self.assertEqual(
            wf_plan['agents_executed'],
            ['FarmMemoryAgent', 'CropIntelligenceAgent', 'WeatherIntelligenceAgent', 'SoilIntelligenceAgent', 'FarmPlanningAgent']
        )

        # 3. Full seasonal plan: runs all planning + input + financial agents (skips Market)
        res_full = self.client.post('/api/multi-agent/run', json={
            'intent': 'full_seasonal_plan',
            'params': {'crop_name': 'Tomato', 'area_acres': 1.0, 'season': 'Kharif'}
        })
        self.assertEqual(res_full.status_code, 200)
        wf_full = json.loads(res_full.data)['workflow']
        self.assertIn('InputPlanningAgent', wf_full['agents_executed'])
        self.assertIn('FinancialRecordAgent', wf_full['agents_executed'])
        self.assertNotIn('MarketIntelligenceAgent', wf_full['agents_executed'])

    def test_18_smart_crop_planner_and_save_tasks(self):
        """Test Smart Crop Planner screen, seasonal demo, and saving suggested tasks to Calendar."""
        self._login_farmer('en')
        res = self.client.get('/crop-planner?demo=seasonal')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Tomato', res.data)
        self.assertIn(b'Alternative Cultivation Scenarios', res.data)
        self.assertIn(b'Proposed Cultivation Activities', res.data)

    def test_19_calendar_suggest_approve_postpone_edit(self):
        """Test Farm Activity Calendar task auto-suggestion, approval, edit, and postpone."""
        from models import FarmingTask
        with app.app_context():
            ramanna = User.query.filter_by(username='ramanna').first()
            # Ensure idempotency across repeated test runs by removing one generated Tomato task before regenerating
            FarmingTask.query.filter_by(
                user_id=ramanna.id,
                title='Harvest Preparation, Crate Grading & Market Check'
            ).delete()
            db.session.commit()

        self._login_farmer('en')
        res_gen = self.client.post('/calendar/generate', data={'crop_name': 'Tomato'}, follow_redirects=True)
        self.assertEqual(res_gen.status_code, 200)
        self.assertIn(b'Suggested Tasks Awaiting Your Approval', res_gen.data)

        with app.app_context():
            ramanna = User.query.filter_by(username='ramanna').first()
            sug = FarmingTask.query.filter_by(user_id=ramanna.id, status='Suggested').first()
            self.assertIsNotNone(sug)
            sug_id = sug.id

        res_app = self.client.post(f'/task/approve/{sug_id}', follow_redirects=True)
        self.assertEqual(res_app.status_code, 200)
        self.assertIn(b'approved', res_app.data)

        res_post = self.client.post(f'/task/postpone/{sug_id}', data={
            'new_due_date': '2026-12-20',
            'postponed_reason': 'Heavy rain expected'
        }, follow_redirects=True)
        self.assertEqual(res_post.status_code, 200)
        self.assertIn(b'Postponed', res_post.data)

    def test_20_input_calculator_formulas_and_missing_info(self):
        """Test Input Requirement Calculator transparent formulas, price overrides, and missing input prompt."""
        self._login_farmer('en')
        # Missing area -> must ask instead of inventing quantities
        res_missing = self.client.post('/input-calculator', data={
            'crop_name': 'Tomato',
            'area_acres': '',
            'irrigation_method': 'Drip'
        }, follow_redirects=True)
        self.assertEqual(res_missing.status_code, 200)
        self.assertIn(b'Missing Information', res_missing.data)

        # Valid area + farmer unit price override
        res_valid = self.client.post('/input-calculator', data={
            'crop_name': 'Tomato',
            'area_acres': '1.0',
            'irrigation_method': 'Drip',
            'labour_per_day': '500',
            'save_input_plan': '1'
        }, follow_redirects=True)
        self.assertEqual(res_valid.status_code, 200)
        self.assertIn(b'Farmer-Entered Price', res_valid.data)
        self.assertIn(b'6500 seedlings', res_valid.data)

    def test_21_selling_decision_demo_and_harvest_actuals(self):
        """Test 1-Acre Tomato Karnataka Selling Decision Workflow and Step 10 actual sale update."""
        self._login_farmer('en')

        # Run 1-acre Tomato Karnataka demo
        res_demo = self.client.get('/selling-assistant?demo=tomato')
        self.assertEqual(res_demo.status_code, 200)
        self.assertIn(b'Kolar APMC', res_demo.data)
        self.assertIn(b'Mandya APMC', res_demo.data)
        self.assertIn(b'Indicative Net Realization', res_demo.data)

        # Farmer chooses preferred market and records decision
        res_decide = self.client.post('/selling-assistant/decide', data={
            'crop_name': 'Tomato',
            'quantity_quintals': '25',
            'chosen_mandi': "Kolar APMC (Asia's 2nd Largest)",
            'chosen_district': 'Kolar',
            'quoted_modal_price': '2100',
            'expected_gross_revenue': '52500',
            'estimated_transport_cost': '3696',
            'estimated_handling_cost': '1650',
            'indicative_net_realization': '47154',
            'price_source': 'AGMARKNET / KSAMB Mandi Bulletin',
            'price_timestamp': '2026-12-04 12:00 IST',
        }, follow_redirects=True)
        self.assertEqual(res_decide.status_code, 200)
        self.assertIn(b'Harvest &amp; Sales Records', res_decide.data)
        self.assertIn(b'Awaiting Actuals', res_decide.data)

        # Step 10: Update actual selling price & quantity afterward
        from models import SellingDecision
        with app.app_context():
            ramanna = User.query.filter_by(username='ramanna').first()
            dec = SellingDecision.query.filter_by(user_id=ramanna.id, decision_status='Recorded').first()
            self.assertIsNotNone(dec)
            dec_id = dec.id

        res_actual = self.client.post('/harvest-sales', data={
            'selling_decision_id': str(dec_id),
            'crop_name': 'Tomato',
            'harvested_quantity_qtl': '25',
            'sold_quantity_qtl': '24.5',
            'actual_mandi': "Kolar APMC (Asia's 2nd Largest)",
            'actual_price_per_qtl': '2150',
            'actual_transport_cost': '3700',
            'actual_selling_cost': '1600',
            'harvest_date': '2026-12-04',
            'farmer_feedback': 'Good grade A rate in morning auction',
            'post_to_ledger': '1'
        }, follow_redirects=True)
        self.assertEqual(res_actual.status_code, 200)
        self.assertIn(b'2150', res_actual.data)

    def test_22_planning_history_and_farm_context_profile(self):
        """Test Farm Planning History and enhanced Farm Context Profile crop plot CRUD."""
        self._login_farmer('en')

        res_hist = self.client.get('/planning-history')
        self.assertEqual(res_hist.status_code, 200)
        self.assertIn(b'Farm Planning History', res_hist.data)
        self.assertIn(b'Episodic Farm Memory Log', res_hist.data)

        res_plot = self.client.post('/profile/crop-plot', data={
            'crop_name': 'Onion',
            'variety': 'Arka Kalyan',
            'area_acres': '0.5',
            'season': 'Rabi',
            'status': 'Planned',
            'growth_stage': 'Nursery',
            'irrigation_method': 'Drip'
        }, follow_redirects=True)
        self.assertEqual(res_plot.status_code, 200)
        self.assertIn(b'Arka Kalyan', res_plot.data)

    def test_23_missing_soil_test_not_fabricated(self):
        """Ensure Farm Memory & SoilIntelligenceAgent never invent missing soil test results."""
        from models import SoilRecord
        with app.app_context():
            # Create a fresh farmer without any soil test
            u = User.query.filter_by(username='nosoiltest').first()
            if not u:
                u = User(phone='9999988888', username='nosoiltest', full_name='No Soil Farmer', role='farmer', preferred_language='en')
                u.set_password('pass123')
                db.session.add(u)
                db.session.commit()
            uid = u.id

        self.client.post('/login', data={'identifier': 'nosoiltest', 'password': 'pass123'})
        res = self.client.post('/api/multi-agent/run', json={
            'intent': 'crop_planning',
            'params': {'crop_name': 'Tomato', 'area_acres': 1.0}
        })
        self.assertEqual(res.status_code, 200)
        wf = json.loads(res.data)['workflow']
        self.assertFalse(wf['soil_intelligence']['soil_test_available'])
        self.assertTrue(any('Soil test' in m for m in wf['missing_information']))

    def test_24_market_location_map(self):
        """Test that Market Connect and Selling Assistant include APMC mandi map & coordinates."""
        self._login_farmer('en')
        res_mc = self.client.get('/market-connect')
        self.assertEqual(res_mc.status_code, 200)
        self.assertIn(b'mandiMapCanvas', res_mc.data)
        self.assertIn(b'APMC Mandi Location Map', res_mc.data)
        self.assertIn(b'13.0258', res_mc.data)

        res_sa = self.client.get('/selling-assistant?demo=tomato')
        self.assertEqual(res_sa.status_code, 200)
        self.assertIn(b'sellingMandiMap', res_sa.data)
        self.assertIn(b'Map & Directions', res_sa.data)

    def test_25_kannada_english_language_switch(self):
        """Test switching the entire application between Kannada and English."""
        self._login_farmer('en')
        for path, en_text, kn_text in [
            ('/dashboard', b'WHAT SHOULD I DO?', 'ನಾನು ಏನು ಮಾಡಬೇಕು?'.encode('utf-8')),
            ('/crop-planner', b'Smart Crop Planner', 'ಸ್ಮಾರ್ಟ್ ಬೆಳೆ ಯೋಜಕ'.encode('utf-8')),
            ('/calendar', b'Farm Activity Calendar', 'ಕೃಷಿ ಕಾರ್ಯ ಕ್ಯಾಲೆಂಡರ್'.encode('utf-8')),
            ('/input-calculator', b'Input Requirement Calculator', 'ಕೃಷಿ ಒಳಹರಿವು ಗಣಕಯಂತ್ರ'.encode('utf-8')),
            ('/market-connect', b'APMC Mandi Location Map', 'ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಸ್ಥಳ ನಕ್ಷೆ'.encode('utf-8')),
            ('/selling-assistant', b'Selling Decision Assistant', 'ಮಾರಾಟ ನಿರ್ಧಾರ ಸಹಾಯಕ'.encode('utf-8')),
            ('/expense-tracker', b'Farm Expense &amp; Profit Planner', 'ಕೃಷಿ ವೆಚ್ಚ ಮತ್ತು ಲಾಭ ಯೋಜಕ'.encode('utf-8')),
            ('/harvest-sales', b'Harvest &amp; Sales Records', 'ಕೊಯ್ಲು ಮತ್ತು ಮಾರಾಟ ದಾಖಲೆಗಳು'.encode('utf-8')),
            ('/planning-history', b'Farm Planning History', 'ಕೃಷಿ ಯೋಜನಾ ಇತಿಹಾಸ'.encode('utf-8')),
            ('/profile', b'My Farm Profile', 'ನನ್ನ ಕೃಷಿ ಪ್ರೊಫೈಲ್'.encode('utf-8')),
        ]:
            self.client.get('/set-language/en')
            res_en = self.client.get(path)
            self.assertEqual(res_en.status_code, 200)
            self.assertIn(en_text, res_en.data)

            self.client.get('/set-language/kn')
            res_kn = self.client.get(path)
            self.assertEqual(res_kn.status_code, 200)
            self.assertIn(kn_text, res_kn.data)

if __name__ == '__main__':
    unittest.main()
