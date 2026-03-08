from flask import (Flask, render_template, request, jsonify,
                   session, redirect, url_for, send_file, abort)
import sqlite3, os, hashlib, io
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = "tourvista_2025_secure"
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tourvista.db")

def query(sql, params=()):
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    rows = con.execute(sql, params).fetchall()
    con.close(); return [dict(r) for r in rows]

def run(sql, params=()):
    con = sqlite3.connect(DB)
    cur = con.execute(sql, params); con.commit()
    lid = cur.lastrowid; con.close(); return lid

def hash_pw(p): return hashlib.sha256(p.encode()).hexdigest()

def admin_only(f):
    @wraps(f)
    def dec(*a, **kw):
        if not session.get("admin"): return redirect(url_for("admin_login"))
        return f(*a, **kw)
    return dec

# ─── DB INIT ────────────────────────────────────────────────
def init_db():
    con = sqlite3.connect(DB); c = con.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE, password TEXT, name TEXT);
        CREATE TABLE IF NOT EXISTS destinations(id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, country TEXT, category TEXT, rating REAL, price_inr REAL,
            duration TEXT, description TEXT, image_url TEXT, gallery TEXT,
            highlights TEXT, best_time TEXT, language TEXT,
            lat REAL DEFAULT 0, lng REAL DEFAULT 0,
            e_police TEXT, e_ambulance TEXT, e_fire TEXT,
            e_helpline TEXT, e_hospital TEXT, e_notes TEXT);
        CREATE TABLE IF NOT EXISTS hotels(id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, destination_id INTEGER, stars INTEGER, price_inr REAL,
            amenities TEXT, address TEXT, image_url TEXT, description TEXT,
            checkin TEXT, checkout TEXT);
        CREATE TABLE IF NOT EXISTS guides(id INTEGER PRIMARY KEY AUTOINCREMENT,
            destination_id INTEGER, name TEXT, photo TEXT, languages TEXT,
            speciality TEXT, experience TEXT, phone TEXT, email TEXT,
            rating REAL, bio TEXT);
        CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, destination_id INTEGER, duration TEXT, price_inr REAL,
            includes TEXT, description TEXT, image_url TEXT, tag TEXT);
        CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, destination_id INTEGER, rating INTEGER,
            comment TEXT, date TEXT, avatar_letter TEXT);
        CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_ref TEXT, passenger_name TEXT, email TEXT, phone TEXT,
            nationality TEXT, passport TEXT, booking_type TEXT, item_name TEXT,
            item_id INTEGER, check_in TEXT, check_out TEXT, guests INTEGER,
            total_inr REAL, payment_method TEXT, payment_status TEXT DEFAULT 'Paid',
            status TEXT DEFAULT 'Confirmed', special_requests TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS email_log(id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_ref TEXT, to_email TEXT, subject TEXT, body TEXT,
            sent_at DATETIME DEFAULT CURRENT_TIMESTAMP);
    """)

    # Admin
    if c.execute("SELECT COUNT(*) FROM admins").fetchone()[0] == 0:
        c.execute("INSERT INTO admins(username,password,name) VALUES(?,?,?)",
                  ("admin", hash_pw("tourvista123"), "TourVista Admin"))

    # ── DESTINATIONS ────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM destinations").fetchone()[0] == 0:
        dests = [
("Taj Mahal, Agra","India","Heritage",4.9,8500,"3 Days",
"One of the Seven Wonders — ivory-white marble mausoleum built by Emperor Shah Jahan. A UNESCO World Heritage Site and eternal symbol of love.",
"https://images.unsplash.com/photo-1564507592333-c60657eea523?w=900&q=80",
"https://images.unsplash.com/photo-1548013146-72479768bada?w=600&q=80|https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=600&q=80|https://images.unsplash.com/photo-1598091383021-15ddea10925d?w=600&q=80|https://images.unsplash.com/photo-1585135497273-1a86b09fe70e?w=600&q=80",
"Taj Mahal Sunrise|Agra Fort|Mehtab Bagh|Fatehpur Sikri|Marble Crafts","Oct–Mar","Hindi, English",27.1751,78.0421,
"100","102","101","1800-11-1363","SN Medical College: +91 562 2521450","Carry original ID. Dress modestly. Tripod not allowed. Beware touts near East Gate."),

("Kerala Backwaters","India","Nature",4.8,12000,"5 Days",
"A magical network of lagoons and canals by the Arabian Sea. Houseboat stays, Kathakali performances and Ayurvedic treatments await.",
"https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=900&q=80",
"https://images.unsplash.com/photo-1593693397690-362cb9666fc2?w=600&q=80|https://images.unsplash.com/photo-1609132718484-cc90df3417f8?w=600&q=80|https://images.unsplash.com/photo-1548574505-5e239809ee19?w=600&q=80|https://images.unsplash.com/photo-1568454537842-d933259bb258?w=600&q=80",
"Houseboat Cruise|Alleppey Lagoon|Kathakali Show|Spice Plantation|Munnar Hills","Sep–Mar","Malayalam, English",9.4981,76.3388,
"100","102","101","1800-425-4747","Medical Trust Hospital Kochi: +91 484 2358001","Monsoon Jun–Aug: avoid houseboats. Watch for crocodiles near isolated banks."),

("Rajasthan Desert","India","Adventure",4.8,15000,"7 Days",
"The Land of Kings — golden dunes, ornate palaces and the Thar Desert. Camel safaris under a million stars and magnificent Rajput forts.",
"https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?w=900&q=80",
"https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=600&q=80|https://images.unsplash.com/photo-1599661046289-e31897846e41?w=600&q=80|https://images.unsplash.com/photo-1570458436416-b8fcccfe883f?w=600&q=80|https://images.unsplash.com/photo-1533929736458-ca588d08c8be?w=600&q=80",
"Camel Safari|Jaisalmer Fort|Mehrangarh Fort|Pushkar Fair|Blue City Jodhpur","Oct–Feb","Hindi, Rajasthani, English",27.0238,74.2179,
"100","102","101","1363","SMS Hospital Jaipur: +91 141 2518501","Summer exceeds 48°C — avoid May–Jun. Stay hydrated. Desert storms sudden."),

("Varanasi","India","Heritage",4.7,6000,"3 Days",
"One of the world's oldest cities — sacred Ganges ghats, evening Aarti ceremonies and ancient temples define an experience that touches the soul.",
"https://images.unsplash.com/photo-1561361058-c24cecae35ca?w=900&q=80",
"https://images.unsplash.com/photo-1545579133-99bb5ad189be?w=600&q=80|https://images.unsplash.com/photo-1605640840605-14ac1855827b?w=600&q=80|https://images.unsplash.com/photo-1567191252443-c1b2ce9a5f3d?w=600&q=80|https://images.unsplash.com/photo-1569683795645-e0ca7c6d82c1?w=600&q=80",
"Ganga Aarti|Dashashwamedh Ghat|Kashi Vishwanath|Sarnath|Silk Weaving","Oct–Mar","Hindi, English",25.3176,82.9739,
"100","102","101","1800-11-1363","BHU Hospital: +91 542 2367568","Do not drink Ganga water. Watch belongings at ghats. Negotiate boat price first."),

("Leh Ladakh","India","Adventure",4.9,18000,"7 Days",
"The land of high passes — dramatic Himalayan landscapes, Buddhist monasteries and pristine Pangong Tso lake.",
"https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=900&q=80",
"https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=600&q=80|https://images.unsplash.com/photo-1544197150-b99a580bb7a8?w=600&q=80|https://images.unsplash.com/photo-1573599852326-2d4da0bbe613?w=600&q=80|https://images.unsplash.com/photo-1486911278844-a81c5267e227?w=600&q=80",
"Pangong Lake|Khardung La Pass|Thiksey Monastery|Nubra Valley|Royal Enfield Ride","Jun–Sep","Ladakhi, Hindi, English",34.1526,77.5771,
"100","102","101","01982-252012","SNM Hospital Leh: +91 1982 252360","Altitude sickness above 3500m — acclimatise 2 days. Carry Diamox. No solo treks."),

("Goa","India","Beach",4.7,9000,"4 Days",
"India's beach paradise — golden shores, Portuguese churches, vibrant nightlife and fresh seafood.",
"https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=900&q=80",
"https://images.unsplash.com/photo-1591197172062-c718f82aba20?w=600&q=80|https://images.unsplash.com/photo-1548574505-5e239809ee19?w=600&q=80|https://images.unsplash.com/photo-1596178060671-7a80dc8059ea?w=600&q=80|https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=600&q=80",
"Baga Beach|Old Goa Churches|Dudhsagar Falls|Night Markets|Water Sports","Nov–Feb","Konkani, English",15.2993,74.1240,
"100","102","101","1800-209-1313","Goa Medical College: +91 832 2458700","Jellyfish season — watch beach flags. Drug peddling illegal, severe penalties."),

("Andaman Islands","India","Beach",4.9,22000,"5 Days",
"Pristine Bay of Bengal archipelago — turquoise waters, white-sand beaches and Asia's finest scuba diving.",
"https://images.unsplash.com/photo-1559494007-9f5847c49d94?w=900&q=80",
"https://images.unsplash.com/photo-1544551763-77ef2d0cfc6c?w=600&q=80|https://images.unsplash.com/photo-1583508915901-b5f84c1dcde1?w=600&q=80|https://images.unsplash.com/photo-1547471080-7cc2caa01a7e?w=600&q=80|https://images.unsplash.com/photo-1455156218388-5e61b526818b?w=600&q=80",
"Radhanagar Beach|Cellular Jail|Scuba Diving|Havelock Island|Mangrove Kayak","Oct–May","Hindi, English",11.7401,92.6586,
"100","102","101","03192-232694","GB Pant Hospital Port Blair: +91 3192 232102","Tribal reserve areas strictly off-limits. Strong currents — obey flags. Limited ATMs."),

("Mysore","India","Heritage",4.7,7000,"3 Days",
"City of Palaces — Mysore Palace, sandalwood markets, silk sarees and the grand Dasara festival.",
"https://images.unsplash.com/photo-1580060839134-75a5edca2e99?w=900&q=80",
"https://images.unsplash.com/photo-1607427293702-036707fd3536?w=600&q=80|https://images.unsplash.com/photo-1604935067032-92756b2e9b04?w=600&q=80|https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=600&q=80|https://images.unsplash.com/photo-1570458436416-b8fcccfe883f?w=600&q=80",
"Mysore Palace|Chamundi Hills|Devaraja Market|Brindavan Gardens|Silk Factory","Oct–Feb","Kannada, English",12.2958,76.6394,
"100","102","101","1800-425-4747","K.R. Hospital: +91 821 2520044","Palace crowded Sunday evenings — visit weekday mornings. Book Dasara 3 months ahead."),

("Darjeeling","India","Nature",4.7,11000,"4 Days",
"Queen of Hills — iconic tea estates, UNESCO Toy Train, panoramic Kanchenjunga views and Nepali culture.",
"https://images.unsplash.com/photo-1544085311-11a028465b03?w=900&q=80",
"https://images.unsplash.com/photo-1571401835393-8c5f35328320?w=600&q=80|https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=600&q=80|https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=600&q=80|https://images.unsplash.com/photo-1544197150-b99a580bb7a8?w=600&q=80",
"Tiger Hill Sunrise|Toy Train|Tea Garden Tour|Himalayan Zoo|Batasia Loop","Mar–May, Oct–Nov","Nepali, Bengali, English",27.0410,88.2663,
"100","102","101","1800-345-3748","Darjeeling District Hospital: +91 354 2252236","Landslides Jun–Sep — check road conditions. Toy Train advance booking essential."),

("Paris","France","City",4.9,95000,"7 Days",
"The City of Light — Eiffel Tower, Louvre, romantic cafes, haute cuisine and iconic Haussmann boulevards.",
"https://images.unsplash.com/photo-1499856871958-5b9627545d1a?w=900&q=80",
"https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=600&q=80|https://images.unsplash.com/photo-1541781774459-bb2af2f05b55?w=600&q=80|https://images.unsplash.com/photo-1543349689-9a4d426bee8e?w=600&q=80|https://images.unsplash.com/photo-1522093007474-d86e9bf7ba6f?w=600&q=80",
"Eiffel Tower|Louvre Museum|Seine Cruise|Montmartre|Versailles Palace","Apr–Jun, Sep–Oct","French, English",48.8566,2.3522,
"17","15","18","3264","Hopital Lariboisiere: +33 1 49 95 65 65","Pickpockets at Eiffel Tower and Metro — use money belt. EU Emergency: 112."),

("Maldives","Maldives","Beach",5.0,185000,"5 Days",
"Crystal-clear atolls, private overwater bungalows above coral reefs and bioluminescent beaches.",
"https://images.unsplash.com/photo-1514282401047-d79a71a590e8?w=900&q=80",
"https://images.unsplash.com/photo-1573843981267-be1999ff37cd?w=600&q=80|https://images.unsplash.com/photo-1540202404-a2f29cf7cb1f?w=600&q=80|https://images.unsplash.com/photo-1551918120-9739cb430c6d?w=600&q=80|https://images.unsplash.com/photo-1439066615861-d1af74d74000?w=600&q=80",
"Overwater Villas|Snorkeling|Dolphin Watching|Sunset Cruises|Reef Diving","Nov–Apr","Dhivehi, English",3.2028,73.2207,
"119","102","118","1800","ADK Hospital Male: +960 331 3553","Coral touching prohibited. Reef-safe sunscreen only. Alcohol only at resort islands."),

("Kyoto","Japan","Culture",4.8,118000,"6 Days",
"Japan's ancient capital — Buddhist temples, Zen gardens, geisha districts and spectacular cherry blossoms.",
"https://images.unsplash.com/photo-1545569341-9eb8b30979d9?w=900&q=80",
"https://images.unsplash.com/photo-1524413840807-0c3cb6fa808d?w=600&q=80|https://images.unsplash.com/photo-1528360983277-13d401cdc186?w=600&q=80|https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?w=600&q=80|https://images.unsplash.com/photo-1542051841857-5f90071e7989?w=600&q=80",
"Fushimi Inari|Bamboo Forest|Kinkaku-ji|Gion Geisha District|Tea Ceremony","Mar–May, Oct–Nov","Japanese, English",35.0116,135.7681,
"110","119","119","050-3816-2787","Kyoto University Hospital: +81 75 751 3111","Visit Fushimi Inari at dawn. Do not photograph geishas without consent."),

("Santorini","Greece","Beach",4.9,140000,"5 Days",
"Whitewashed villages on volcanic caldera cliffs — legendary Oia sunsets, black-sand beaches and ancient Minoan ruins.",
"https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?w=900&q=80",
"https://images.unsplash.com/photo-1533105079780-92b9be482077?w=600&q=80|https://images.unsplash.com/photo-1613395877344-13d4a8e0d49e?w=600&q=80|https://images.unsplash.com/photo-1601581875309-fafbf2d3ed3a?w=600&q=80|https://images.unsplash.com/photo-1555993539-1732b0258235?w=600&q=80",
"Oia Sunset|Wine Tasting|Volcano Tour|Black Sand Beach|Akrotiri Ruins","May–Oct","Greek, English",36.3932,25.4615,
"100","166","199","1572","Santorini Health Centre: +30 22860 22237","Steep paths in Oia — dangerous in heat. Black sand beach very hot — wear footwear."),

("Dubai","UAE","City",4.8,132000,"5 Days",
"World's most ambitious city — Burj Khalifa, Palm Jumeirah, indoor ski slopes and magnificent desert safaris.",
"https://images.unsplash.com/photo-1518684079-3c830dcef090?w=900&q=80",
"https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=600&q=80|https://images.unsplash.com/photo-1580674684081-7617fbf3d745?w=600&q=80|https://images.unsplash.com/photo-1540574163026-643d667e2b7c?w=600&q=80|https://images.unsplash.com/photo-1549924231-f129b911e442?w=600&q=80",
"Burj Khalifa|Desert Safari|Palm Jumeirah|Gold Souk|Ski Dubai","Oct–Apr","Arabic, English",25.2048,55.2708,
"999","998","997","600522223","Rashid Hospital: +971 4 219 2000","Public affection illegal. Don't photograph government buildings. No eating in public during Ramadan."),

("Machu Picchu","Peru","Adventure",4.9,125000,"6 Days",
"Legendary Incan citadel at 2430m — shrouded in morning mist and offering the most awe-inspiring archaeological experience on Earth.",
"https://images.unsplash.com/photo-1526392060635-9d6019884377?w=900&q=80",
"https://images.unsplash.com/photo-1587595431973-160d0d94add1?w=600&q=80|https://images.unsplash.com/photo-1548877965-47f8267b0a80?w=600&q=80|https://images.unsplash.com/photo-1576999655928-9d7a94e1cb4e?w=600&q=80|https://images.unsplash.com/photo-1539768942893-daf53e448371?w=600&q=80",
"Inca Trail Trek|Sun Gate|Sacred Valley|Aguas Calientes|Cusco Cathedral","May–Sep","Spanish, English",-13.1631,-72.5450,
"105","106","116","574-8000","Hospital Regional del Cusco: +51 84 227 661","Book tickets 3 months ahead. Altitude sickness above 2400m — acclimatise in Cusco."),

("Kenya Safari","Kenya","Adventure",4.9,162000,"8 Days",
"Witness the Great Migration — 1.5 million wildebeest across the Maasai Mara and all of Africa's Big Five.",
"https://images.unsplash.com/photo-1516426122078-c23e76319801?w=900&q=80",
"https://images.unsplash.com/photo-1547970810-dc1eac37d174?w=600&q=80|https://images.unsplash.com/photo-1504432842672-1a79f78e4084?w=600&q=80|https://images.unsplash.com/photo-1535941339077-2dd1c7963098?w=600&q=80|https://images.unsplash.com/photo-1516426122078-c23e76319801?w=600&q=80",
"Big Five Safari|Great Migration|Maasai Village|Hot Air Balloon|Sundowner","Jul–Oct","Swahili, English",-1.4061,35.0078,
"999","999","999","020 604 1050","Nairobi Hospital: +254 20 284 5000","Yellow fever vaccination required. Malaria prophylaxis essential. Never exit safari vehicle."),

("Bali","Indonesia","Beach",4.8,74000,"7 Days",
"Island of Gods — lush rice terraces, ancient Hindu temples, world-class surfing and spiritual ceremonies.",
"https://images.unsplash.com/photo-1537953773345-d172ccf13cf1?w=900&q=80",
"https://images.unsplash.com/photo-1552733407-5d5c46c3bb3b?w=600&q=80|https://images.unsplash.com/photo-1539367628448-4bc5c9d171c8?w=600&q=80|https://images.unsplash.com/photo-1555400038-63f5ba517a47?w=600&q=80|https://images.unsplash.com/photo-1537996194471-e657df975ab4?w=600&q=80",
"Tanah Lot Temple|Tegallalang Rice Terrace|Uluwatu Sunset|Traditional Dance|Cooking Class","Apr–Oct","Balinese, English",-8.4095,115.1889,
"110","118","113","(0361) 224111","BIMC Hospital Kuta: +62 361 761263","Drug offences — death penalty. Dress modestly at temples. Avoid touching stray animals."),

("Amalfi Coast","Italy","Beach",4.8,148000,"6 Days",
"Dramatic cliffs draped with pastel villages, fragrant lemon groves and crystal-clear Mediterranean waters.",
"https://images.unsplash.com/photo-1555881400-74d7acaacd8b?w=900&q=80",
"https://images.unsplash.com/photo-1612927661194-4c52e3e8b70b?w=600&q=80|https://images.unsplash.com/photo-1534430480872-3498386e7856?w=600&q=80|https://images.unsplash.com/photo-1570854706073-9a9b9dc05cb7?w=600&q=80|https://images.unsplash.com/photo-1504280390367-361c6d9f38f4?w=600&q=80",
"Positano Village|Ravello Gardens|Boat Tour|Limoncello Tasting|Pompeii Ruins","May–Sep","Italian, English",40.6340,14.6027,
"113","118","115","06 4674","Ospedale Costa d Amalfi: +39 089 857 111","Amalfi Drive is one of the world's most dangerous roads — hire local drivers."),

("New York","USA","City",4.7,88000,"7 Days",
"The city that never sleeps — Manhattan skyline, Central Park, Broadway, Statue of Liberty and Times Square energy.",
"https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?w=900&q=80",
"https://images.unsplash.com/photo-1534430480872-3498386e7856?w=600&q=80|https://images.unsplash.com/photo-1522083165195-3424ed129620?w=600&q=80|https://images.unsplash.com/photo-1485871981521-5b1fd3805eee?w=600&q=80|https://images.unsplash.com/photo-1541264760988-92beeb6e4f9c?w=600&q=80",
"Times Square|Central Park|Statue of Liberty|Brooklyn Bridge|Metropolitan Museum","Apr–Jun, Sep–Nov","English",40.7128,-74.0060,
"911","911","911","311","NewYork-Presbyterian: +1 212 746 5454","911 for all emergencies. Keep belongings secure on subway. Tip 18-20%."),

("Petra","Jordan","Heritage",4.9,68000,"4 Days",
"The Rose City — Nabataean civilisation carved from rose-red sandstone, one of the New Seven Wonders.",
"https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=900&q=80",
"https://images.unsplash.com/photo-1580834341580-8c17a3a630ca?w=600&q=80|https://images.unsplash.com/photo-1548013146-72479768bada?w=600&q=80|https://images.unsplash.com/photo-1544551763-77ef2d0cfc6c?w=600&q=80|https://images.unsplash.com/photo-1509042239860-f550ce710b93?w=600&q=80",
"Treasury Al-Khazneh|Monastery|Royal Tombs|Siq Canyon|Petra by Night","Mar–May, Sep–Nov","Arabic, English",30.3285,35.4444,
"911","912","911","650-0000","Queen Rania Hospital: +962 3 215 6125","Very hot Jun–Aug — carry 3L water. Flash floods in Siq — obey ranger warnings."),

("Cape Town","South Africa","Nature",4.8,75000,"6 Days",
"Table Mountain, Cape of Good Hope, Boulders penguin colony, world-class wine estates and vibrant waterfront.",
"https://images.unsplash.com/photo-1580060839134-75a5edca2e99?w=900&q=80",
"https://images.unsplash.com/photo-1521405924367-d34c4e2aeace?w=600&q=80|https://images.unsplash.com/photo-1464207687429-7505649dae38?w=600&q=80|https://images.unsplash.com/photo-1599420186946-7b6fb4e297f0?w=600&q=80|https://images.unsplash.com/photo-1612438214708-f428a707dd4e?w=600&q=80",
"Table Mountain|Cape of Good Hope|Boulders Beach|Wine Route|Robben Island","Nov–Mar","Afrikaans, English",-33.9249,18.4241,
"10111","10177","107","082 788 4888","Groote Schuur Hospital: +27 21 404 9111","Avoid isolated areas after dark. Do not carry valuables visibly. Drive with doors locked."),

("Barcelona","Spain","City",4.8,92000,"6 Days",
"Gaudi masterpieces, Las Ramblas, Gothic Quarter, Boqueria market, Mediterranean beaches and electric nightlife.",
"https://images.unsplash.com/photo-1583422409516-2895a77efded?w=900&q=80",
"https://images.unsplash.com/photo-1579282240050-352db0a14c21?w=600&q=80|https://images.unsplash.com/photo-1539037116277-4db20889f2d4?w=600&q=80|https://images.unsplash.com/photo-1567785177885-33e1c07d31c8?w=600&q=80|https://images.unsplash.com/photo-1562883676-8c7feb83f09b?w=600&q=80",
"Sagrada Familia|Park Guell|Gothic Quarter|La Boqueria|Camp Nou","May–Jun, Sep–Oct","Spanish, English",41.3851,2.1734,
"092","061","080","932 141 340","Hospital Clinic Barcelona: +34 93 227 5400","Pickpockets on Las Ramblas — use money belt. Book Sagrada Familia 3 months ahead."),

("Singapore","Singapore","City",4.8,85000,"4 Days",
"Futuristic city-state — Gardens by the Bay, Marina Bay Sands infinity pool, Hawker Centre cuisine and world-class shopping.",
"https://images.unsplash.com/photo-1525625293386-3f8f99389edd?w=900&q=80",
"https://images.unsplash.com/photo-1565967511849-76a60a516170?w=600&q=80|https://images.unsplash.com/photo-1506439773649-6e0eb8cfb237?w=600&q=80|https://images.unsplash.com/photo-1553434320-0e88b5c78e25?w=600&q=80|https://images.unsplash.com/photo-1508009603885-50cf7c579365?w=600&q=80",
"Marina Bay Sands|Gardens by the Bay|Sentosa Island|Hawker Centre|Universal Studios","Feb–Apr","English, Mandarin, Malay",1.3521,103.8198,
"999","995","995","1800-736-2000","Singapore General Hospital: +65 6222 3322","Fines for littering and jaywalking. Tap water safe. Very safe city."),

("Istanbul","Turkey","Heritage",4.8,55000,"5 Days",
"Where East meets West — Hagia Sophia, Blue Mosque, Grand Bazaar and legendary Ottoman cuisine across two continents.",
"https://images.unsplash.com/photo-1524231757912-21f4fe3a7200?w=900&q=80",
"https://images.unsplash.com/photo-1541432901042-2d8bd64b4a9b?w=600&q=80|https://images.unsplash.com/photo-1570554886111-e80fcca6a029?w=600&q=80|https://images.unsplash.com/photo-1579209006751-2a75c74f4e0b?w=600&q=80|https://images.unsplash.com/photo-1504280390367-361c6d9f38f4?w=600&q=80",
"Hagia Sophia|Blue Mosque|Grand Bazaar|Topkapi Palace|Bosphorus Cruise","Apr–May, Sep–Oct","Turkish, English",41.0082,28.9784,
"155","112","110","444 0 543","Istanbul University Hospital: +90 212 414 2000","Dress modestly at mosques — cover head and remove shoes. Bargaining expected at Grand Bazaar."),

("Phuket","Thailand","Beach",4.7,52000,"5 Days",
"Thailand's largest island — crystal Andaman Sea, Phang Nga Bay karst, Buddhist temples and world-class street food.",
"https://images.unsplash.com/photo-1589394815804-964ed0be2eb5?w=900&q=80",
"https://images.unsplash.com/photo-1537996194471-e657df975ab4?w=600&q=80|https://images.unsplash.com/photo-1552465011-b4e21bf6e79a?w=600&q=80|https://images.unsplash.com/photo-1555993539-1732b0258235?w=600&q=80|https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=600&q=80",
"Patong Beach|Phang Nga Bay|Big Buddha|Old Phuket Town|Phi Phi Islands","Nov–Apr","Thai, English",7.8804,98.3923,
"191","1669","199","1155","Bangkok Hospital Phuket: +66 76 254 425","Red flag = no swimming. Tourist Police: 1155 (English). Use Grab app instead of tuk-tuks."),
        ]
        c.executemany("""INSERT INTO destinations(name,country,category,rating,price_inr,duration,
            description,image_url,gallery,highlights,best_time,language,lat,lng,
            e_police,e_ambulance,e_fire,e_helpline,e_hospital,e_notes)VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", dests)

    # ── HOTELS ──────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM hotels").fetchone()[0] == 0:
        c.executemany("INSERT INTO hotels VALUES(NULL,?,?,?,?,?,?,?,?,?,?)",[
            ("The Oberoi Amarvilas",1,5,45000,"Pool|Spa|Restaurant|Taj View|Butler","Taj East Gate Road, Agra","https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?w=800&q=80","5-star with uninterrupted Taj Mahal views from every room.","14:00","12:00"),
            ("Agra Budget Inn",1,3,3500,"WiFi|Breakfast|AC|Reception","Taj Ganj, Agra","https://images.unsplash.com/photo-1631049307264-da0ec9d70304?w=800&q=80","Clean comfortable stay near Taj East Gate.","13:00","11:00"),
            ("Kumarakom Lake Resort",2,5,32000,"Infinity Pool|Ayurvedic Spa|Houseboat|Restaurant|Yoga","Kumarakom, Kerala","https://images.unsplash.com/photo-1439066615861-d1af74d74000?w=800&q=80","Heritage lakeside resort on Vembanad Lake.","14:00","12:00"),
            ("Taj Lake Palace, Udaipur",3,5,55000,"Lake View|Pool|Boat Transfer|Spa|Fine Dining","Lake Pichola, Udaipur","https://images.unsplash.com/photo-1548438294-1ad5d5f4f063?w=800&q=80","Iconic marble palace floating on Lake Pichola.","14:00","12:00"),
            ("Le Meurice Paris",10,5,38000,"Pool|Spa|Restaurant|Gym|Concierge|Bar","228 Rue de Rivoli, Paris","https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800&q=80","5-star palace hotel with Michelin-starred dining and Louvre views.","15:00","12:00"),
            ("Overwater Villas Maldives",11,5,88000,"Private Pool|Dive Center|Spa|Butler|Water Sports","North Male Atoll","https://images.unsplash.com/photo-1573843981267-be1999ff37cd?w=800&q=80","Overwater bungalows with glass floors above the Indian Ocean.","15:00","11:00"),
            ("Kyoto Ryokan Onsen",12,4,23000,"Onsen|Tea Ceremony|Garden|Breakfast|Yukata","Arashiyama, Kyoto","https://images.unsplash.com/photo-1590541874618-7c40df48059d?w=800&q=80","Traditional ryokan with hot springs in the bamboo district.","15:00","11:00"),
            ("Oia Caldera Suites",13,5,50000,"Infinity Pool|Wine Bar|Sunset Terrace|Spa","Oia, Santorini","https://images.unsplash.com/photo-1571003123894-1f0594d2b5d9?w=800&q=80","Cave-carved suites with plunge pools over the caldera.","14:00","11:00"),
            ("Burj Al Arab",14,5,185000,"Butler|Rolls Royce|Helicopter|Michelin Dining|Beach","Jumeirah Beach Road, Dubai","https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=800&q=80","The world's most iconic sail-shaped luxury hotel.","15:00","12:00"),
            ("Belmond Sanctuary Lodge",15,5,55000,"Machu Picchu Access|Gourmet Dining|Bar|Mountain Terrace","Aguas Calientes","https://images.unsplash.com/photo-1587595431973-160d0d94add1?w=800&q=80","The only hotel adjacent to Machu Picchu.","14:00","10:00"),
            ("Maasai Mara Tented Camp",16,4,65000,"Game Drives|Bush Dining|Campfire|Guided Walks","Maasai Mara Reserve","https://images.unsplash.com/photo-1504432842672-1a79f78e4084?w=800&q=80","Luxury eco-camp with twice-daily Big Five drives.","14:00","10:00"),
            ("Hotel Ganges View",4,4,8500,"Ganga View|Rooftop|Yoga|Ayurveda|Boat Booking","Assi Ghat, Varanasi","https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800&q=80","Heritage hotel on the sacred Ganges with ghat views.","13:00","11:00"),
            ("Alaya Resort Ubud",17,5,28000,"Infinity Pool|Jungle Spa|Yoga|Organic Restaurant","Ubud, Bali","https://images.unsplash.com/photo-1571003123894-1f0594d2b5d9?w=800&q=80","Jungle resort with rice terrace panoramas and award spa.","14:00","12:00"),
            ("The Grand Dragon Leh",5,4,12000,"Mountain View|Restaurant|Trekking Desk|Oxygen Cylinder","Skara, Leh","https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?w=800&q=80","Premium hotel with panoramic Himalayan views.","14:00","11:00"),
            ("Le Sirenuse Positano",18,5,75000,"Sea View Pool|Fine Dining|Spa|Boat Rental|Private Beach","Via Colombo 30, Positano","https://images.unsplash.com/photo-1534430480872-3498386e7856?w=800&q=80","The jewel of the Amalfi Coast with azure sea views.","14:00","11:00"),
            ("Marina Bay Sands",23,5,68000,"Infinity Pool|Casino|Rooftop Bar|Spa|Shopping","10 Bayfront Ave, Singapore","https://images.unsplash.com/photo-1525625293386-3f8f99389edd?w=800&q=80","Iconic three-tower hotel with world-famous infinity pool.","15:00","12:00"),
            ("Movenpick Istanbul",24,5,22000,"Bosphorus View|Pool|Spa|Turkish Bath|Rooftop","Buyukdere Cad, Istanbul","https://images.unsplash.com/photo-1524231757912-21f4fe3a7200?w=800&q=80","Stunning Bosphorus views with authentic Ottoman hammam.","14:00","12:00"),
            ("Wora Bura Phuket",25,4,18000,"Beachfront|Pool|Spa|Thai Cooking|Snorkeling","Kamala Beach, Phuket","https://images.unsplash.com/photo-1589394815804-964ed0be2eb5?w=800&q=80","Boutique beachfront resort with Thai cooking classes.","14:00","12:00"),
        ])

    # ── GUIDES ──────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM guides").fetchone()[0] == 0:
        c.executemany("INSERT INTO guides VALUES(NULL,?,?,?,?,?,?,?,?,?,?)",[
            (1,"Ravi Kumar Singh","https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=200&q=80","Hindi, English, French","Mughal Architecture & History","12 Years","+91 98765 43210","ravi.agra@tourvista.in",4.9,"Certified ASI guide specialising in Mughal history. Expert in Taj Mahal's architectural symbolism."),
            (2,"Ananya Menon","https://images.unsplash.com/photo-1494790108755-2616b612b786?w=200&q=80","Malayalam, English, German","Kerala Culture & Ayurveda","8 Years","+91 94470 12345","ananya.kerala@tourvista.in",4.8,"Born in Alleppey — immersive backwater experiences, Ayurvedic retreats and Kerala cuisine tours."),
            (3,"Vikram Rathore","https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=200&q=80","Hindi, Rajasthani, English","Rajput Heritage & Desert Culture","15 Years","+91 94140 77890","vikram.rajasthan@tourvista.in",5.0,"Descendant of a royal family — fort tours, folk music evenings and desert camping."),
            (4,"Pandit Shivam Tiwari","https://images.unsplash.com/photo-1560250097-0b93528c311a?w=200&q=80","Hindi, Sanskrit, English","Hinduism, Spirituality & Ghats","18 Years","+91 94150 33211","shivam.varanasi@tourvista.in",4.9,"Learned Hindu scholar — sunrise boat rituals, Ganga Aarti and silk-weaving workshops."),
            (5,"Stanzin Dorje","https://images.unsplash.com/photo-1566492031773-4f4e44671857?w=200&q=80","Ladakhi, Hindi, English","Buddhism & High-Altitude Trekking","10 Years","+91 94690 12345","stanzin.leh@tourvista.in",4.9,"Buddhist monk-turned-guide — monastery meditation and Pangong Lake stargazing."),
            (6,"Priya Nair","https://images.unsplash.com/photo-1580489944761-15a19d654956?w=200&q=80","Konkani, Hindi, English","Beach Culture & Water Sports","7 Years","+91 98220 56789","priya.goa@tourvista.in",4.8,"Certified water sports instructor — hidden beach tours and Portuguese heritage walks."),
            (7,"Rajan Krishnamurthy","https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=200&q=80","Kannada, Tamil, English","Mysore Heritage & Silk Culture","11 Years","+91 98441 23456","rajan.mysore@tourvista.in",4.8,"Palace-certified guide and silk expert — exclusive Mysore Palace tours and weaving workshops."),
            (8,"Sophie Dubois","https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=200&q=80","French, English, Spanish","Art, Architecture & Gastronomy","10 Years","+33 6 12 34 56 78","sophie.paris@tourvista.in",4.9,"Licensed Paris guide — Masters in Art History, Louvre expert and hidden bistro connoisseur."),
            (9,"Ahmed Rasheed","https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=200&q=80","Dhivehi, English, Arabic","Marine Biology & Water Sports","9 Years","+960 777 1234","ahmed.maldives@tourvista.in",4.8,"PADI dive master — bioluminescent beach tours and private reef snorkelling."),
            (10,"Yuki Tanaka","https://images.unsplash.com/photo-1544725176-7c40e5a71c5e?w=200&q=80","Japanese, English, Mandarin","Zen Buddhism & Traditional Arts","11 Years","+81 75 123 4567","yuki.kyoto@tourvista.in",5.0,"Former monk — private temple ceremonies, tea ceremony and Zen philosophy insights."),
            (11,"Nikos Papadopoulos","https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=200&q=80","Greek, English, Italian","Ancient History & Wine Culture","13 Years","+30 22860 71234","nikos.santorini@tourvista.in",4.9,"Archaeologist and sommelier — after-hours Akrotiri ruins and volcanic wine tours."),
            (12,"Fatima Al-Rashidi","https://images.unsplash.com/photo-1487412720507-e7ab37603c6f?w=200&q=80","Arabic, English, Urdu","Modern Architecture & Desert Culture","7 Years","+971 50 123 4567","fatima.dubai@tourvista.in",4.8,"Dubai native — halal dining circuit, luxury shopping and city transformation story."),
            (13,"Carlos Mamani","https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=200&q=80","Spanish, Quechua, English","Inca Civilisation & Trekking","14 Years","+51 84 234567","carlos.peru@tourvista.in",4.9,"Quechua descendant and archaeologist — sunrise Machu Picchu tours and Inca Trail treks."),
            (14,"Joseph Kipchoge","https://images.unsplash.com/photo-1531746020798-e6953c6e8e04?w=200&q=80","Swahili, English, French","Wildlife & Conservation Biology","16 Years","+254 722 123456","joseph.kenya@tourvista.in",5.0,"National Geographic-featured naturalist — exclusive predator tracking and Great Migration balloon."),
            (15,"Made Suartha","https://images.unsplash.com/photo-1463453091185-61582044d556?w=200&q=80","Balinese, Indonesian, English","Balinese Hinduism & Arts","12 Years","+62 813 1234 5678","made.bali@tourvista.in",4.8,"Balinese artist — temple ceremonies, mask carving and secret waterfall treks."),
            (20,"Tariq Al-Hadid","https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=200&q=80","Arabic, English","Nabataean History & Desert Trekking","13 Years","+962 79 123 4567","tariq.petra@tourvista.in",4.9,"Born near Petra — private Treasury sunrise access and Bedouin desert camp experiences."),
            (23,"Wei Lin","https://images.unsplash.com/photo-1580489944761-15a19d654956?w=200&q=80","Mandarin, English, Malay","Singapore Food & Architecture","8 Years","+65 9123 4567","wei.singapore@tourvista.in",4.8,"Third-generation Singaporean — hawker centre food trails and colonial heritage walks."),
            (24,"Ahmet Yilmaz","https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=200&q=80","Turkish, English, Arabic","Ottoman History & Cuisine","12 Years","+90 212 555 0123","ahmet.istanbul@tourvista.in",4.9,"Byzantine and Ottoman history expert — exclusive Grand Bazaar tours and Topkapi access."),
            (25,"Nong Pattama","https://images.unsplash.com/photo-1494790108755-2616b612b786?w=200&q=80","Thai, English","Thai Culture & Marine Tours","9 Years","+66 81 234 5678","nong.phuket@tourvista.in",4.8,"Marine biologist and Buddhist guide — secret temple tours and Phang Nga sea kayaking."),
        ])

    # ── PACKAGES ────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM packages").fetchone()[0] == 0:
        c.executemany("INSERT INTO packages VALUES(NULL,?,?,?,?,?,?,?,?)",[
            ("Golden Triangle India",1,"7 Days/6 Nights",52000,"Return Flights|4-Star Hotels|Breakfast|Taj Mahal Entry|Guided Tours|AC Transport|Airport Transfers","Delhi, Agra and Jaipur — India's most iconic golden triangle.","https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800&q=80","BESTSELLER"),
            ("Kerala Ayurveda Retreat",2,"8 Days/7 Nights",68000,"Flights|Heritage Resort|Full Board|Ayurvedic Treatment|Houseboat|Spice Tour|Yoga|Kathakali","Rejuvenate with Panchakarma therapy and backwater cruises.","https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80","WELLNESS"),
            ("Rajasthan Royal Expedition",3,"10 Days/9 Nights",95000,"Flights|Palace Hotels|Breakfast|Fort Tours|Camel Safari|Folk Dinner|Craft Workshops|Transfers","Live like royalty across Jaipur, Jodhpur, Udaipur and Jaisalmer.","https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?w=800&q=80","LUXURY"),
            ("Maldives All-Inclusive",11,"5 Days/4 Nights",185000,"Business Class|Overwater Villa|All Meals|Snorkeling|Dolphin Cruise|Spa|Seaplane Transfer","Complete luxury in the world's most beautiful archipelago.","https://images.unsplash.com/photo-1514282401047-d79a71a590e8?w=800&q=80","LUXURY"),
            ("Japan Cultural Discovery",12,"10 Days/9 Nights",242000,"Return Flights|Ryokan Stay|Breakfast|Tea Ceremony|Bullet Train Pass|Temple Tours|Cooking Class","Ancient Zen traditions, cherry blossoms and bullet trains.","https://images.unsplash.com/photo-1545569341-9eb8b30979d9?w=800&q=80","CULTURAL"),
            ("Kenya Wildlife Safari",16,"8 Days/7 Nights",325000,"Return Flights|Luxury Tented Camp|Full Board|4x4 Drives|Maasai Village|Hot Air Balloon|Park Fees","Witness the Great Migration and Africa's Big Five.","https://images.unsplash.com/photo-1516426122078-c23e76319801?w=800&q=80","ADVENTURE"),
            ("Leh Ladakh Expedition",5,"9 Days/8 Nights",42000,"Flights|Hotel|Breakfast|Royal Enfield|Monastery Tours|Pangong Camp|Permits","Conquer the world's highest motorable roads.","https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80","ADVENTURE"),
            ("Bali Spiritual Retreat",17,"7 Days/6 Nights",78000,"Return Flights|Jungle Resort|Breakfast|Temple Ceremony|Cooking Class|Spa|Rice Terrace Walk","Find inner peace with temple blessings and sunrise yoga.","https://images.unsplash.com/photo-1537953773345-d172ccf13cf1?w=800&q=80","WELLNESS"),
            ("South India Heritage Trail",8,"8 Days/7 Nights",45000,"Flights|Heritage Hotels|Breakfast|Palace Tour|Silk Workshop|Backwater Day|Temple Entry|Guide","Mysore, Hampi, Coorg and Ooty.","https://images.unsplash.com/photo-1580060839134-75a5edca2e99?w=800&q=80","CULTURAL"),
            ("Andaman Beach Escape",7,"6 Days/5 Nights",55000,"Flights|Beach Resort|Breakfast|Scuba Diving|Glass Bottom Boat|Cellular Jail|Mangrove Kayak","Crystal waters and India's finest diving.","https://images.unsplash.com/photo-1559494007-9f5847c49d94?w=800&q=80","BESTSELLER"),
            ("Petra & Jordan Explorer",20,"6 Days/5 Nights",98000,"Flights|4-Star Hotel|Breakfast|Petra Entry|Wadi Rum Safari|Dead Sea Float|Guide","Walk the Siq to the Treasury and camp in Wadi Rum.","https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=800&q=80","ADVENTURE"),
            ("Singapore City & Islands",23,"5 Days/4 Nights",88000,"Flights|5-Star Hotel|Breakfast|Universal Studios|Gardens by Bay|Sentosa|Cable Car|Food Tour","Asia's most efficient city with Michelin hawker stalls.","https://images.unsplash.com/photo-1525625293386-3f8f99389edd?w=800&q=80","POPULAR"),
        ])

    # ── REVIEWS ─────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0:
        c.executemany("INSERT INTO reviews VALUES(NULL,?,?,?,?,?,?)",[
            ("Priya Sharma",1,5,"The Taj Mahal at sunrise was absolutely magical. Ravi's knowledge made every stone come alive. Truly the trip of a lifetime!","Jan 2025","P"),
            ("Arjun Nair",2,5,"Kerala backwaters on a houseboat was pure bliss. Ananya arranged everything perfectly — the Kathakali show was mesmerising.","Feb 2025","A"),
            ("Sophie Laurent",10,5,"Paris with a local guide was transformative. The hidden bistros and after-hours Louvre experience were extraordinary!","Mar 2025","S"),
            ("James Thornton",16,5,"The Kenya Safari exceeded every expectation. Joseph tracked a leopard for us — unbelievable experience!","Feb 2025","J"),
            ("Yuki Hashimoto",12,4,"Kyoto with Yuki Tanaka was unlike any tour. The private temple meditation at dawn was profoundly peaceful.","Apr 2025","Y"),
            ("David Okonkwo",14,5,"Dubai is extraordinary. Fatima's insider knowledge was incredible. The desert safari dinner under stars was unforgettable.","Feb 2025","D"),
            ("Anna Kowalski",11,5,"The Maldives overwater villa was paradise. Ahmed's bioluminescent beach tour was the most magical experience of my life!","Mar 2025","A"),
            ("Carlos Rivera",15,5,"Standing at Machu Picchu with Carlos at sunrise — I wept. Worth every rupee.","Jan 2025","C"),
            ("Rahul Verma",5,5,"Ladakh is India's crown jewel. Stanzin's monastery connections got us into a private Buddhist ceremony.","May 2025","R"),
            ("Meera Pillai",4,4,"Varanasi is overwhelming in the best way. Pandit Shivam's Ganga Aarti at 5am was deeply spiritual.","Mar 2025","M"),
            ("Wei Chen",23,5,"Singapore with Wei Lin was a revelation — the hawker food trail alone was worth the trip!","Apr 2025","W"),
            ("Isabella Rossi",18,5,"Amalfi Coast was everything I dreamed of. The cooking class using fresh catch was the highlight of my year!","May 2025","I"),
        ])

    # ── BOOKINGS ─────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 0:
        c.executemany("INSERT INTO bookings VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",[
            ("TV-2025-0001","Priya Sharma","priya.sharma@email.com","+91 98765 11111","Indian","Z1234567","Destination","Taj Mahal, Agra",1,"2025-01-15","2025-01-18",2,17000,"UPI","Paid","Confirmed","Vegetarian meals only","2025-01-10 09:30:00"),
            ("TV-2025-0002","Arjun Nair","arjun.nair@email.com","+91 94470 22222","Indian","Z7654321","Hotel","Kumarakom Lake Resort",3,"2025-02-10","2025-02-15",4,160000,"Credit Card","Paid","Confirmed","Ayurvedic spa session requested","2025-02-01 14:15:00"),
            ("TV-2025-0003","James Thornton","j.thornton@email.com","+44 7700 900123","British","PQ9876543","Package","Kenya Wildlife Safari",16,"2025-02-20","2025-02-28",2,650000,"Net Banking","Paid","Confirmed","Window seat on flights","2025-02-05 11:00:00"),
            ("TV-2025-0004","Sophie Laurent","sophie.l@email.com","+33 6 98 76 54 32","French","AB1234567","Destination","Paris",10,"2025-03-05","2025-03-12",2,190000,"Credit Card","Paid","Confirmed","Anniversary trip - surprise dinner","2025-02-20 16:45:00"),
            ("TV-2025-0005","Rahul Verma","rahul.v@email.com","+91 94690 55555","Indian","M9876543","Package","Leh Ladakh Expedition",5,"2025-06-01","2025-06-09",3,126000,"UPI","Paid","Confirmed","Oxygen cylinders required","2025-05-15 10:00:00"),
            ("TV-2025-0006","Meera Pillai","meera.p@email.com","+91 99400 67890","Indian","P8765432","Destination","Varanasi",4,"2025-03-10","2025-03-13",2,12000,"UPI","Paid","Confirmed","Early morning Aarti boat","2025-03-01 08:00:00"),
            ("TV-2025-0007","Wei Chen","wei.chen@email.com","+65 9123 4567","Singaporean","S1234567","Hotel","Marina Bay Sands",23,"2025-04-05","2025-04-09",2,272000,"Debit Card","Paid","Confirmed","High floor city view room","2025-03-25 12:00:00"),
        ])

    con.commit(); con.close()

# ─── PDF INVOICE ─────────────────────────────────────────────
def generate_pdf(b):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                     Table, TableStyle, HRFlowable)
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT

    buf = io.BytesIO()
    W_PG = A4[0]; W = W_PG - 36*mm
    doc = SimpleDocTemplate(buf, pagesize=A4,
          rightMargin=18*mm, leftMargin=18*mm,
          topMargin=14*mm, bottomMargin=14*mm)

    SAF=colors.HexColor('#e8700a'); INK=colors.HexColor('#1c1917')
    INK3=colors.HexColor('#78716c'); SNOW=colors.HexColor('#fafaf8')
    BDR=colors.HexColor('#e7e5e4'); GREEN=colors.HexColor('#166534')
    GREENL=colors.HexColor('#dcfce7'); AMBER=colors.HexColor('#fffbeb')

    S = lambda n,**k: ParagraphStyle(n,**k)
    H1  = S('H1',fontName='Helvetica-Bold',fontSize=26,textColor=SAF)
    H2  = S('H2',fontName='Helvetica-Bold',fontSize=14,textColor=INK,alignment=TA_RIGHT)
    LBL = S('LBL',fontName='Helvetica-Bold',fontSize=7.5,textColor=INK3)
    VAL = S('VAL',fontName='Helvetica',fontSize=10,textColor=INK)
    SM  = S('SM',fontName='Helvetica',fontSize=8,textColor=INK3)
    SMR = S('SMR',fontName='Helvetica',fontSize=8,textColor=INK3,alignment=TA_RIGHT)
    CTR = S('CTR',fontName='Helvetica',fontSize=7.5,textColor=INK3,alignment=TA_CENTER)
    BLDR= S('BLDR',fontName='Helvetica-Bold',fontSize=12,textColor=INK)
    SAFF= S('SAFF',fontName='Helvetica-Bold',fontSize=13,textColor=SAF,alignment=TA_RIGHT)

    fmt = lambda n: "Rs. {:,.0f}".format(float(n or 0))
    ref   = b.get('booking_ref','—')
    name  = b.get('passenger_name','—')
    date  = (b.get('created_at') or '')[:10] or datetime.now().strftime('%Y-%m-%d')
    total = float(b.get('total_inr',0))
    base  = total / 1.12
    tax   = total - base

    story = []

    # Header
    hrow = [[Paragraph('TourVista', H1), Paragraph('TAX INVOICE', H2)]]
    ht = Table(hrow, colWidths=[W*0.6, W*0.4])
    ht.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,-1),SNOW),('BOX',(0,0),(-1,-1),1,BDR),
        ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
        ('TOPPADDING',(0,0),(-1,-1),12),('BOTTOMPADDING',(0,0),(-1,-1),12),
        ('LEFTPADDING',(0,0),(0,-1),14),('RIGHTPADDING',(-1,0),(-1,-1),14),
    ]))
    story.append(ht)
    story.append(HRFlowable(width=W, thickness=2.5, color=SAF, spaceBefore=3*mm, spaceAfter=3*mm))

    meta = [[
        Paragraph('hello@tourvista.in  |  +91 800 123 4567  |  Chennai, Tamil Nadu  |  GSTIN: 33AABCT1234F1ZA', SM),
        Paragraph(f'Ref: {ref}  |  Date: {date}  |  Status: CONFIRMED', SMR),
    ]]
    mt = Table(meta, colWidths=[W*0.6, W*0.4])
    mt.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),0),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
    story.append(mt)
    story.append(HRFlowable(width=W, thickness=0.5, color=BDR, spaceAfter=5*mm))

    info = Table([
        [Paragraph('BILLED TO', LBL), Paragraph('BOOKING DETAILS', LBL)],
        [Paragraph(name, S('NM',fontName='Helvetica-Bold',fontSize=12,textColor=INK)), Paragraph(f'Type: {b.get("booking_type","—")}', VAL)],
        [Paragraph(b.get('email','—'), VAL), Paragraph(f'Destination: {b.get("item_name","—")}', VAL)],
        [Paragraph(b.get('phone','—') or '—', VAL), Paragraph(f'Guests: {b.get("guests","—")}', VAL)],
        [Paragraph(f'Nationality: {b.get("nationality","—")}', SM), Paragraph(f'Check-In: {b.get("check_in","—") or "—"}', VAL)],
        [Paragraph(f'ID/Passport: {b.get("passport","—")}', SM), Paragraph(f'Check-Out: {b.get("check_out","—") or "—"}', VAL)],
    ], colWidths=[W*0.5, W*0.5])
    info.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),SNOW),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
        ('FONTSIZE',(0,0),(-1,0),7.5),('TEXTCOLOR',(0,0),(-1,0),INK3),
        ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),
        ('LEFTPADDING',(0,0),(-1,-1),7),
        ('BOX',(0,0),(-1,-1),0.5,BDR),('LINEBELOW',(0,0),(-1,0),0.5,BDR),
        ('LINEBEFORE',(1,0),(1,-1),0.5,BDR),
    ]))
    story.append(info)
    story.append(Spacer(1,5*mm))

    story.append(Paragraph('PRICE BREAKDOWN', LBL))
    story.append(Spacer(1,2*mm))
    prices = Table([
        [Paragraph('Description', LBL), Paragraph('HSN/SAC', LBL), Paragraph('Amount', S('RLBL',fontName='Helvetica-Bold',fontSize=7.5,textColor=INK3,alignment=TA_RIGHT))],
        [Paragraph(f'{b.get("item_name","Travel")} x {b.get("guests",1)} Guest(s)', VAL), Paragraph('998551', SM), Paragraph(fmt(base), S('RV',fontName='Helvetica',fontSize=10,textColor=INK,alignment=TA_RIGHT))],
        [Paragraph('CGST 6% + SGST 6% = GST 12%', SM), Paragraph('', SM), Paragraph(fmt(tax), S('RV2',fontName='Helvetica',fontSize=10,textColor=INK,alignment=TA_RIGHT))],
        [Paragraph('TOTAL AMOUNT PAYABLE (INR)', BLDR), Paragraph('', SM), Paragraph(fmt(total), SAFF)],
    ], colWidths=[W*0.62, W*0.18, W*0.20])
    prices.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),SNOW),('BACKGROUND',(0,-1),(-1,-1),AMBER),
        ('BOX',(0,0),(-1,-1),0.5,BDR),('LINEABOVE',(0,-1),(-1,-1),2,SAF),
        ('LINEBELOW',(0,0),(-1,0),0.5,BDR),
        ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),
        ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
        ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
    ]))
    story.append(prices)
    story.append(Spacer(1,4*mm))

    pay = Table([[
        Paragraph(f'Payment Method: {b.get("payment_method","—")}', VAL),
        Paragraph(f'Status: PAID & CONFIRMED', S('PC',fontName='Helvetica-Bold',fontSize=10,textColor=GREEN)),
    ]], colWidths=[W*0.5, W*0.5])
    pay.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),GREENL),('BOX',(0,0),(-1,-1),0.5,colors.HexColor('#bbf7d0')),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),8)]))
    story.append(pay)

    if b.get('special_requests'):
        story.append(Spacer(1,3*mm))
        story.append(Paragraph(f'Special Requests: {b["special_requests"]}', SM))

    story.append(Spacer(1,8*mm))
    story.append(HRFlowable(width=W, thickness=1, color=BDR, spaceAfter=3*mm))
    story.append(Paragraph('Thank you for choosing TourVista! Support: sos@tourvista.in | +91 800 123 4567', CTR))
    story.append(Paragraph('Computer-generated invoice. All prices in Indian Rupees (INR). GSTIN: 33AABCT1234F1ZA', CTR))

    doc.build(story); buf.seek(0); return buf

# ─── EMAIL SIMULATION ─────────────────────────────────────────
def send_email(booking):
    ref = booking.get('booking_ref','—'); to = booking.get('email','')
    fmt = lambda n: "Rs. {:,.0f}".format(float(n or 0))
    subject = f"TourVista Booking Confirmed — {ref}"
    body = f"""Dear {booking.get('passenger_name','Valued Guest')},

Your TourVista booking is CONFIRMED!

━━━━━━━━━━━━━━━━━━━━━━━━━━
BOOKING CONFIRMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━
Ref          : {ref}
Destination  : {booking.get('item_name','—')}
Type         : {booking.get('booking_type','—')}
Guests       : {booking.get('guests','—')}
Check-In     : {booking.get('check_in','—') or '—'}
Check-Out    : {booking.get('check_out','—') or '—'}
Payment      : {booking.get('payment_method','—')}
Total (INR)  : {fmt(booking.get('total_inr',0))}
Status       : CONFIRMED & PAID
━━━━━━━━━━━━━━━━━━━━━━━━━━

Download PDF Invoice:
http://localhost:5000/invoice/{ref}

Support: sos@tourvista.in | +91 800 123 4567
WhatsApp: https://wa.me/918001234567

Have a wonderful journey!
Team TourVista"""

    run("INSERT INTO email_log(booking_ref,to_email,subject,body) VALUES(?,?,?,?)", (ref,to,subject,body))
    edir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emails")
    os.makedirs(edir, exist_ok=True)
    with open(os.path.join(edir, f"{ref}.txt"), "w") as f:
        f.write(f"TO: {to}\nSUBJECT: {subject}\n\n{body}")

# ─── ROUTES ──────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html",
        destinations=query("SELECT * FROM destinations"),
        hotels=query("SELECT * FROM hotels"),
        guides=query("SELECT * FROM guides"),
        packages=query("SELECT * FROM packages"),
        reviews=query("SELECT * FROM reviews"),
        bookings=query("SELECT * FROM bookings ORDER BY created_at DESC"))

@app.route("/admin/login", methods=["GET","POST"])
def admin_login():
    err=""
    if request.method=="POST":
        u=request.form.get("username","").strip()
        p=request.form.get("password","").strip()
        rows=query("SELECT * FROM admins WHERE username=? AND password=?",(u,hash_pw(p)))
        if rows:
            session["admin"]=rows[0]["name"]; return redirect(url_for("admin_dashboard"))
        err="Invalid username or password."
    return render_template("admin_login.html", error=err)

@app.route("/admin/logout")
def admin_logout():
    session.clear(); return redirect(url_for("admin_login"))

@app.route("/admin")
@admin_only
def admin_dashboard():
    bk=query("SELECT * FROM bookings ORDER BY created_at DESC")
    return render_template("admin.html",
        bookings=bk,
        destinations=query("SELECT * FROM destinations"),
        hotels=query("SELECT * FROM hotels"),
        guides=query("SELECT * FROM guides"),
        reviews=query("SELECT * FROM reviews"),
        emails=query("SELECT * FROM email_log ORDER BY sent_at DESC LIMIT 40"),
        stats={"bookings":len(bk),"revenue":sum(x.get("total_inr",0) for x in bk),
               "confirmed":sum(1 for x in bk if x.get("status")=="Confirmed"),
               "dests":len(query("SELECT id FROM destinations"))},
        admin_name=session.get("admin","Admin"))

@app.route("/admin/booking/<int:bid>/status", methods=["POST"])
@admin_only
def update_booking(bid):
    run("UPDATE bookings SET status=? WHERE id=?",(request.json.get("status","Confirmed"),bid))
    return jsonify({"ok":True})

@app.route("/admin/booking/<int:bid>/delete", methods=["POST"])
@admin_only
def delete_booking(bid):
    run("DELETE FROM bookings WHERE id=?",(bid,)); return jsonify({"ok":True})

@app.route("/invoice/<ref>")
def invoice(ref):
    rows=query("SELECT * FROM bookings WHERE booking_ref=?",(ref,))
    if not rows: abort(404)
    buf=generate_pdf(rows[0])
    return send_file(buf,as_attachment=True,
                     download_name=f"TourVista-Invoice-{ref}.pdf",
                     mimetype="application/pdf")

@app.route("/api/destinations")
def api_dests(): return jsonify(query("SELECT * FROM destinations"))
@app.route("/api/hotels")
def api_hotels(): return jsonify(query("SELECT * FROM hotels"))
@app.route("/api/guides")
def api_guides(): return jsonify(query("SELECT * FROM guides"))
@app.route("/api/packages")
def api_pkgs(): return jsonify(query("SELECT * FROM packages"))
@app.route("/api/reviews")
def api_reviews(): return jsonify(query("SELECT * FROM reviews"))
@app.route("/api/bookings")
def api_bookings(): return jsonify(query("SELECT * FROM bookings ORDER BY created_at DESC"))

@app.route("/api/bookings", methods=["POST"])
def api_book():
    d=request.json
    import random, string
    ref="TV-"+"".join(random.choices(string.digits,k=8))
    lid=run("""INSERT INTO bookings(booking_ref,passenger_name,email,phone,nationality,passport,
        booking_type,item_name,item_id,check_in,check_out,guests,total_inr,
        payment_method,payment_status,status,special_requests)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (ref,d.get("name"),d.get("email"),d.get("phone"),
         d.get("nationality",""),d.get("passport",""),d.get("booking_type"),
         d.get("item_name"),d.get("item_id",0),d.get("check_in"),d.get("check_out"),
         d.get("guests",1),d.get("total_inr",0),d.get("payment_method"),
         "Paid","Confirmed",d.get("special_requests","")))
    bk=query("SELECT * FROM bookings WHERE id=?",(lid,))
    if bk: send_email(bk[0])
    return jsonify({"status":"success","booking_ref":ref,"id":lid}), 201

@app.route("/api/reviews", methods=["POST"])
def api_add_review():
    d=request.json
    run("INSERT INTO reviews(name,destination_id,rating,comment,date,avatar_letter) VALUES(?,?,?,?,date('now'),?)",
        (d.get("name"),d.get("destination_id"),d.get("rating",5),d.get("comment"),d.get("name","?")[0].upper()))
    return jsonify({"status":"success"}), 201

if __name__=="__main__":
    init_db()
    print("\n✅  TourVista  → http://localhost:5000")
    print("🔐  Admin Panel → http://localhost:5000/admin/login")
    print("    Username: admin  |  Password: tourvista123\n")
    app.run(debug=True, port=5000)
