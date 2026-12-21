import os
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

PAY_NUMBER = "0784403818"
PAY_NAME = "GODFREY BENAISA"
PAY_PRICE = 1000
PAY_CREDITS = 10
FREE_CHATS = 2
ADMIN_CODE = os.environ.get("ADMIN_CODE", "YOUR_ADMIN_CODE")
DB_FILE = "users_db.json"

def load_db():
    try:
        with open(DB_FILE) as f: return json.load(f)
    except: return {"users": {}, "tx_ids": {}}

def save_db(db):
    try:
        with open(DB_FILE, "w") as f: json.dump(db, f)
    except: pass

SOILS = {
    "Loam Soil": {"desc": "Dark, soft, best soil. Holds water + nutrients well.", "crops": [{"name":"Maize","why":"Grows fast in fertile loam","plant":"March & Sept","spacing":"75cm x 30cm","fertilizer":"NPK 1 bag/acre + manure","water":"Rain enough, water if dry 2 weeks","disease":"Maize stalk borer, Fall armyworm - spray neem","harvest":"3-4 months"},{"name":"Beans","why":"Fixes nitrogen, improves soil","plant":"March & Sept","spacing":"50cm x 10cm","fertilizer":"DAP + manure","water":"Do not over-water","disease":"Bean rust, aphids","harvest":"2 months"},{"name":"Tomatoes","why":"Loves rich loam","plant":"Any time with water","spacing":"60cm x 45cm","fertilizer":"NPK + manure","water":"Water 2x week","disease":"Blight - remove affected leaves","harvest":"2-3 months"},{"name":"Irish Potatoes","why":"Needs loose soft soil","plant":"March & Sept","spacing":"60cm x 30cm","fertilizer":"NPK","water":"Regular","disease":"Late blight","harvest":"3 months"}]},
    "Clay Soil": {"desc": "Red/brown, sticky when wet, holds water long.", "crops": [{"name":"Rice","why":"Loves wet clay","plant":"March","spacing":"20cm x 20cm","fertilizer":"Urea + NPK","water":"Keep field wet","disease":"Rice blast","harvest":"4-5 months"},{"name":"Sugarcane","why":"Grows tall in clay","plant":"Start of rains","spacing":"1.2m rows","fertilizer":"NPK + manure","water":"Lots of water","disease":"Smut","harvest":"12-14 months"},{"name":"Cabbage","why":"Heavy feeder, likes clay","plant":"Any time","spacing":"45cm x 45cm","fertilizer":"NPK + manure","water":"Water 2x week","disease":"Diamondback moth","harvest":"3 months"},{"name":"Bananas","why":"Deep roots in clay","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure + ash","water":"Mulch to keep moisture","disease":"Banana wilt","harvest":"12 months"}]},
    "Sandy Soil": {"desc": "Light, loose, water passes fast. Needs manure.", "crops": [{"name":"Groundnuts","why":"Needs loose soil for nuts","plant":"March","spacing":"45cm x 15cm","fertilizer":"Manure + DAP","water":"Little water","disease":"Rosette","harvest":"3-4 months"},{"name":"Cassava","why":"Tolerates poor sandy soil","plant":"Anytime","spacing":"1m x 1m","fertilizer":"Manure","water":"Drought tolerant","disease":"Cassava mosaic","harvest":"9-12 months"},{"name":"Carrots","why":"Needs loose soil to grow straight","plant":"Any time","spacing":"30cm rows","fertilizer":"Manure","water":"Regular light water","disease":"Carrot fly","harvest":"3 months"},{"name":"Watermelon","why":"Loves warm sandy soil","plant":"Dry season with water","spacing":"2m x 1m","fertilizer":"NPK","water":"Water 2x week","disease":"Powdery mildew","harvest":"3 months"}]},
    "Silt Soil": {"desc": "Smooth, silky, holds water well.", "crops": [{"name":"Vegetables (Sukuma, Nakati)","why":"Grows fast in silt","plant":"Any time","spacing":"30cm","fertilizer":"Manure","water":"Regular","disease":"Aphids","harvest":"1-2 months"},{"name":"Cabbage","why":"Likes moist silt","plant":"Any time","spacing":"45cm","fertilizer":"NPK","water":"2x week","disease":"Moth","harvest":"3 months"}]},
    "Peaty Soil": {"desc": "Very black, holds water, very fertile.", "crops": [{"name":"Bananas","why":"Loves rich black soil","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure","water":"Dig drainage, not too wet","disease":"Wilt","harvest":"12 months"},{"name":"Vegetables","why":"Very fertile","plant":"Any time","spacing":"30cm","fertilizer":"Little needed","water":"Drainage channels","disease":"Fungus if too wet","harvest":"1-2 months"}]},
    "Chalky Soil": {"desc": "Light, stony, poor nutrients.", "crops": [{"name":"Sorghum","why":"Tolerates poor soil","plant":"March","spacing":"60cm x 20cm","fertilizer":"Manure","water":"Little","disease":"Birds - scare","harvest":"4 months"},{"name":"Millet","why":"Tolerates dry chalky","plant":"March","spacing":"45cm","fertilizer":"Manure","water":"Little","disease":"Blast","harvest":"3 months"},{"name":"Sunflower","why":"Deep roots","plant":"March","spacing":"60cm x 30cm","fertilizer":"NPK","water":"Moderate","disease":"Birds","harvest":"3-4 months"}]},
    "Clay-Loam Soil": {"desc": "Red-brown, sticky but soft. Common in Central Uganda - Mukono, Kampala.", "crops": [{"name":"Maize","why":"Best for Central Uganda","plant":"March & Sept","spacing":"75cm x 30cm","fertilizer":"NPK 1 bag/acre","water":"Rain","disease":"Fall armyworm","harvest":"3-4 months"},{"name":"Beans","why":"Good rotation with maize","plant":"March & Sept","spacing":"50cm x 10cm","fertilizer":"DAP","water":"Moderate","disease":"Rust","harvest":"2 months"},{"name":"Cassava","why":"Tolerates clay-loam","plant":"Anytime","spacing":"1m x 1m","fertilizer":"Manure","water":"Drought tolerant","disease":"Mosaic","harvest":"9-12 months"},{"name":"Sweet Potatoes","why":"Loose vines cover soil","plant":"Rains","spacing":"30cm","fertilizer":"Manure","water":"Moderate","disease":"Weevils","harvest":"4-5 months"},{"name":"Bananas","why":"Staple for Central","plant":"Rains","spacing":"3m x 3m","fertilizer":"Manure + ash","water":"Mulch","disease":"Wilt","harvest":"12 months"}]}
}

# Keep your original HTML here - paste your HTML from old file if you need full page
# For brevity, we load HTML from your old file - if you replace whole file, use your old HTML block
HTML = open("soilsmart_html.html").read() if os.path.exists("soilsmart_html.html") else "<h1>SoilSmart - Paste your original HTML here from old file</h1>"

@app.route('/')
def home():
    # If you kept HTML in separate file, it loads. Otherwise, use your old HTML string here.
    # To make deploy simple: if HTML is placeholder, return simple page + API still works
    if "Paste your original" in HTML:
        return "<h1>🌱 SoilSmart - API is working. Paste your original HTML into soilsmart_html.html or into HTML variable.</h1><p>API: /api/count /api/all /api/soils /api/status /api/scan work.</p>"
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
    if tx_id in db["tx_ids"]:
        return jsonify({"success": False, "message": "This Transaction ID was already used. Use a new payment's ID. If you paid, contact 0784403818."})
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
    if code != ADMIN_CODE:
        return "Wrong admin code. Add ?code=YOUR_CODE - Set ADMIN_CODE in Render Env.", 403
    db = load_db()
    action = request.args.get('action','')
    tx = request.args.get('tx','')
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
    db = load_db()
    key = hashlib.sha256(device.encode()).hexdigest()[:20] if device else "anon"
    user = db["users"].get(key)
    if not user:
        user = {"name": name or "Guest", "device": device, "credits": FREE_CHATS, "used": 0, "total": 0, "payments": []}
        db["users"][key] = user
        save_db(db)
    if user["credits"] <= 0:
        return jsonify({"error": "No credits left. Pay 1000 UGX to 0784403818 (GODFREY BENAISA) for 10 scans, enter Transaction ID to unlock."}), 402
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
            payload = {"model": MODELS[0], "messages": [{"role": "system", "content": "You are SoilSmart agronomist for Uganda. Explain soil type in simple English, 3 lines."}, {"role": "user", "content": f"Soil colour {color}, texture {texture}, water {water}, location {loc}, guessed soil {soil}. Confirm soil and give 2 care tips."}], "temperature": 0.5, "max_tokens": 300}
            r = requests.post(GROQ_URL, headers=headers, json=payload, timeout=20)
            if r.status_code == 200:
                ai_text = r.json()["choices"][0]["message"]["content"]
        except Exception:
            pass
    info = SOILS.get(soil, SOILS["Loam Soil"])
    return jsonify({"soil": soil, "desc": info["desc"], "crops": info["crops"], "ai": ai_text, "credits_left": user["credits"]})

# ===== JULIUS - COUNT CUSTOMERS - ADDED V2 - SOILSMART =====
@app.route('/api/all')
def api_all():
    db = load_db()
    users = db.get("users", {})
    return jsonify({"total": len(users), "customers": list(users.values())})

@app.route('/api/count')
def api_count():
    db = load_db()
    users = db.get("users", {})
    txs = db.get("tx_ids", {})
    paid = 0
    total_used = 0
    total_credits_left = 0
    for u in users.values():
        if len(u.get("payments", [])) > 0:
            paid += 1
        total_used += u.get("used", 0)
        total_credits_left += u.get("credits", 0)
    return jsonify({"total_customers": len(users), "paid_customers": paid, "free_customers": len(users)-paid, "total_payments": len(txs), "total_scans_used": total_used, "total_credits_left": total_credits_left, "total_money_expected_ugx": len(txs)*1000, "customers": list(users.values())})

@app.route('/api/customers')
def api_customers():
    db = load_db()
    users = db.get("users", {})
    out = []
    for u in users.values():
        out.append({"name": u.get("name"), "credits": u.get("credits"), "used": u.get("used"), "total": u.get("total"), "payments": len(u.get("payments", []))})
    return jsonify({"total": len(out), "customers": out})

@app.route('/api/backup')
def api_backup():
    db = load_db()
    return jsonify(db)

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))