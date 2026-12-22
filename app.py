import os
import requests
import json
import hashlib
import time
import uuid
import base64
import io
from flask import Flask, request, jsonify, render_template_string
from PIL import Image

app = Flask(__name__)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]
VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

PAY_NUMBER = "0784403818"
PAY_NAME = "GODFREY BENAISA"
PAY_PRICE = 1000
PAY_CREDITS = 10
FREE_CHATS = 2
ADMIN_CODE = os.environ.get("ADMIN_CODE", "godfrey123")
DB_FILE = "users_db.json"

def load_db():
    try:
        with open(DB_FILE) as f: return json.load(f)
    except: return {"users": {}, "tx_ids": {}}
def save_db(db):
    try:
        with open(DB_FILE, "w") as f: json.dump(db, f)
    except: pass

# --- ORIGINAL SOILS - UNCHANGED ---
SOILS = {
    "Loam Soil": {"desc": "Dark, soft, best soil. Holds water + nutrients well.", "crops": [
        {"name":"Maize","why":"Grows fast in fertile loam","plant":"March & Sept","spacing":"75cm x 30cm","fertilizer":"NPK 1 bag/acre + manure","water":"Rain enough, water if dry 2 weeks","disease":"Maize stalk borer, Fall armyworm - spray neem","harvest":"3-4 months"},
        {"name":"Beans","why":"Fixes nitrogen, improves soil","plant":"March & Sept","spacing":"50cm x 10cm","fertilizer":"DAP + manure","water":"Do not over-water","disease":"Bean rust, aphids","harvest":"2 months"},
        {"name":"Tomatoes","why":"Loves rich loam","plant":"Any time with water","spacing":"60cm x 45cm","fertilizer":"NPK + manure","water":"Water 2x week","disease":"Blight - remove affected leaves","harvest":"2-3 months"},
        {"name":"Irish Potatoes","why":"Needs loose soft soil","plant":"March & Sept","spacing":"60cm x 30cm","fertilizer":"NPK","water":"Regular","disease":"Late blight","harvest":"3 months"},]},
    "Clay Soil": {"desc": "Red/brown, sticky when wet, holds water long.", "crops": [
        {"name":"Rice","why":"Loves wet clay","plant":"March","spacing":"20cm x 20cm","fertilizer":"Urea + NPK","water":"Keep field wet","disease":"Rice blast","harvest":"4-5 months"},
        {"name":"Sugarcane","why":"Grows tall in clay","plant":"Start of rains","spacing":"1.2m rows","fertilizer":"NPK + manure","water":"Lots of water","disease":"Smut","harvest":"12-14 months"},
        {"name":"Cabbage","why":"Heavy feeder, likes clay","plant":"Any time","spacing":"45cm x 45cm","fertilizer":"NPK + manure","water":"Water 2x week","disease":"Diamondback moth","harvest":"3 months"},
        {"name":"Bananas","why":"Deep roots in clay","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure + ash","water":"Mulch to keep moisture","disease":"Banana wilt","harvest":"12 months"},]},
    "Sandy Soil": {"desc": "Light, loose, water passes fast. Needs manure.", "crops": [
        {"name":"Groundnuts","why":"Needs loose soil for nuts","plant":"March","spacing":"45cm x 15cm","fertilizer":"Manure + DAP","water":"Little water","disease":"Rosette","harvest":"3-4 months"},
        {"name":"Cassava","why":"Tolerates poor sandy soil","plant":"Anytime","spacing":"1m x 1m","fertilizer":"Manure","water":"Drought tolerant","disease":"Cassava mosaic","harvest":"9-12 months"},
        {"name":"Carrots","why":"Needs loose soil to grow straight","plant":"Any time","spacing":"30cm rows","fertilizer":"Manure","water":"Regular light water","disease":"Carrot fly","harvest":"3 months"},
        {"name":"Watermelon","why":"Loves warm sandy soil","plant":"Dry season with water","spacing":"2m x 1m","fertilizer":"NPK","water":"Water 2x week","disease":"Powdery mildew","harvest":"3 months"},]},
    "Silt Soil": {"desc": "Smooth, silky, holds water well.", "crops": [
        {"name":"Vegetables (Sukuma, Nakati)","why":"Grows fast in silt","plant":"Any time","spacing":"30cm","fertilizer":"Manure","water":"Regular","disease":"Aphids","harvest":"1-2 months"},
        {"name":"Cabbage","why":"Likes moist silt","plant":"Any time","spacing":"45cm","fertilizer":"NPK","water":"2x week","disease":"Moth","harvest":"3 months"},]},
    "Peaty Soil": {"desc": "Very black, holds water, very fertile.", "crops": [
        {"name":"Bananas","why":"Loves rich black soil","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure","water":"Dig drainage, not too wet","disease":"Wilt","harvest":"12 months"},
        {"name":"Vegetables","why":"Very fertile","plant":"Any time","spacing":"30cm","fertilizer":"Little needed","water":"Drainage channels","disease":"Fungus if too wet","harvest":"1-2 months"},]},
    "Chalky Soil": {"desc": "Light, stony, poor nutrients.", "crops": [
        {"name":"Sorghum","why":"Tolerates poor soil","plant":"March","spacing":"60cm x 20cm","fertilizer":"Manure","water":"Little","disease":"Birds - scare","harvest":"4 months"},
        {"name":"Millet","why":"Tolerates dry chalky","plant":"March","spacing":"45cm","fertilizer":"Manure","water":"Little","disease":"Blast","harvest":"3 months"},
        {"name":"Sunflower","why":"Deep roots","plant":"March","spacing":"60cm x 30cm","fertilizer":"NPK","water":"Moderate","disease":"Birds","harvest":"3-4 months"},]},
    "Clay-Loam Soil": {"desc": "Red-brown, sticky but soft. Common in Central Uganda - Mukono, Kampala.", "crops": [
        {"name":"Maize","why":"Best for Central Uganda","plant":"March & Sept","spacing":"75cm x 30cm","fertilizer":"NPK 1 bag/acre","water":"Rain","disease":"Fall armyworm","harvest":"3-4 months"},
        {"name":"Beans","why":"Good rotation with maize","plant":"March & Sept","spacing":"50cm x 10cm","fertilizer":"DAP","water":"Moderate","disease":"Rust","harvest":"2 months"},
        {"name":"Cassava","why":"Tolerates clay-loam","plant":"Anytime","spacing":"1m x 1m","fertilizer":"Manure","water":"Drought tolerant","disease":"Mosaic","harvest":"9-12 months"},
        {"name":"Sweet Potatoes","why":"Loose vines cover soil","plant":"Rains","spacing":"30cm","fertilizer":"Manure","water":"Moderate","disease":"Weevils","harvest":"4-5 months"},
        {"name":"Bananas","why":"Staple for Central","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure + ash","water":"Mulch","disease":"Wilt","harvest":"12 months"},]},
}

# --- NEW: FULL AGRICULTURE KNOWLEDGE ---
AGRI_KNOWLEDGE = {
  "crops_library": {
    "Maize": {"season":"March-May & Sept-Nov","yield":"2-3 tons/acre","cost":"450k/acre","profit":"800k-1.2M","tips":"Plant at start of rains. NPK at 2 weeks, Urea at 5 weeks. Watch Fall Armyworm."},
    "Beans": {"season":"March & Sept","yield":"800kg-1 ton/acre","cost":"300k/acre","profit":"600k-900k","tips":"Rotate with maize. Harvest when dry."},
    "Cassava": {"season":"Anytime","yield":"8-12 tons/acre","cost":"200k/acre","profit":"1M-1.5M","tips":"Tolerates poor soil. Harvest 9-12 months."},
    "Sweet Potatoes": {"season":"Rains","yield":"5-8 tons/acre","cost":"150k/acre","profit":"600k-1M","tips":"Use clean vines. Ridge soil."},
    "Bananas (Matooke)": {"season":"Year round","yield":"10-15 tons/acre/year","cost":"800k/acre setup","profit":"2M-3M/year","tips":"Mulch always. Dig trenches. Manure every 3 months."},
    "Tomatoes": {"season":"Dry season + water","yield":"8-10 tons/acre","cost":"1M/acre","profit":"2M-3M","tips":"Stake plants. Spray blight early."},
    "Cabbage": {"season":"Anytime","yield":"10 tons/acre","cost":"700k/acre","profit":"1.5M","tips":"Nursery 3 weeks, then transplant."},
    "Onions": {"season":"Dry season","yield":"6 tons/acre","cost":"800k/acre","profit":"2M","tips":"Stop watering 2 weeks before harvest."},
    "Groundnuts": {"season":"March & Sept","yield":"800kg/acre","cost":"350k/acre","profit":"800k","tips":"Loose sandy soil best."},
    "Coffee": {"season":"Year round","yield":"800kg-1 ton/acre","cost":"1.5M/acre setup","profit":"3M-4M/year","tips":"Shade trees. Pick red cherries only."},
    "Rice": {"season":"March-June","yield":"2-3 tons/acre","cost":"600k/acre","profit":"1.5M","tips":"Level field. Keep water 5cm."},
    "Soya Beans": {"season":"March & Sept","yield":"1 ton/acre","cost":"400k/acre","profit":"1M","tips":"High market demand. Inoculate seed."},
  },
  "livestock": {
    "Local Chicken": {"house":"Dry, airy, 1m2 for 5 birds","feed":"Maize bran + greens + crushed shells","vaccine":"Newcastle every 3 months, Gumboro","profit":"1 hen 15k-25k, eggs 500/day","tips":"Vaccinate! 80% deaths are Newcastle."},
    "Broilers": {"house":"Warm, clean litter","feed":"Starter 0-3wks, Finisher 4-6wks","vaccine":"Newcastle + Gumboro","profit":"Ready 6 weeks, 6k-8k/bird","tips":"Keep 100 birds, sell at 6 weeks."},
    "Layers": {"house":"Cages / deep litter, light 16hrs","feed":"Layers mash 120g/day","vaccine":"Newcastle, Gumboro, Fowl pox","profit":"1 tray eggs 12k-15k","tips":"Start laying at 18 weeks."},
    "Goats": {"house":"Raised dry house","feed":"Grass, banana leaves, salt lick","vaccine":"PPR, deworm every 3 months","profit":"1 goat 150k-300k","tips":"Deworm + dip monthly."},
    "Cattle": {"house":"Open kraal, shade","feed":"Napier, grass, mineral lick","vaccine":"FMD, LSD, Anthrax yearly","profit":"Milk 5-10L/day, bull 800k-1.5M","tips":"Dip for ticks every week in rainy season."},
    "Pigs": {"house":"Concrete floor, dry","feed":"Maize bran, sweet potato vines","vaccine":"Swine fever - no vaccine, biosecurity","profit":"1 pig 250k-500k in 6 months","tips":"Don't feed swill from market."},
    "Fish": {"house":"Pond 10x10m, 1.5m deep","feed":"Floating feed 2x day","vaccine":"No vaccine, clean water","profit":"1 pond 1M-2M in 8 months","tips":"Don't overfeed."},
  },
  "pests": {
    "Fall Armyworm (Maize)": {"sign":"Holes in leaves, green caterpillar","control":"Spray neem, Emamectin, crush by hand early."},
    "Banana Wilt": {"sign":"Yellow leaves, plant dies","control":"No cure. Remove + burn, disinfect tools."},
    "Cassava Mosaic": {"sign":"Yellow mottled leaves","control":"Use clean cuttings, remove infected."},
    "Aphids": {"sign":"Small insects under leaves","control":"Soapy water, neem."},
    "Ticks": {"sign":"Ticks on ears, belly","control":"Dip every week, clear bush."},
    "Newcastle (Chicken)": {"sign":"Twisted neck, green diarrhoea, sudden death","control":"Vaccinate every 3 months."},
  },
  "fertilizer": {
    "Manure": {"use":"All crops, before planting","amount":"1-2 tons/acre","tip":"Must be dry/composted. Mix 2 weeks before planting."},
    "NPK 17-17-17": {"use":"Maize, vegetables at planting","amount":"50kg/acre (1 bag)","tip":"Apply 5cm from seed."},
    "Urea": {"use":"Maize at 4-5 weeks, rice","amount":"25-50kg/acre","tip":"Apply when soil wet."},
    "DAP": {"use":"Beans, soya at planting","amount":"50kg/acre","tip":"Good for root growth."},
    "CAN": {"use":"Cabbage, tomatoes","amount":"25kg/acre","tip":"After 3 weeks."},
    "Wood Ash": {"use":"Bananas, vegetables","amount":"Handful per plant","tip":"Rich in potassium."},
  },
  "seasons": {
    "Season A (Mar-May)": "Long rains. Plant Maize, Beans, Groundnuts, Soya.",
    "Season B (Sept-Nov)": "Short rains. Plant Beans, Maize, Sweet Potatoes, Vegetables.",
    "Dry Season (Dec-Feb)": "Grow vegetables with irrigation, prepare land, compost manure.",
    "Dry Season (Jun-Aug)": "Harvest Season A. Dry maize/beans well. Store in PICS bags.",
  },
  "education": [
    "Lesson 1: Soil Test First - Never plant without knowing soil. Use SoilSmart scan.",
    "Lesson 2: Rotate Crops - Maize -> Beans -> Cassava. Never same crop same spot every season.",
    "Lesson 3: Mulching - Cover soil with dry grass / banana leaves. Keeps water, stops weeds.",
    "Lesson 4: Spacing Matters - Too close = small crops, disease. Follow spacing in SoilSmart.",
    "Lesson 5: Record Keeping - Write what you planted, cost, harvest, profit.",
    "Lesson 6: Storage - Dry maize to 13% moisture. Use PICS bags. Rats + weevils eat 30% if stored badly.",
    "Lesson 7: Market First - Ask buyer BEFORE planting. Plant what market wants.",
    "Lesson 8: Start Small - 1 acre well done is better than 5 acres poorly done.",
  ]
}

HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SoilSmart - Know Your Soil</title>
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#16a34a">
<style>
body{background:#f0fdf4;font-family:Arial;margin:0;padding:0;color:#14532d}
header{background:#16a34a;color:white;padding:20px;text-align:center}
header h1{margin:0;font-size:28px} header p{margin:5px}
.card{background:white;margin:12px;padding:16px;border-radius:14px;box-shadow:0 2px 8px #0001}
button{background:#16a34a;color:white;border:none;padding:13px 22px;border-radius:10px;font-size:16px;cursor:pointer;margin:5px}
input,select,textarea{width:100%;padding:12px;margin:6px 0;border:1px solid #bbf7d0;border-radius:10px;font-size:16px;box-sizing:border-box}
img{max-width:100%;border-radius:10px}
.crop{border:1px solid #dcfce7;border-radius:10px;padding:12px;margin:8px 0;background:#f0fdf4}
.tag{background:#dcfce7;padding:4px 10px;border-radius:20px;font-size:13px}
.paybox{background:#fef3c7;border:2px solid #f59e0b;border-radius:12px;padding:14px;text-align:center}
.install{background:#dbeafe;border:1px solid #3b82f6;border-radius:12px;padding:12px;text-align:center}
</style></head>
<body>
<header><h1>🌱 SoilSmart</h1><p>Take photo of soil → Know soil type → Best crops → How to care</p><p>For Uganda Farmers | English</p>
<p id="userBar" style="background:#14532d;padding:8px;border-radius:8px;margin-top:10px"></p>
</header>
<div class="card" id="nameCard" style="display:none">
<h2>👋 Welcome to SoilSmart</h2>
<p>Enter your name to get <b>2 FREE scans</b>. After that, 1000 UGX for 10 scans.</p>
<input id="nameInput" placeholder="e.g. Godfrey Benaisa">
<button onclick="saveName()">Start - Get 2 Free Scans ✅</button>
<p style="font-size:13px;color:#666">Your name + device are saved. Refreshing link will NOT give new free scans.</p>
</div>
<div class="card install"><b>📱 Download SoilSmart As App</b><br>Android Chrome: Tap <b>⋮ → Add to Home Screen</b><br>iPhone Safari: <b>Share → Add to Home Screen</b><br><button onclick="installApp()">📲 Install App Now</button><p id="installMsg" style="font-size:13px"></p></div>
<div class="card paybox" id="payCard" style="display:none">
<h2>🔒 Free Scans Finished</h2><p>You used your <b>2 FREE scans</b>. To continue, pay:</p>
<h2 style="color:#b45309">1000 UGX = 10 Scans</h2>
<p>Send money via <b>MTN MoMo</b> to:</p><h2 style="font-size:24px">0784403818</h2><p>Name: <b>GODFREY BENAISA</b></p>
<p>1. Go to MTN MoMo → Send 1000 to 0784403818<br>2. You will get SMS with <b>Transaction ID</b><br>3. Paste that ID below:</p>
<input id="txInput" placeholder="Enter Transaction ID from MTN SMS">
<input id="phoneInput" placeholder="Your MTN number e.g. 078...">
<button onclick="submitPayment()" style="background:#f59e0b">✅ I Have Paid - Unlock 10 Scans</button>
<p id="payMsg"></p>
</div>
<div class="card"><h2>📸 1. Scan My Soil</h2>
<p>Take clear photo of DRY soil in daylight, no shadow. Fill screen with soil only - no grass, no shoes.</p>
<input type="file" id="photo" accept="image/*" capture="environment" onchange="preview(this)">
<img id="prev" style="display:none"><p id="photoColor"></p>
<p><b>Colour?</b></p><select id="color"><option>Red</option><option>Dark / Black</option><option>Brown</option><option>Light / Sandy White</option></select>
<p><b>When wet, is it?</b></p><select id="texture"><option>Sticky - sticks to hand</option><option>Sandy - falls apart</option><option>Soft / Loamy - soft, crumbles</option><option>Smooth / Silky</option><option>Stony - many stones</option></select>
<p><b>Does water stay on top?</b></p><select id="water"><option>Yes - stays long</option><option>No - goes fast</option><option>Medium</option></select>
<p><b>Your Location (District)</b></p><input id="loc" placeholder="e.g. Mukono">
<button onclick="scan()">🔍 SCAN MY SOIL - AI VISION</button>
<p id="aiOut" style="white-space:pre-wrap"></p>
</div>
<div id="result" class="card" style="display:none">
<h2 id="soilName"></h2><p id="soilDesc"></p>
<h3>🌾 Best Crops For This Soil:</h3><div id="crops"></div>
<button onclick="saveFarm()">💾 Save My Farm</button><p id="saveMsg"></p>
</div>
<div class="card"><h2>📚 Full Agriculture Knowledge</h2><p>Real field + Education. Tap to learn:</p>
<button onclick="showKnow('crops')">🌾 Crop Library (12 Crops)</button>
<button onclick="showKnow('livestock')">🐔🐐 Livestock - Chicken, Goats, Cattle, Pigs, Fish</button>
<button onclick="showKnow('pests')">🐛 Pests & Diseases + Cure</button>
<button onclick="showKnow('fertilizer')">🧪 Fertilizer Guide</button>
<button onclick="showKnow('seasons')">🌦️ Uganda Seasons Calendar</button>
<button onclick="showKnow('education')">🎓 Farming School - 8 Lessons</button>
<div id="knowBox" style="white-space:pre-wrap;background:#f0fdf4;padding:12px;border-radius:10px;margin-top:10px"></div>
</div>
<div class="card"><h2>💾 My Saved Farms</h2><div id="saved"></div><button onclick="loadSaved()">Show Saved</button></div>
<div class="card"><h2>📚 All Soil Types</h2><p id="allSoils"></p></div>
<script>
let photoData=''; let deferredPrompt=null;
window.addEventListener('beforeinstallprompt', e=>{ e.preventDefault(); deferredPrompt=e; });
function installApp(){ if(deferredPrompt){ deferredPrompt.prompt(); deferredPrompt.userChoice.then(c=>{ document.getElementById('installMsg').innerText = c.outcome=='accepted' ? 'Installed! ✅ Check home screen' : 'Tap ⋮ → Add to Home Screen'; }); } else { document.getElementById('installMsg').innerText='On Chrome: Tap ⋮ → Add to Home Screen. On iPhone Safari: Share → Add to Home Screen'; } }
function getDeviceId(){ let id = localStorage.getItem('soilsmart_device'); if(!id){ id = 'dev_' + Math.random().toString(36).slice(2) + Date.now().toString(36); localStorage.setItem('soilsmart_device', id); } return id; }
function getUser(){ return { name: localStorage.getItem('soilsmart_name')||'', device: getDeviceId() }; }
async function refreshStatus(){ let u = getUser(); if(!u.name){ document.getElementById('nameCard').style.display='block'; document.getElementById('userBar').innerText='👋 New Customer - Enter name for 2 FREE scans'; return; } let r = await fetch('/api/status', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(u)}).then(r=>r.json()); document.getElementById('nameCard').style.display='none'; document.getElementById('userBar').innerText = '👋 Hello '+r.name+' | Credits Left: '+r.credits+' | Used: '+r.used; if(r.credits<=0){ document.getElementById('payCard').style.display='block'; } else { document.getElementById('payCard').style.display='none'; } return r; }
async function saveName(){ let n = document.getElementById('nameInput').value.trim(); if(n.length<2){ alert('Enter your real name'); return; } localStorage.setItem('soilsmart_name', n); await refreshStatus(); alert('Welcome '+n+'! You have 2 FREE scans.'); }
async function submitPayment(){ let tx = document.getElementById('txInput').value.trim(); let ph = document.getElementById('phoneInput').value.trim(); let u = getUser(); if(tx.length<5){ alert('Enter correct Transaction ID from MTN SMS'); return; } if(ph.length<10){ alert('Enter your MTN number'); return; } document.getElementById('payMsg').innerText='Verifying...'; let r = await fetch('/api/pay', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({name:u.name, device:u.device, tx_id:tx, phone:ph})}).then(r=>r.json()); document.getElementById('payMsg').innerText = r.message; if(r.success){ alert('Payment Confirmed! ✅ You now have '+r.credits+' scans'); await refreshStatus(); } }
refreshStatus();
function preview(inp){ let f=inp.files[0]; if(!f) return; let r=new FileReader(); r.onload=e=>{ photoData=e.target.result; let img=document.getElementById('prev'); img.src=photoData; img.style.display='block'; }; r.readAsDataURL(f); }
async function scan(){ let st = await refreshStatus(); if(!st || st.credits<=0){ alert('No credits left. Please pay 1000 UGX to 0784403818 to get 10 scans.'); document.getElementById('payCard').style.display='block'; return; } let color=document.getElementById('color').value; let tex=document.getElementById('texture').value; let water=document.getElementById('water').value; let loc=document.getElementById('loc').value; let u = getUser(); document.getElementById('aiOut').innerText='👁️ AI Vision is looking at your photo... please wait 10-20 sec...'; fetch('/api/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({color:color,texture:tex,water:water,location:loc,photo:photoData, name:u.name, device:u.device})}).then(r=>r.json()).then(d=>{ if(d.error){ document.getElementById('aiOut').innerText=d.error; refreshStatus(); return; } document.getElementById('aiOut').innerText='AI says: '+d.ai; document.getElementById('result').style.display='block'; document.getElementById('soilName').innerText='Your Soil: '+d.soil; document.getElementById('soilDesc').innerText=d.desc; let html=''; d.crops.forEach(c=>{ html+='<div class="crop"><b>'+c.name+'</b> <span class="tag">'+c.harvest+'</span><br>Why: '+c.why+'<br>Plant: '+c.plant+' | Spacing: '+c.spacing+'<br>Water: '+c.water+'<br>Fertilizer: '+c.fertilizer+'<br>Disease: '+c.disease+'<br>Harvest: '+c.harvest+'</div>'; }); document.getElementById('crops').innerHTML=html; window.lastSoil=d.soil; window.lastLoc=loc; refreshStatus(); window.scrollTo(0,400); }); }
function saveFarm(){ let farms=JSON.parse(localStorage.getItem('farms')||'[]'); farms.push({soil:window.lastSoil, loc:window.lastLoc, date:new Date().toLocaleString()}); localStorage.setItem('farms', JSON.stringify(farms)); document.getElementById('saveMsg').innerText='Saved! ✅'; }
function loadSaved(){ let farms=JSON.parse(localStorage.getItem('farms')||'[]'); if(!farms.length) document.getElementById('saved').innerText='No saved farms yet.'; else document.getElementById('saved').innerHTML=farms.map(f=>'📍 '+f.loc+' - '+f.soil+' - '+f.date).join('<br>'); }
async function showKnow(type){ let map={'crops':'/api/crops','livestock':'/api/livestock','pests':'/api/pests','fertilizer':'/api/fertilizer','seasons':'/api/seasons','education':'/api/education'}; let box=document.getElementById('knowBox'); box.innerText='Loading...'; let r=await fetch(map[type]); let d=await r.json(); let out=''; if(Array.isArray(d.lessons)) out=d.lessons.join('\\n\\n'); else for(let k in d){ out+='\\n\\n⭐ '+k+'\\n'; if(typeof d[k]=='string') out+=d[k]; else for(let f in d[k]) out+=f+': '+d[k][f]+'\\n'; } box.innerText=out; }
fetch('/api/soils').then(r=>r.json()).then(d=>{ document.getElementById('allSoils').innerHTML=Object.keys(d).map(k=>'<b>'+k+'</b> - '+d[k].desc).join('<br><br>'); });
if('serviceWorker' in navigator){ navigator.serviceWorker.register('/sw.js').catch(()=>{}); }
</script></body></html>
"""

@app.route('/')
def home(): return render_template_string(HTML)
@app.route('/manifest.json')
def manifest(): return jsonify({"name":"SoilSmart","short_name":"SoilSmart","start_url":"/","display":"standalone","background_color":"#f0fdf4","theme_color":"#16a34a","icons":[{"src":"https://cdn-icons-png.flaticon.com/512/2909/2909762.png","sizes":"512x512","type":"image/png"}]})
@app.route('/sw.js')
def sw(): return "self.addEventListener('fetch',e=>{e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))});", 200, {'Content-Type':'application/javascript'}
@app.route('/api/soils')
def soils(): return jsonify(SOILS)
@app.route('/api/knowledge')
def knowledge(): return jsonify(AGRI_KNOWLEDGE)
@app.route('/api/crops')
def crops_lib(): return jsonify(AGRI_KNOWLEDGE["crops_library"])
@app.route('/api/livestock')
def livestock(): return jsonify(AGRI_KNOWLEDGE["livestock"])
@app.route('/api/pests')
def pests(): return jsonify(AGRI_KNOWLEDGE["pests"])
@app.route('/api/fertilizer')
def fertilizer(): return jsonify(AGRI_KNOWLEDGE["fertilizer"])
@app.route('/api/seasons')
def seasons(): return jsonify(AGRI_KNOWLEDGE["seasons"])
@app.route('/api/education')
def education(): return jsonify({"lessons": AGRI_KNOWLEDGE["education"]})
@app.route('/api/count')
def count_api():
    db = load_db()
    return jsonify({"users": len(db["users"]), "tx_ids": len(db["tx_ids"]), "soils": len(SOILS)})
@app.route('/api/all')
def all_api(): return jsonify({"soils": SOILS, "knowledge": AGRI_KNOWLEDGE})

@app.route('/api/status', methods=['POST','GET'])
def status():
    if request.method == 'GET': return jsonify({"message": "Use POST with name + device", "pay_to": PAY_NUMBER, "price": PAY_PRICE})
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    device = (data.get('device') or '').strip()
    if not name or not device: return jsonify({"name": name, "credits": 0, "used": 0, "total": 0})
    db = load_db()
    key = hashlib.sha256(device.encode()).hexdigest()[:20]
    user = db["users"].get(key)
    if not user:
        user = {"name": name, "device": device, "credits": FREE_CHATS, "used": 0, "total": 0, "payments": []}
        db["users"][key] = user; save_db(db)
    else:
        if user["name"] != name: name = user["name"]
    return jsonify({"name": user["name"], "credits": user["credits"], "used": user["used"], "total": user["total"]})

@app.route('/api/pay', methods=['POST'])
def pay():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip(); device = (data.get('device') or '').strip()
    tx_id = (data.get('tx_id') or '').strip().upper(); phone = (data.get('phone') or '').strip()
    if not tx_id or len(tx_id) < 5: return jsonify({"success": False, "message": "Invalid Transaction ID. Copy it from MTN SMS."})
    db = load_db()
    if tx_id in db["tx_ids"]: return jsonify({"success": False, "message": "This Transaction ID was already used. Use a new payment's ID. If you paid, contact 0784403818."})
    key = hashlib.sha256(device.encode()).hexdigest()[:20]
    user = db["users"].get(key)
    if not user:
        user = {"name": name, "device": device, "credits": FREE_CHATS, "used": 0, "total": 0, "payments": []}
        db["users"][key] = user
    user["credits"] += PAY_CREDITS
    user["payments"].append({"tx_id": tx_id, "phone": phone, "amount": PAY_PRICE, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "status": "auto_unlocked"})
    db["tx_ids"][tx_id] = {"device": device, "name": user["name"], "phone": phone, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_db(db)
    return jsonify({"success": True, "message": f"Payment confirmed! {PAY_CREDITS} scans added. You now have {user['credits']} scans.", "credits": user["credits"]})

@app.route('/admin')
def admin():
    code = request.args.get('code','')
    if code != ADMIN_CODE: return "Wrong admin code. Add ?code=YOUR_CODE", 403
    db = load_db(); action = request.args.get('action',''); tx = request.args.get('tx','')
    if action == 'block' and tx:
        if tx in db["tx_ids"]:
            info = db["tx_ids"][tx]; key = hashlib.sha256(info["device"].encode()).hexdigest()[:20]; u = db["users"].get(key)
            if u and u["credits"] >= PAY_CREDITS: u["credits"] -= PAY_CREDITS
            del db["tx_ids"][tx]; save_db(db); return f"Blocked {tx} - deducted 10 credits from {info.get('name')}"
    html = "<h1>SoilSmart Admin - Godfrey</h1><p>Pay to: 0784403818 - GODFREY BENAISA - 1000 = 10 scans</p><h2>Users</h2>"
    for k,u in db["users"].items(): html += f"<div><b>{u['name']}</b> - Credits: {u['credits']} - Used: {u['used']} - Payments: {len(u['payments'])} - {u['payments']}</div><hr>"
    html += "<h2>Transaction IDs Used</h2>"
    for tx_id, info in db["tx_ids"].items(): html += f"<div>{tx_id} - {info} - <a href='/admin?code={code}&action=block&tx={tx_id}'>Block / Refund</a></div>"
    return html

def guess_soil(color, texture, water):
    if "Sticky" in texture:
        if "Red" in color or "Brown" in color: return "Clay-Loam Soil" if water == "Medium" else "Clay Soil"
        return "Clay Soil"
    if "Sandy" in texture: return "Sandy Soil"
    if "Silky" in texture: return "Silt Soil"
    if "Stony" in texture: return "Chalky Soil"
    if "Black" in color or "Dark" in color:
        if water == "Yes - stays long": return "Peaty Soil"
        return "Loam Soil"
    return "Loam Soil"

@app.route('/api/scan', methods=['POST'])
def scan():
    data = request.get_json() or {}
    color = data.get('color', ''); texture = data.get('texture', ''); water = data.get('water', '')
    loc = data.get('location', 'Uganda'); name = (data.get('name') or '').strip(); device = (data.get('device') or '').strip()
    photo = data.get('photo', '')
    db = load_db()
    key = hashlib.sha256(device.encode()).hexdigest()[:20] if device else "anon"
    user = db["users"].get(key)
    if not user:
        user = {"name": name or "Guest", "device": device, "credits": FREE_CHATS, "used": 0, "total": 0, "payments": []}
        db["users"][key] = user; save_db(db)
    if user["credits"] <= 0: return jsonify({"error": "No credits left. Pay 1000 UGX to 0784403818 (GODFREY BENAISA) for 10 scans, enter Transaction ID to unlock."}), 402
    user["credits"] -= 1; user["used"] += 1; user["total"] += 1; save_db(db)

    # --- REAL PHOTO COLOUR ANALYSIS ---
    photo_r, photo_g, photo_b = 0, 0, 0; photo_brightness = 0; photo_detected = "No photo"; photo_soil_guess = None
    if photo and "," in photo:
        try:
            b64 = photo.split(",", 1)[1]
            img_bytes = base64.b64decode(b64)
            img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
            img_small = img.resize((100, 100)); pixels = list(img_small.getdata()); n = len(pixels)
            photo_r = sum(p[0] for p in pixels) // n; photo_g = sum(p[1] for p in pixels) // n; photo_b = sum(p[2] for p in pixels) // n
            photo_brightness = (photo_r + photo_g + photo_b) // 3
            if photo_r > photo_g + 25 and photo_r > photo_b + 25:
                photo_detected = f"Reddish soil - R{photo_r} G{photo_g} B{photo_b}"; photo_soil_guess = "Clay-Loam Soil" if "Sticky" in texture else "Clay Soil"
            elif photo_brightness < 70:
                photo_detected = f"Very dark / black soil - R{photo_r} G{photo_g} B{photo_b}"; photo_soil_guess = "Peaty Soil" if water == "Yes - stays long" else "Loam Soil"
            elif photo_brightness > 160 and photo_r > 150:
                photo_detected = f"Light sandy soil - R{photo_r} G{photo_g} B{photo_b}"; photo_soil_guess = "Sandy Soil"
            elif abs(photo_r - photo_g) < 15 and photo_brightness > 90:
                photo_detected = f"Smooth silky soil - R{photo_r} G{photo_g} B{photo_b}"; photo_soil_guess = "Silt Soil"
            else:
                photo_detected = f"Brown loam soil - R{photo_r} G{photo_g} B{photo_b}"; photo_soil_guess = "Loam Soil"
            bright = sum(1 for p in pixels if sum(p) > 450); dark = sum(1 for p in pixels if sum(p) < 150)
            if bright > n*0.2 and dark > n*0.2 and "Stony" in texture:
                photo_soil_guess = "Chalky Soil"; photo_detected += " + Many stones detected"
        except Exception as e: photo_detected = f"Photo could not be read: {e}"

    question_soil = guess_soil(color, texture, water)
    soil = photo_soil_guess if photo_soil_guess else question_soil

    # --- AI VISION - Groq LOOKS at photo ---
    ai_text = f"📸 PHOTO SCAN RESULT:\nPhoto detected: {photo_detected}\nYour answers: Colour {color}, Texture {texture}, Water {water}, Location {loc}\n\nFinal soil: {soil}."
    if photo and GROQ_API_KEY and photo.startswith("data:image"):
        try:
            headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
            v_payload = {"model": VISION_MODEL, "messages": [
                {"role": "system", "content": "You are SoilSmart expert agronomist for Uganda. Look at soil photo carefully. Reply in simple English, short."},
                {"role": "user", "content": [
                    {"type": "text", "text": f"Look at this soil photo from {loc}, Uganda. Farmer says: colour {color}, texture {texture}, water {water}. 1) What soil type is this? Choose ONLY one: Loam Soil, Clay Soil, Sandy Soil, Silt Soil, Peaty Soil, Chalky Soil, Clay-Loam Soil. 2) How sure are you 0-100%? 3) What do you see? Colour, stones, cracks, wet/dry, texture. 4) Give 2 care tips for Uganda farmer."},
                    {"type": "image_url", "image_url": {"url": photo}}]}
            ], "temperature": 0.2, "max_tokens": 500}
            vr = requests.post(GROQ_URL, headers=headers, json=v_payload, timeout=30)
            if vr.status_code == 200:
                vision_result = vr.json()["choices"][0]["message"]["content"]
                for s_name in SOILS.keys():
                    if s_name.lower() in vision_result.lower():
                        soil = s_name; break
                ai_text = "👁️ AI VISION SAW YOUR SOIL:\n\n" + vision_result + f"\n\n📸 Colour check: {photo_detected}\n📍 Location: {loc}"
            else: ai_text += f"\n\n(Vision AI busy, used colour scan. Code {vr.status_code})"
        except Exception as e: ai_text += f"\n\n(Vision failed, used colour scan: {e})"
    elif not photo: ai_text += "\n\n⚠️ No photo uploaded - result is from questions only. Please upload photo next time."

    info = SOILS.get(soil, SOILS["Loam Soil"])
    return jsonify({"soil": soil, "desc": info["desc"], "crops": info["crops"], "ai": ai_text, "credits_left": user["credits"], "photo_analysis": photo_detected, "photo_rgb": f"R{photo_r} G{photo_g} B{photo_b}"})

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))