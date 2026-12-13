import os, io, base64
import requests
from flask import Flask, request, jsonify, render_template_string
from PIL import Image
import colorsys

app = Flask(__name__)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]

# --- SOIL DATABASE - UGANDA ---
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
            {"name":"Bananas","why":"Deep roots in clay","plant":"Start of rains","spacing":"3m x 3m","fertilizer":"Manure + ash","water":"Mulch to keep moisture","disease":"Banana wilt","harvest":"12 months"},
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
</style></head>
<body>
<header><h1>🌱 SoilSmart</h1><p>Take photo of soil → Know soil type → Best crops → How to care</p><p>For Uganda Farmers | English</p></header>

<div class="card"><h2>📸 1. Scan My Soil</h2>
<p>Take clear photo of DRY soil in daylight, no shadow.</p>
<input type="file" id="photo" accept="image/*" capture="environment" onchange="preview(this)">
<img id="prev" style="display:none">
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
function preview(inp){let f=inp.files[0]; if(!f) return; let r=new FileReader(); r.onload=e=>{photoData=e.target.result; document.getElementById('prev').src=photoData; document.getElementById('prev').style.display='block';}; r.readAsDataURL(f);}

function scan(){
 let color=document.getElementById('color').value;
 let tex=document.getElementById('texture').value;
 let water=document.getElementById('water').value;
 let loc=document.getElementById('loc').value;
 document.getElementById('aiOut').innerText='Analysing photo + questions with AI...';
 fetch('/api/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({color:color,texture:tex,water:water,location:loc,photo:photoData})})
 .then(r=>r.json()).then(d=>{
   document.getElementById('aiOut').innerText='AI says: '+d.ai;
   document.getElementById('result').style.display='block';
   document.getElementById('soilName').innerText='Your Soil: '+d.soil;
   document.getElementById('soilDesc').innerText=d.desc;
   let html='';
   d.crops.forEach(c=>{
     html+=`<div class="crop"><b>${c.name}</b> <span class="tag">${c.harvest}</span><br>Why: ${c.why}<br>🌱 Plant: ${c.plant} | Spacing: ${c.spacing}<br>💧 Water: ${c.water}<br>🧪 Fertilizer: ${c.fertilizer}<br>🐛 Disease: ${c.disease}<br>📅 Harvest: ${c.harvest}</div>`;
   });
   document.getElementById('crops').innerHTML=html;
   window.lastSoil=d.soil; window.lastLoc=loc;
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
 else document.getElementById('saved').innerHTML=farms.map(f=>`📍 ${f.loc} - ${f.soil} - ${f.date}`).join('<br>');
}
fetch('/api/soils').then(r=>r.json()).then(d=>{
 document.getElementById('allSoils').innerHTML=Object.keys(d).map(k=>`<b>${k}</b> - ${d[k].desc}<br>`).join('<br><br>');
});
</script></body></html>
"""

@app.route('/')
def home():
    return render_template_string(HTML)

@app.route('/api/soils')
def soils():
    return jsonify(SOILS)

def guess_soil(color, texture, water):
    # Rule-based + Photo AI logic
    if "Sticky" in texture:
        if "Red" in color or "Brown" in color:
            return "Clay-Loam Soil" if water=="Medium" else "Clay Soil"
        return "Clay Soil"
    if "Sandy" in texture:
        return "Sandy Soil"
    if "Silky" in texture:
        return "Silt Soil"
    if "Stony" in texture:
        return "Chalky Soil"
    if "Black" in color or "Dark" in color:
        if water=="Yes - stays long":
            return "Peaty Soil"
        return "Loam Soil"
    return "Loam Soil"

@app.route('/api/scan', methods=['POST'])
def scan():
    data = request.get_json() or {}
    color = data.get('color','')
    texture = data.get('texture','')
    water = data.get('water','')
    loc = data.get('location','Uganda')
    photo = data.get('photo','')

    soil = guess_soil(color, texture, water)

    # Photo colour analysis (simple AI)
    photo_note = ""
    if photo:
        try:
            header, encoded = photo.split(",",1)
            img = Image.open(io.BytesIO(base64.b64decode(encoded))).convert("RGB").resize((100,100))
            pixels = list(img.getdata())
            r = sum(p[0] for p in pixels)//len(pixels)
            g = sum(p[1] for p in pixels)//len(pixels)
            b = sum(p[2] for p in pixels)//len(pixels)
            # Reddish soil -> clay
            if r > g+20 and r > b+20:
                photo_note = f"Photo shows reddish soil (R{r} G{g} B{b}) - confirms clay/red soil. "
                if soil=="Loam Soil":
                    soil="Clay-Loam Soil"
            elif r<80 and g<80 and b<80:
                photo_note = f"Photo shows very dark soil (R{r} G{g} B{b}) - rich organic / peaty. "
            else:
                photo_note = f"Photo analysed - average colour R{r} G{g} B{b}. "
        except Exception as e:
            photo_note = ""

    # Groq AI explanation
    ai_text = photo_note + f"Based on Colour {color}, Texture {texture}, Water {water}, Location {loc}, your soil is {soil}."
    if GROQ_API_KEY:
        try:
            headers={"Authorization":f"Bearer {GROQ_API_KEY}","Content-Type":"application/json"}
            payload={"model":MODELS[0],"messages":[{"role":"system","content":"You are SoilSmart agronomist for Uganda. Explain soil type in simple English, 3 lines."},{"role":"user","content":f"Soil colour {color}, texture {texture}, water {water}, location {loc}, photo note {photo_note}, guessed soil {soil}. Confirm soil and give 2 care tips."}],"temperature":0.5,"max_tokens":300}
            r=requests.post(GROQ_URL,headers=headers,json=payload,timeout=20)
            if r.status_code==200:
                ai_text=r.json()["choices"][0]["message"]["content"]
        except:
            pass

    info = SOILS.get(soil, SOILS["Loam Soil"])
    return jsonify({"soil": soil, "desc": info["desc"], "crops": info["crops"], "ai": ai_text})

if __name__=='__main__':
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))