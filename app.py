For soil smart import os
import requests
import json
import hashlib
import time
import uuid
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]

# --- PAYMENT SETTINGS - DO NOT CHANGE ---
PAY_NUMBER = "0784403818"
PAY_NAME = "GODFREY BENAISA"
PAY_PRICE = 1000
PAY_CREDITS = 10
FREE_CHATS = 2
ADMIN_CODE = os.environ.get("ADMIN_CODE", "godfrey123") # Change in Render Env: ADMIN_CODE=your secret
DB_FILE = "users_db.json"

def load_db():
    try:
        with open(DB_FILE) as f: return json.load(f)
    except: return {"users": {}, "tx_ids": {}}

def save_db(db):
    try:
        with open(DB_FILE, "w") as f: json.dump(db, f)
    except: pass

# --- YOUR ORIGINAL SOILS DATA - UNCHANGED ---
SOILS = {
    "Loam Soil": {
        "desc": "Dark, soft, best soil. Holds water + nutrients well.",
        "crops": [
            {"name":"Maize","why":"Grows fast in fertile loam","plant":"March & Sept","spacing":"75cm x 30cm","fertilizer":"NPK 1 bag/acre + manure","water":"Rain enough, water if dry 2 weeks","disease":"Maize stalk borer, Fall armyworm - spray neem","harvest":"3-4 months"},
            {"name":"Beans","why":"Fixes nitrogen, improves soil","plant":"March & Sept","spacing":"50cm x 10cm","fertilizer":"DAP + manure","water":"Do not over-water","disease":"Bean rust, aphids","harvest":"2 months"},
            {"name":"Tomatoes","why":"Loves rich loam","plant":"Any time with water","spacing":"60cm x 45cm","fertilizer":"NPK + manure","water":"Water 2x week","disease":"Blight - remove affected leaves","harvest":"2-3 months"},
            {"name":"Irish Potatoes","why":"Needs loose soft soil","plant":"March & Sept","spacing":"60cm x 30cm","fertilizer":"NPK","water":"Regular","disease":"Late blight","harvest":"3 months"},
        ]
    },
    "Clay Soil": {
        "desc": "Red/brown, sticky when wet, holds water long.",
        "crops": [
            {"name":"Rice","why":"Loves wet clay","plant":"March","spacing":"20cm x 20cm","fertilizer":"Urea + NPK","water":"Keep field wet","disease":"Rice blast","harvest":"4-5 months"},
            {"name":"Sugarcane","why":"Grows tall in clay","plant":"Start of rains","spacing":"1.2m rows","fertilizer":"NPK + manure","water":"Lots of water","disease":"Smut","harvest":"12-14 months"},
            {"name":"Cabbage","why":"Heavy feeder, likes clay","plant":"Any time","spacing":"45cm x 45cm","fertilizer":"NPK + manure","water":"Water 2x week","disease":"Diamondback moth","harvest":"3 months"},
            {"name":"Bananas","why":"Deep roots in clay","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure + ash","water":"Mulch to keep moisture","disease":"Banana wilt","harvest":"12 months"},
        ]
    },
    "Sandy Soil": {
        "desc": "Light, loose, water passes fast. Needs manure.",
        "crops": [
            {"name":"Groundnuts","why":"Needs loose soil for nuts","plant":"March","spacing":"45cm x 15cm","fertilizer":"Manure + DAP","water":"Little water","disease":"Rosette","harvest":"3-4 months"},
            {"name":"Cassava","why":"Tolerates poor sandy soil","plant":"Anytime","spacing":"1m x 1m","fertilizer":"Manure","water":"Drought tolerant","disease":"Cassava mosaic","harvest":"9-12 months"},
            {"name":"Carrots","why":"Needs loose soil to grow straight","plant":"Any time","spacing":"30cm rows","fertilizer":"Manure","water":"Regular light water","disease":"Carrot fly","harvest":"3 months"},
            {"name":"Watermelon","why":"Loves warm sandy soil","plant":"Dry season with water","spacing":"2m x 1m","fertilizer":"NPK","water":"Water 2x week","disease":"Powdery mildew","harvest":"3 months"},
        ]
    },
    "Silt Soil": {
        "desc": "Smooth, silky, holds water well.",
        "crops": [
            {"name":"Vegetables (Sukuma, Nakati)","why":"Grows fast in silt","plant":"Any time","spacing":"30cm","fertilizer":"Manure","water":"Regular","disease":"Aphids","harvest":"1-2 months"},
            {"name":"Cabbage","why":"Likes moist silt","plant":"Any time","spacing":"45cm","fertilizer":"NPK","water":"2x week","disease":"Moth","harvest":"3 months"},
        ]
    },
    "Peaty Soil": {
        "desc": "Very black, holds water, very fertile.",
        "crops": [
            {"name":"Bananas","why":"Loves rich black soil","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure","water":"Dig drainage, not too wet","disease":"Wilt","harvest":"12 months"},
            {"name":"Vegetables","why":"Very fertile","plant":"Any time","spacing":"30cm","fertilizer":"Little needed","water":"Drainage channels","disease":"Fungus if too wet","harvest":"1-2 months"},
        ]
    },
    "Chalky Soil": {
        "desc": "Light, stony, poor nutrients.",
        "crops": [
            {"name":"Sorghum","why":"Tolerates poor soil","plant":"March","spacing":"60cm x 20cm","fertilizer":"Manure","water":"Little","disease":"Birds - scare","harvest":"4 months"},
            {"name":"Millet","why":"Tolerates dry chalky","plant":"March","spacing":"45cm","fertilizer":"Manure","water":"Little","disease":"Blast","harvest":"3 months"},
            {"name":"Sunflower","why":"Deep roots","plant":"March","spacing":"60cm x 30cm","fertilizer":"NPK","water":"Moderate","disease":"Birds","harvest":"3-4 months"},
        ]
    },
    "Clay-Loam Soil": {
        "desc": "Red-brown, sticky but soft. Common in Central Uganda - Mukono, Kampala.",
        "crops": [
            {"name":"Maize","why":"Best for Central Uganda","plant":"March & Sept","spacing":"75cm x 30cm","fertilizer":"NPK 1 bag/acre","water":"Rain","disease":"Fall armyworm","harvest":"3-4 months"},
            {"name":"Beans","why":"Good rotation with maize","plant":"March & Sept","spacing":"50cm x 10cm","fertilizer":"DAP","water":"Moderate","disease":"Rust","harvest":"2 months"},
            {"name":"Cassava","why":"Tolerates clay-loam","plant":"Anytime","spacing":"1m x 1m","fertilizer":"Manure","water":"Drought tolerant","disease":"Mosaic","harvest":"9-12 months"},
            {"name":"Sweet Potatoes","why":"Loose vines cover soil","plant":"Rains","spacing":"30cm","fertilizer":"Manure","water":"Moderate","disease":"Weevils","harvest":"4-5 months"},
            {"name":"Bananas","why":"Staple for Central","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure + ash","water":"Mulch","disease":"Wilt","harvest":"12 months"},
        ]
    }
}

HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SoilSmart - Know Your Soil</title>
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#16a34a">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="apple-touch-icon" href="https://cdn-icons-png.flaticon.com/512/2909/2909762.png">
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
.paybox b{color:#92400e}
.lock{background:#fee2e2;border:2px solid #ef4444;border-radius:12px;padding:14px;text-align:center}
.install{background:#dbeafe;border:1px solid #3b82f6;border-radius:12px;padding:12px;text-align:center}
</style></head>
<body>
<header><h1>🌱 SoilSmart</h1><p>Take photo of soil → Know soil type → Best crops → How to care</p><p>For Uganda Farmers | English</p>
<p id="userBar" style="background:#14532d;padding:8px;border-radius:8px;margin-top:10px"></p>
</header>

<!-- NEW: NAME + PAYMENT + INSTALL -->
<div class="card" id="nameCard" style="display:none">
<h2>👋 Welcome to SoilSmart</h2>
<p>Enter your name to get <b>2 FREE scans</b>. After that, 1000 UGX for 10 scans.</p>
<input id="nameInput" placeholder="e.g. Godfrey Benaisa">
<button onclick="saveName()">Start - Get 2 Free Scans ✅</button>
<p style="font-size:13px;color:#666">Your name + device are saved. Refreshing link will NOT give new free scans.</p>
</div>

<div class="card install" id="installCard">
<b>📱 Download SoilSmart As App</b><br>
On Android Chrome: Tap <b>⋮ Menu → Add to Home Screen / Install App</b><br>
On iPhone Safari: Tap <b>Share → Add to Home Screen</b><br>
<button onclick="installApp()">📲 Install App Now</button>
<p id="installMsg" style="font-size:13px"></p>
</div>

<div class="card paybox" id="payCard" style="display:none">
<h2>🔒 Free Scans Finished</h2>
<p>You used your <b>2 FREE scans</b>. To continue, pay:</p>
<h2 style="color:#b45309">1000 UGX = 10 Scans</h2>
<p>Send money via <b>MTN MoMo</b> to:</p>
<h2 style="font-size:24px">0784403818</h2>
<p>Name: <b>GODFREY BENAISA</b></p>
<p>1. Go to MTN MoMo → Send 1000 to 0784403818<br>2. You will get SMS with <b>Transaction ID</b> (e.g. 1234567890)<br>3. Paste that ID below:</p>
<input id="txInput" placeholder="Enter Transaction ID from MTN SMS">
<input id="phoneInput" placeholder="Your MTN number e.g. 078... (for verification)">
<button onclick="submitPayment()" style="background:#f59e0b">✅ I Have Paid - Unlock 10 Scans</button>
<p id="payMsg"></p>
<p style="font-size:13px">Each Transaction ID can be used ONCE only. Fake IDs will be blocked by admin.</p>
</div>

<div class="card"><h2>📸 1. Scan My Soil</h2>
<p>Take clear photo of DRY soil in daylight, no shadow.</p>
<input type="file" id="photo" accept="image/*" capture="environment" onchange="preview(this)">
<img id="prev" style="display:none">
<p id="photoColor"></p>
<p><b>Colour?</b></p>
<select id="color"><option>Red</option><option>Dark / Black</option><option>Brown</option><option>Light / Sandy White</option></select>
<p><b>When wet, is it?</b></p>
<select id="texture"><option>Sticky - sticks to hand</option><option>Sandy - falls apart</option><option>Soft / Loamy - soft, crumbles</option><option>Smooth / Silky</option><option>Stony - many stones</option></select>
<p><b>Does water stay on top?</b></p>
<select id="water"><option>Yes - stays long</option><option>No - goes fast</option><option>Medium</option></select>
<p><b>Your Location (District)</b></p>
<input id="loc" placeholder="e.g. Mukono">
<button onclick="scan()">🔍 SCAN MY SOIL</button>
<p id="aiOut" style="white-space:pre-wrap"></p>
</div>

<div id="result" class="card" style="display:none">
<h2 id="soilName"></h2><p id="soilDesc"></p>
<h3>🌾 Best Crops For This Soil:</h3><div id="crops"></div>
<button onclick="saveFarm()">💾 Save My Farm</button>
<p id="saveMsg"></p>
</div>

<div class="card"><h2>💾 My Saved Farms</h2><div id="saved"></div><button onclick="loadSaved()">Show Saved</button></div>
<div class="card"><h2>📚 All Soil Types</h2><p id="allSoils"></p></div>

<script>
let photoData='';
let deferredPrompt=null;
window.addEventListener('beforeinstallprompt', e=>{ e.preventDefault(); deferredPrompt=e; });
function installApp(){
  if(deferredPrompt){ deferredPrompt.prompt(); deferredPrompt.userChoice.then(c=>{ document.getElementById('installMsg').innerText = c.outcome=='accepted' ? 'Installed! ✅ Check home screen' : 'Tap ⋮ → Add to Home Screen'; }); }
  else { document.getElementById('installMsg').innerText='On Chrome: Tap ⋮ → Add to Home Screen / Install App. On iPhone Safari: Share → Add to Home Screen'; }
}
// --- PAYMENT + NAME + ANTI-CHEAT LOGIC ---
function getDeviceId(){
  let id = localStorage.getItem('soilsmart_device');
  if(!id){
    id = 'dev_' + Math.random().toString(36).slice(2) + Date.now().toString(36);
    localStorage.setItem('soilsmart_device', id);
  }
  return id;
}
function getUser(){
  return { name: localStorage.getItem('soilsmart_name')||'', device: getDeviceId() };
}
async function refreshStatus(){
  let u = getUser();
  if(!u.name){ document.getElementById('nameCard').style.display='block'; document.getElementById('userBar').innerText='👋 New Customer - Enter name for 2 FREE scans'; return; }
  let r = await fetch('/api/status', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(u)}).then(r=>r.json());
  document.getElementById('nameCard').style.display='none';
  document.getElementById('userBar').innerText = '👋 Hello '+r.name+' | Credits Left: '+r.credits+' | Used: '+r.used+' | Total Scans: '+r.total;
  if(r.credits<=0){ document.getElementById('payCard').style.display='block'; }
  else { document.getElementById('payCard').style.display='none'; }
  return r;
}
async function saveName(){
  let n = document.getElementById('nameInput').value.trim();
  if(n.length<2){ alert('Enter your real name'); return; }
  localStorage.setItem('soilsmart_name', n);
  await refreshStatus();
  alert('Welcome '+n+'! You have 2 FREE scans.');
}
async function submitPayment(){
  let tx = document.getElementById('txInput').value.trim();
  let ph = document.getElementById('phoneInput').value.trim();
  let u = getUser();
  if(tx.length<5){ alert('Enter correct Transaction ID from MTN SMS'); return; }
  if(ph.length<10){ alert('Enter your MTN number'); return; }
  document.getElementById('payMsg').innerText='Verifying...';
  let r = await fetch('/api/pay', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({name:u.name, device:u.device, tx_id:tx, phone:ph})}).then(r=>r.json());
  document.getElementById('payMsg').innerText = r.message;
  if(r.success){ alert('Payment Confirmed! ✅ You now have '+r.credits+' scans'); await refreshStatus(); }
}
refreshStatus();

function preview(inp){
  let f=inp.files[0]; if(!f) return;
  let r=new FileReader(); r.onload=e=>{
    photoData=e.target.result;
    let img=document.getElementById('prev'); img.src=photoData; img.style.display='block';
    let temp=new Image(); temp.onload=function(){
      let c=document.createElement('canvas'); c.width=50; c.height=50;
      let ctx=c.getContext('2d'); ctx.drawImage(temp,0,0,50,50);
      let d=ctx.getImageData(0,0,50,50).data; let rr=0,gg=0,bb=0,n=0;
      for(let i=0;i<d.length;i+=4){rr+=d[i]; gg+=d[i+1]; bb+=d[i+2]; n++;}
      rr=Math.round(rr/n); gg=Math.round(gg/n); bb=Math.round(bb/n);
      document.getElementById('photoColor').innerText='Photo AI detected colour: R'+rr+' G'+gg+' B'+bb+' - '+(rr>gg+20?'Reddish soil':(rr<80?'Very dark soil':'Brown soil'));
      if(rr>gg+20) document.getElementById('color').value='Red';
      else if(rr<80) document.getElementById('color').value='Dark / Black';
      else document.getElementById('color').value='Brown';
    }; temp.src=photoData;
  }; r.readAsDataURL(f);
}
async function scan(){
 let st = await refreshStatus();
 if(!st || st.credits<=0){ alert('No credits left. Please pay 1000 UGX to 0784403818 to get 10 scans.'); document.getElementById('payCard').style.display='block'; return; }
 let color=document.getElementById('color').value;
 let tex=document.getElementById('texture').value;
 let water=document.getElementById('water').value;
 let loc=document.getElementById('loc').value;
 let u = getUser();
 document.getElementById('aiOut').innerText='Analysing photo + questions with AI...';
 fetch('/api/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({color:color,texture:tex,water:water,location:loc,photo:photoData, name:u.name, device:u.device})})
 .then(r=>r.json()).then(d=>{
   if(d.error){ document.getElementById('aiOut').innerText=d.error; refreshStatus(); return; }
   document.getElementById('aiOut').innerText='AI says: '+d.ai;
   document.getElementById('result').style.display='block';
   document.getElementById('soilName').innerText='Your Soil: '+d.soil;
   document.getElementById('soilDesc').innerText=d.desc;
   let html='';
   d.crops.forEach(c=>{
     html+='<div class="crop"><b>'+c.name+'</b> <span class="tag">'+c.harvest+'</span><br>Why: '+c.why+'<br>Plant: '+c.plant+' | Spacing: '+c.spacing+'<br>Water: '+c.water+'<br>Fertilizer: '+c.fertilizer+'<br>Disease: '+c.disease+'<br>Harvest: '+c.harvest+'</div>';
   });
   document.getElementById('crops').innerHTML=html;
   window.lastSoil=d.soil; window.lastLoc=loc;
   refreshStatus();
   window.scrollTo(0,400);
 });
}
function saveFarm(){
 let farms=JSON.parse(localStorage.getItem('farms')||'[]');
 farms.push({soil:window.lastSoil, loc:window.lastLoc, date:new Date().toLocaleString()});
 localStorage.setItem('farms', JSON.stringify(farms));
 document.getElementById('saveMsg').innerText='Saved! ✅';
}
function loadSaved(){
 let farms=JSON.parse(localStorage.getItem('farms')||'[]');
 if(!farms.length) document.getElementById('saved').innerText='No saved farms yet.';
 else document.getElementById('saved').innerHTML=farms.map(f=>'📍 '+f.loc+' - '+f.soil+' - '+f.date).join('<br>');
}
fetch('/api/soils').then(r=>r.json()).then(d=>{
 document.getElementById('allSoils').innerHTML=Object.keys(d).map(k=>'<b>'+k+'</b> - '+d[k].desc).join('<br><br>');
});
if('serviceWorker' in navigator){ navigator.serviceWorker.register('/sw.js').catch(()=>{}); }
</script></body></html>
"""

@app.route('/')
def home():
    return render_template_string(HTML)

@app.route('/manifest.json')
def manifest():
    return jsonify({"name":"SoilSmart","short_name":"SoilSmart","start_url":"/","display":"standalone","background_color":"#f0fdf4","theme_color":"#16a34a","icons":[{"src":"https://cdn-icons-png.flaticon.com/512/2909/2909762.png","sizes":"512x512","type":"image/png"}]})

@app.route('/sw.js')
def sw():
    return "self.addEventListener('fetch',e=>{e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))});", 200, {'Content-Type':'application/javascript'}

@app.route('/api/soils')
def soils():
    return jsonify(SOILS)

# --- NEW: STATUS / PAYMENT / ADMIN - ADDED, OLD LOGIC NOT CHANGED ---
@app.route('/api/status', methods=['POST'])
def status():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    device = (data.get('device') or '').strip()
    if not name or not device:
        return jsonify({"name": name, "credits": 0, "used": 0, "total": 0})
    db = load_db()
    key = hashlib.sha256(device.encode()).hexdigest()[:20]
    user = db["users"].get(key)
    if not user:
        user = {"name": name, "device": device, "credits": FREE_CHATS, "used": 0, "total": 0, "payments": []}
        db["users"][key] = user
        save_db(db)
    else:
        # Keep first name - prevents changing name to get free scans
        if user["name"] != name:
            name = user["name"]
    return jsonify({"name": user["name"], "credits": user["credits"], "used": user["used"], "total": user["total"]})

@app.route('/api/pay', methods=['POST'])
def pay():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    device = (data.get('device') or '').strip()
    tx_id = (data.get('tx_id') or '').strip().upper()
    phone = (data.get('phone') or '').strip()
    if not tx_id or len(tx_id) < 5:
        return jsonify({"success": False, "message": "Invalid Transaction ID. Copy it from MTN SMS."})
    db = load_db()
    # Anti-reuse: same TX ID cannot be used twice by anyone
    if tx_id in db["tx_ids"]:
        return jsonify({"success": False, "message": "This Transaction ID was already used. Use a new payment's ID. If you paid, contact 0784403818."})
    key = hashlib.sha256(device.encode()).hexdigest()[:20]
    user = db["users"].get(key)
    if not user:
        user = {"name": name, "device": device, "credits": FREE_CHATS, "used": 0, "total": 0, "payments": []}
        db["users"][key] = user
    # Auto-unlock: ID format check + not used before = unlock instantly.
    # You verify in /admin later - if fake, you can deduct in admin.
    user["credits"] += PAY_CREDITS
    user["payments"].append({"tx_id": tx_id, "phone": phone, "amount": PAY_PRICE, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "status": "auto_unlocked"})
    db["tx_ids"][tx_id] = {"device": device, "name": user["name"], "phone": phone, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_db(db)
    return jsonify({"success": True, "message": f"Payment confirmed! {PAY_CREDITS} scans added. You now have {user['credits']} scans.", "credits": user["credits"]})

@app.route('/admin')
def admin():
    code = request.args.get('code','')
    if code != ADMIN_CODE:
        return "Wrong admin code. Add ?code=YOUR_CODE - Set ADMIN_CODE in Render Env.", 403
    db = load_db()
    action = request.args.get('action','')
    tx = request.args.get('tx','')
    # Admin can block fake TX: ?code=...&action=block&tx=ID
    if action == 'block' and tx:
        if tx in db["tx_ids"]:
            info = db["tx_ids"][tx]
            key = hashlib.sha256(info["device"].encode()).hexdigest()[:20]
            u = db["users"].get(key)
            if u and u["credits"] >= PAY_CREDITS:
                u["credits"] -= PAY_CREDITS
            del db["tx_ids"][tx]
            save_db(db)
            return f"Blocked {tx} - deducted 10 credits from {info.get('name')}"
    html = "<h1>SoilSmart Admin - Godfrey</h1><p>Pay to: 0784403818 - GODFREY BENAISA - 1000 = 10 scans</p><h2>Users</h2>"
    for k,u in db["users"].items():
        html += f"<div><b>{u['name']}</b> - Credits: {u['credits']} - Used: {u['used']} - Payments: {len(u['payments'])} - {u['payments']}</div><hr>"
    html += "<h2>Transaction IDs Used</h2>"
    for tx_id, info in db["tx_ids"].items():
        html += f"<div>{tx_id} - {info} - <a href='/admin?code={code}&action=block&tx={tx_id}'>Block / Refund</a></div>"
    return html

def guess_soil(color, texture, water):
    if "Sticky" in texture:
        if "Red" in color or "Brown" in color:
            return "Clay-Loam Soil" if water == "Medium" else "Clay Soil"
        return "Clay Soil"
    if "Sandy" in texture:
        return "Sandy Soil"
    if "Silky" in texture:
        return "Silt Soil"
    if "Stony" in texture:
        return "Chalky Soil"
    if "Black" in color or "Dark" in color:
        if water == "Yes - stays long":
            return "Peaty Soil"
        return "Loam Soil"
    return "Loam Soil"

@app.route('/api/scan', methods=['POST'])
def scan():
    data = request.get_json() or {}
    color = data.get('color', '')
    texture = data.get('texture', '')
    water = data.get('water', '')
    loc = data.get('location', 'Uganda')
    name = (data.get('name') or '').strip()
    device = (data.get('device') or '').strip()

    # --- PAYMENT CHECK ADDED BEFORE SCAN ---
    db = load_db()
    key = hashlib.sha256(device.encode()).hexdigest()[:20] if device else "anon"
    user = db["users"].get(key)
    if not user:
        user = {"name": name or "Guest", "device": device, "credits": FREE_CHATS, "used": 0, "total": 0, "payments": []}
        db["users"][key] = user
        save_db(db)
    if user["credits"] <= 0:
        return jsonify({"error": "No credits left. Pay 1000 UGX to 0784403818 (GODFREY BENAISA) for 10 scans, enter Transaction ID to unlock."}), 402
    # Deduct 1 credit
    user["credits"] -= 1
    user["used"] += 1
    user["total"] += 1
    save_db(db)

    soil = guess_soil(color, texture, water)
    photo_note = "Photo uploaded by farmer. "
    ai_text = photo_note + f"Based on Colour {color}, Texture {texture}, Water {water}, Location {loc}, your soil is {soil}."
    if GROQ_API_KEY:
        try:
            headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
            payload = {
                "model": MODELS[0],
                "messages": [
                    {"role": "system", "content": "You are SoilSmart agronomist for Uganda. Explain soil type in simple English, 3 lines."},
                    {"role": "user", "content": f"Soil colour {color}, texture {texture}, water {water}, location {loc}, guessed soil {soil}. Confirm soil and give 2 care tips."}
                ],
                "temperature": 0.5,
                "max_tokens": 300
            }
            r = requests.post(GROQ_URL, headers=headers, json=payload, timeout=20)
            if r.status_code == 200:
                ai_text = r.json()["choices"][0]["message"]["content"]
        except Exception:
            pass
    info = SOILS.get(soil, SOILS["Loam Soil"])
    return jsonify({"soil": soil, "desc": info["desc"], "crops": info["crops"], "ai": ai_text, "credits_left": user["credits"]})

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))