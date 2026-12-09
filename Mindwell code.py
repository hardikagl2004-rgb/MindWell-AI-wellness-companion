"""
MindWell: AI wellness companion (single-file Streamlit app)

Install : pip install "streamlit>=1.68" google-genai pandas reportlab
Key     : never write it in this file. Use Secrets online, or .streamlit/secrets.toml on your computer
Run     : streamlit run app.py
"""

import hashlib
import hmac
import html
import json
import math
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, time as dtime, timedelta, timezone

import altair as alt
import pandas as pd
import streamlit as st

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

# ───────────────────────── Page + theme ─────────────────────────
# Dark theme set from code, so no extra config file is needed
for option, value in {"base": "dark", "primaryColor": "#ff4d9d", "backgroundColor": "#120b2e",
                      "secondaryBackgroundColor": "#241552", "textColor": "#f4f1ff"}.items():
    st.config.set_option(f"theme.{option}", value)

try:  # hide Deploy button and menu from the start, where this Streamlit version allows it
    st.config.set_option("client.toolbarMode", "minimal")
except Exception:
    pass

st.set_page_config(page_title="MindWell", page_icon="🔮", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@600;800&family=Manrope:wght@400;600;700&display=swap');
:root {--violet:#7b5cff; --pink:#ff4d9d; --orange:#ff9f45; --aqua:#2ef2d0;
       --glass:rgba(255,255,255,.07); --line:rgba(255,255,255,.14);}
.stApp {background:linear-gradient(125deg,#120b2e,#2a0f4a,#0b2447,#3a0d38,#120b2e);
        background-size:400% 400%; animation:drift 24s ease infinite;}
@keyframes drift {0%,100%{background-position:0% 50%} 50%{background-position:100% 50%}}
.stApp p, .stApp label, .stApp li {font-family:'Manrope',sans-serif;}
h1,h2,h3,h4 {font-family:'Sora',sans-serif !important;}
header[data-testid="stHeader"] {background:transparent;}
[data-testid="stToolbar"], [data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
.stAppDeployButton, [data-testid="stDecoration"], [data-testid="stStatusWidget"],
#MainMenu, footer, [data-testid="stFooter"] {display:none !important; visibility:hidden !important;}
.block-container {padding-top:2.5rem;}
section[data-testid="stSidebar"] {background:linear-gradient(180deg,#1d1048,#12082b);
        border-right:1px solid var(--line);}
div[role="tablist"] {gap:8px; background:var(--glass); padding:7px; border-radius:999px;
        width:fit-content; max-width:100%; border:1px solid var(--line);}
div[role="tab"] {border-radius:999px; padding:6px 20px !important; transition:.25s;}
div[role="tab"]:hover {background:rgba(255,255,255,.1);}
div[role="tab"][aria-selected="true"] {background:linear-gradient(90deg,var(--violet),var(--pink));
        box-shadow:0 6px 22px -6px var(--pink);}
div[role="tab"] p {color:#fff !important; font-weight:700;}
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"],
.react-aria-SelectionIndicator {display:none !important;}
.card {background:var(--glass); backdrop-filter:blur(14px); border:1px solid var(--line);
        border-radius:22px; padding:18px; margin-bottom:14px; position:relative; overflow:hidden;
        box-shadow:inset 0 0 40px -22px var(--c); transition:transform .25s, box-shadow .25s;}
.card:hover {transform:perspective(700px) rotateX(5deg) rotateY(-5deg) translateY(-6px);
        box-shadow:inset 0 0 50px -18px var(--c), 0 16px 34px -14px var(--c);}
.card .t {font-size:.9rem; color:#d6ccff;}
.card .v {font-family:'Sora',sans-serif; font-size:1.6rem; font-weight:800; color:var(--c);}
.bar {height:9px; border-radius:9px; background:rgba(255,255,255,.12); overflow:hidden;}
.bar div {height:100%; border-radius:9px; background:linear-gradient(90deg,var(--violet),var(--c));
        animation:grow 1s ease-out;}
@keyframes grow {from{width:0}}
.ring {--p:0; width:168px; height:168px; margin:4px auto 16px; border-radius:50%;
        display:grid; place-items:center;
        background:conic-gradient(var(--c) calc(var(--p)*1%), rgba(255,255,255,.1) 0);
        box-shadow:0 0 46px -12px var(--c);}
.ring div {width:132px; height:132px; border-radius:50%; background:#1b0f3d;
        display:flex; flex-direction:column; align-items:center; justify-content:center;}
.ring b {font:800 2.5rem 'Sora',sans-serif; color:#fff; line-height:1;}
.ring span {color:#d6ccff; font-size:.85rem;}
.crisis {background:#4a0d1c; border:2px solid #ff7185; border-radius:18px; padding:16px;
        margin:10px 0; color:#fff0f2;}
div[data-testid="stChatMessage"] {background:var(--glass); border:1px solid var(--line);
        border-radius:20px;}
div[data-testid="stChatMessage"]:has([aria-label*="user"]) {
        background:linear-gradient(100deg,rgba(123,92,255,.45),rgba(255,77,157,.3));}
div[data-testid="stChatInput"] > div {border:2px solid transparent; border-radius:999px;
        background:linear-gradient(#1b0f3d,#1b0f3d) padding-box,
        linear-gradient(90deg,var(--aqua),var(--violet),var(--pink),var(--orange)) border-box;}
div[data-testid="stChatInput"] div {background-color:transparent;}
button[data-variant="pills"] {border-radius:999px; border:1px solid var(--line);
        background:var(--glass); transition:.2s;}
button[data-variant="pills"]:hover {border-color:var(--aqua);
        transform:translateY(-3px); box-shadow:0 8px 20px -8px var(--aqua);}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
        background:linear-gradient(90deg,var(--violet),var(--pink),var(--orange),var(--violet));
        background-size:300% 100%; border:0; border-radius:999px; padding-inline:22px;
        transition:background-position .6s, transform .2s;}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover {
        background-position:100% 0; transform:translateY(-2px);}
.stButton button p, .stDownloadButton button p, .stFormSubmitButton button p {
        color:#fff !important; font-weight:700;}
div[data-testid="stForm"] {background:var(--glass); border-color:var(--line); border-radius:22px;}
@media (prefers-reduced-motion:reduce) {*{animation:none !important; transition:none !important;}}
</style>
""", unsafe_allow_html=True)

# Interactive aura: colours follow the cursor, bursts on click, and shift with your state
SPHERE_JS = r"""
function mind3d(c,o){
 const x=c.getContext('2d'),cols=o.cols,names=o.names||[],still=matchMedia('(prefers-reduced-motion:reduce)').matches;
 let W,H,CX,CY,R,ax=.35,ay=0,tx=.35,drag=false,lx=0,ly=0,boost=0,sig=[];
 const N=o.n||140,P=[],E=[],seen=new Set(),S=Array.from({length:o.stars||0},()=>[Math.random(),Math.random(),Math.random()]);
 for(let i=0;i<N;i++){const y=1-2*(i+.5)/N,r=Math.sqrt(1-y*y),a=i*2.39996323;P.push([Math.cos(a)*r,y,Math.sin(a)*r])}
 for(let i=0;i<N;i++){const d=[];for(let j=0;j<N;j++){if(i!==j){const a=P[i][0]-P[j][0],b=P[i][1]-P[j][1],e=P[i][2]-P[j][2];d.push([a*a+b*b+e*e,j])}}
  d.sort((p,q)=>p[0]-q[0]);for(let k=0;k<3;k++){const j=d[k][1],key=i<j?i+'-'+j:j+'-'+i;if(!seen.has(key)){seen.add(key);E.push([i,j])}}}
 function size(){W=c.width=c.clientWidth;H=c.height=c.clientHeight;const wide=W>760;CX=wide?W*(o.cx||.7):W/2;CY=H/2;R=Math.min(H*(o.k||.3),W*(wide?.22:.3))}
 size();addEventListener('resize',size);
 function pr(p){const c1=Math.cos(ay),s1=Math.sin(ay),c2=Math.cos(ax),s2=Math.sin(ax);
  const x1=p[0]*c1+p[2]*s1,z1=-p[0]*s1+p[2]*c1,y2=p[1]*c2-z1*s2,z2=p[1]*s2+z1*c2,s=4/(4+z2);
  return {x:CX+x1*R*s,y:CY+y2*R*s,z:z2,s:s}}
 c.addEventListener('pointerdown',e=>{drag=true;lx=e.clientX;ly=e.clientY;boost=1;try{c.setPointerCapture(e.pointerId)}catch(_){}});
 c.addEventListener('pointermove',e=>{if(drag){ay+=(e.clientX-lx)*.01;ax+=(e.clientY-ly)*.01;lx=e.clientX;ly=e.clientY}
  else{const r=c.getBoundingClientRect();tx=.35+((e.clientY-r.top)/r.height-.5)*.7}});
 ['pointerup','pointercancel'].forEach(n=>c.addEventListener(n,()=>drag=false));
 function ring(i,a){const rr=1.45+i*.22,tl=.5+i*.45,ph=i*1.2,x0=Math.cos(a)*rr,z0=Math.sin(a)*rr,y1=z0*Math.sin(tl),z1=z0*Math.cos(tl);
  return [x0*Math.cos(ph)+z1*Math.sin(ph),y1,-x0*Math.sin(ph)+z1*Math.cos(ph)]}
 function draw(t){t/=1000;
  if(!drag){ay+=(o.spin||.003)+boost*.02;boost*=.95;ax+=(tx-ax)*.04}
  x.clearRect(0,0,W,H);
  S.forEach(s=>{const px=((s[0]*W-ay*40*s[2])%W+W)%W;x.globalAlpha=.2+.6*s[2];x.fillStyle='#fff';x.fillRect(px,s[1]*H,1+s[2]*1.5,1+s[2]*1.5)});x.globalAlpha=1;
  const g=x.createRadialGradient(CX,CY,0,CX,CY,R*2.1);g.addColorStop(0,cols[1]+'66');g.addColorStop(.5,cols[2]+'22');g.addColorStop(1,'#0000');x.fillStyle=g;x.fillRect(0,0,W,H);
  const Q=P.map(pr);x.lineWidth=1;
  E.forEach(e=>{const a=Q[e[0]],b=Q[e[1]],d=(a.z+b.z)/2;x.strokeStyle='rgba(190,170,255,'+(.07+.33*(1-(d+1)/2))+')';x.beginPath();x.moveTo(a.x,a.y);x.lineTo(b.x,b.y);x.stroke()});
  Q.forEach((q,i)=>{const k=1-(q.z+1)/2;x.fillStyle=cols[i%cols.length];x.globalAlpha=.25+.75*k;x.beginPath();x.arc(q.x,q.y,1.2+2.8*k*q.s,0,7);x.fill()});x.globalAlpha=1;
  if(!still&&Math.random()<.2)sig.push({e:E[Math.floor(Math.random()*E.length)],t:0,c:cols[Math.floor(Math.random()*cols.length)]});
  sig=sig.filter(s=>s.t<1);sig.forEach(s=>{s.t+=.03;const a=Q[s.e[0]],b=Q[s.e[1]];x.shadowColor=s.c;x.shadowBlur=14;x.fillStyle='#fff';x.beginPath();x.arc(a.x+(b.x-a.x)*s.t,a.y+(b.y-a.y)*s.t,2.6,0,7);x.fill();x.shadowBlur=0});
  cols.forEach((k,i)=>{x.strokeStyle=k+'77';x.beginPath();
   for(let a=0;a<=6.4;a+=.12){const q=pr(ring(i,a));a?x.lineTo(q.x,q.y):x.moveTo(q.x,q.y)}x.stroke();
   const q=pr(ring(i,t*(.5-i*.07)+i*1.9));x.shadowColor=k;x.shadowBlur=22;x.fillStyle=k;x.beginPath();x.arc(q.x,q.y,(5+q.s*3)*(o.pl||1),0,7);x.fill();x.shadowBlur=0;
   if(names[i]&&W>520){x.fillStyle='#fff';x.font='600 13px Manrope,sans-serif';x.fillText(names[i],q.x+13,q.y+4)}});
  if(!still)requestAnimationFrame(draw)}
 requestAnimationFrame(draw);
}
"""

HERO = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@800&family=Manrope:wght@600&display=swap');
body{margin:0;overflow:hidden;font-family:Manrope,sans-serif;color:#fff}
#w{position:relative;height:300px;border-radius:30px;overflow:hidden;background:linear-gradient(135deg,#120a30,#1f0f45)}
canvas{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:pan-y}
#t{position:absolute;left:6%;top:50%;transform:translateY(-50%);pointer-events:none;text-shadow:0 3px 24px #12062dcc}
h1{font:800 clamp(2.3rem,6.5vw,4.4rem)/1.05 Sora,sans-serif;margin:0;letter-spacing:-.03em}
p{margin:12px 0 0;font-size:clamp(.95rem,2vw,1.15rem);max-width:30ch}
@media(max-width:760px){canvas{opacity:.55}}
</style>
<div id="w"><canvas id="c"></canvas>
<div id="t"><h1>MindWell</h1><p>Say what is on your mind, in any language. __LINE__</p></div></div>
<script>__SPHERE__
mind3d(document.getElementById('c'),{cols:__COLORS__,n:120,k:.36,cx:.76,stars:50,spin:.004,pl:.8});
</script>
""".replace("__SPHERE__", SPHERE_JS)



QUICK = {
    "😣 I'm stressed": "I am feeling stressed",
    "🌙 I can't sleep": "I have trouble with sleep and feel tired",
    "🫂 I feel lonely": "I am feeling lonely",
    "🌈 Something good happened": "Something good happened and I feel happy",
}


def pick_quick():
    picked = st.session_state.get("pill")
    if picked:
        st.session_state.quick = QUICK[picked]
        st.session_state.pill = None


def hero():
    colors, line = ["#7b5cff", "#ff4d9d", "#ff9f45", "#2ef2d0"], "Drag the mind to spin it."
    if st.session_state.get("analysis"):
        now = st.session_state.analysis[-1]
        well = wellness_score(now)
        if now["risk"] == "high":
            colors, line = ["#7b5cff", "#4da3ff", "#2ef2d0", "#b9a7ff"], "You are not alone."
        elif well >= 65:
            colors, line = ["#2ef2d0", "#b6ff5c", "#ffd84d", "#4da3ff"], "Your aura looks bright."
        elif well < 45:
            colors, line = ["#7b5cff", "#4da3ff", "#c04dff", "#ff4d9d"], "Take it gently today."
    st.iframe(HERO.replace("__COLORS__", json.dumps(colors)).replace("__LINE__", line), height=310)


# ───────────────────────── Constants ─────────────────────────
LANGUAGES = {
    "Auto detect": "", "English": "en-IN", "Hindi": "hi-IN", "Marathi": "mr-IN",
    "Tamil": "ta-IN", "Telugu": "te-IN", "Kannada": "kn-IN", "Malayalam": "ml-IN",
    "Bengali": "bn-IN", "Gujarati": "gu-IN", "Punjabi": "pa-IN", "Urdu": "ur-IN",
    "Spanish": "es-ES", "French": "fr-FR", "German": "de-DE", "Arabic": "ar-SA",
    "Japanese": "ja-JP", "Chinese": "zh-CN", "Other (type below)": "",
}

SCORES = [  # key, label, colour, higher_is_better
    ("mood", "😊 Mood", "#2ef2d0", True),
    ("stress", "🔥 Stress", "#ff9f45", False),
    ("anxiety", "🌪️ Anxiety", "#b39bff", False),
    ("energy", "⚡ Energy", "#ffd84d", True),
]

CRISIS_PATTERNS = [
    r"suicid", r"kill (myself|me)\b", r"end (my life|it all)", r"want(ed)? to die",
    r"self[- ]?harm", r"hurt(ing)? myself", r"better off dead", r"don'?t want to live",
    r"आत्महत्या", r"मरना चाहत", r"जीना नहीं चाहत", r"मरावंसं", r"जगायचं नाही",
    r"தற்கொலை", r"marna chaht", r"jeena nahi", r"jagaycha nahi",
]

FREQUENCY = ["Not at all", "Several days", "More than half the days", "Nearly every day"]

PHQ9 = [
    "Little interest or pleasure in doing things",
    "Feeling down, depressed, or hopeless",
    "Trouble falling or staying asleep, or sleeping too much",
    "Feeling tired or having little energy",
    "Poor appetite or overeating",
    "Feeling bad about yourself, or that you are a failure or have let yourself or your family down",
    "Trouble concentrating on things, such as reading or watching television",
    "Moving or speaking noticeably slowly, or being unusually fidgety or restless",
    "Thoughts that you would be better off dead, or of hurting yourself",
]

GAD7 = [
    "Feeling nervous, anxious, or on edge",
    "Not being able to stop or control worrying",
    "Worrying too much about different things",
    "Trouble relaxing",
    "Being so restless that it is hard to sit still",
    "Becoming easily annoyed or irritable",
    "Feeling afraid as if something awful might happen",
]

SYSTEM_PROMPT = """You are MindWell, a warm, attentive AI wellness companion.
You are not a licensed psychologist: never diagnose or prescribe medication.

How to respond:
- Listen first. Reflect what the person said, then ask at most one gentle question.
- Keep replies under 70 words. Offer a practical step only when it fits.
- Do not agree with hopeless or harmful beliefs.
- If there is any sign of suicide, self-harm or danger, set risk to "high", respond with care,
  ask them to contact Tele-MANAS (14416, India) or emergency services (112) now,
  and to reach a trusted person. Never describe methods.
- {language_rule}
- {memory}

Return only JSON with these keys:
reply (string), transcript (the user's latest message as text; transcribe it if audio),
language_code (BCP-47 code of your reply), state (2-4 word description of how the person seems),
mood, stress, anxiety, energy (integers 0-100, estimated from the whole conversation),
risk ("low", "moderate" or "high"), suggestions (list of up to 2 short strings).
Write state and suggestions in the same language as reply."""

# Basic mode (no AI): feeling -> (keywords, state, mood, stress, anxiety, energy, tip)
BASIC = {
    "stress": (r"stress|pressure|overwhelm|exam|deadline|तनाव|परेशान|ताण|tension",
               "Stressed", 40, 80, 60, 45, "Pick one small task and do only that for 10 minutes."),
    "anxiety": (r"anxi|worr|nervous|panic|scared|afraid|चिंता|घबरा|डर|काळजी|भीती",
                "Anxious", 40, 65, 80, 50, "Try the breathing exercise in the Calm corner."),
    "sad": (r"\bsad|lonely|alone|cry|depress|hopeless|hurt|उदास|दुख|अकेल|दुःख|एकटे|udas",
            "Low or sad", 25, 60, 50, 30, "Message someone you trust today."),
    "tired": (r"tired|exhaust|sleep|drained|थक|नींद|थकवा|झोप|thak",
              "Tired", 45, 55, 40, 20, "Plan a screen-free wind-down before bed."),
    "happy": (r"happy|great|good|excited|calm|relaxed|खुश|अच्छा|आनंद|छान|khush",
              "Positive", 80, 25, 20, 75, "Note down what went well today."),
}
NEGATION = r"\b(not|no|never)\b|n't|नहीं|नाही"

# ───────────────────────── Helpers ─────────────────────────
def get_secret(name, default=""):
    """Server-side only. Users are never asked for a key."""
    if os.getenv(name):
        return os.getenv(name).strip()
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


@st.cache_resource
def get_client(key, timeout=20000):
    # fail fast instead of retrying silently for a long time
    options = types.HttpOptions(timeout=timeout, retry_options=types.HttpRetryOptions(attempts=1))
    return genai.Client(api_key=key, http_options=options)


def has_crisis_words(text):
    return any(re.search(p, text or "", re.IGNORECASE) for p in CRISIS_PATTERNS)


def clamp(value):
    try:
        return max(0, min(100, int(float(value))))
    except (TypeError, ValueError):
        return 50


def explain(err):
    """Short, safe reason shown to the user. Full details go to the terminal."""
    text = str(err).lower()
    if "not installed" in text:
        return "Run: pip install google-genai"
    if "not set" in text:
        return "No API key found. Add GEMINI_API_KEY under Secrets (online) or in .streamlit/secrets.toml (your computer)."
    if "api key" in text or "api_key" in text or "permission_denied" in text:
        return "Google rejected the API key. Create a new one in Google AI Studio."
    if "timed out" in text or "timeout" in text or "deadline" in text:
        return "Gemini took too long to answer. Check your internet and try again."
    if "unexpected format" in text or "expecting value" in text or "json" in text or "keyerror" in text:
        return "The AI's answer was in an unexpected format. Press the button again."
    if "429" in text or "quota" in text:
        return "The Gemini usage limit was reached. Wait a while and try again."
    detail = re.sub(r"AIza[\w-]+|AQ\.[\w-]+", "[key hidden]", str(err))[:220]
    return f"Could not get an answer from Gemini. Technical detail: {detail}"


def basic_reply(text, language):
    """Keyword-based fallback so the app still responds without the AI."""
    if has_crisis_words(text):
        return {"reply": "I'm really glad you told me. Please call Tele-MANAS on 14416 or "
                         "emergency 112 now, and ask someone you trust to stay with you.",
                "state": "Needs support now", "risk": "high", "mood": 10, "stress": 90,
                "anxiety": 80, "energy": 20, "suggestions": ["Call 14416 now"]}
    found = [v for v in BASIC.values() if re.search(v[0], text, re.IGNORECASE)]
    if not found or re.search(NEGATION, text, re.IGNORECASE):
        return {"reply": "I'm listening. Can you tell me more about how you are feeling "
                         "and what has been happening?"}
    avg = [round(sum(f[i] for f in found) / len(found)) for i in range(2, 6)]
    state = " and ".join(f[1] for f in found[:2])
    return {"reply": f"It sounds like you may be feeling {state.lower()}. "
                     "What has been weighing on you the most?",
            "state": state, "risk": "moderate" if avg[0] < 50 else "low",
            **dict(zip(("mood", "stress", "anxiety", "energy"), avg)),
            "suggestions": [f[6] for f in found][:3]}


def ask_ai(history, text, audio, language):
    key = get_secret("GEMINI_API_KEY")
    if genai is None:
        raise RuntimeError("The google-genai package is not installed.")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set on the server.")

    rule = ("Reply in the same language and script style the user uses."
            if language == "Auto detect" else f"Always reply in {language}.")

    recent = list(history[-8:])
    while recent and recent[0]["role"] != "user":
        recent.pop(0)  # Gemini wants the conversation to start with the person's turn
    contents = [
        types.Content(role="user" if m["role"] == "user" else "model",
                      parts=[types.Part.from_text(text=m["content"])])
        for m in recent
    ]
    if audio:
        parts = [types.Part.from_text(text="This is my voice message."),
                 types.Part.from_bytes(data=audio, mime_type="audio/wav")]
    else:
        parts = [types.Part.from_text(text=text)]
    contents.append(types.Content(role="user", parts=parts))

    # fastest model first; "thinking" is kept low so replies come quickly
    levels = {"gemini-3.5-flash-lite": "minimal", "gemini-3.8-flash": "low"}
    custom = get_secret("GEMINI_MODEL")
    models = ([custom] if custom else []) + list(levels)
    if st.session_state.get("model") in models:
        models.insert(0, st.session_state.model)  # reuse the one that worked

    last_error = None
    for model in dict.fromkeys(models):
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT.format(language_rule=rule, memory=memory_text()),
            response_mime_type="application/json",
            thinking_config=(types.ThinkingConfig(thinking_level=levels[model])
                             if model in levels else None),
        )
        try:
            started = time.time()
            response = get_client(key).models.generate_content(
                model=model, contents=contents, config=config)
            data = json.loads(response.text)
            if not isinstance(data, dict) or not data.get("reply"):
                raise ValueError("Incomplete AI response")
            st.session_state.model = model
            st.session_state.seconds = time.time() - started
            return data
        except Exception as err:  # try the next model
            last_error = err
            print(model, "failed:", err)
            if "api key" in str(err).lower() or "api_key" in str(err).lower():
                break  # another model will not help
    raise RuntimeError(f"AI request failed: {last_error}")


def handle_message(text="", audio=None, language="Auto detect"):
    """Returns False only when a voice message could not be processed."""
    flagged = has_crisis_words(text)
    if flagged:
        st.session_state.crisis = True
    try:
        with st.spinner("Listening..."):
            data = ask_ai(st.session_state.messages, text, audio, language)
    except RuntimeError as err:
        print(err)  # details stay in the server log
        if audio:
            st.session_state.error = ("Voice needs the AI. " + explain(err) +
                                      " Your recording is kept, so you can send it again.")
            return False
        st.session_state.error = "Basic mode reply (AI unavailable). " + explain(err)
        data = basic_reply(text, language)

    said = text or data.get("transcript") or "(voice message)"
    st.session_state.messages.append({"role": "user", "content": said})
    st.session_state.messages.append({"role": "assistant", "content": str(data["reply"])})

    risk = str(data.get("risk", "low")).lower()
    if flagged or has_crisis_words(said) or risk == "high":
        st.session_state.crisis = True
        risk = "high"

    if "state" in data:  # basic mode gives no scores when it can't tell
        suggestions = data.get("suggestions")
        st.session_state.analysis.append({
            "time": datetime.now().strftime("%H:%M:%S"),
            "state": str(data["state"]),
            "risk": risk,
            "suggestions": [str(x) for x in suggestions][:3] if isinstance(suggestions, list) else [],
            **{k: clamp(data.get(k)) for k, *_ in SCORES},
        })
    st.session_state.speak = (str(data["reply"]),
                              str(data.get("language_code") or LANGUAGES.get(language) or "en-IN"))
    st.session_state.last_reply = st.session_state.speak
    return True


def speak(text, lang):
    safe = json.dumps(text).replace("<", "\\u003c")
    code = json.dumps(lang).replace("<", "")
    stamp = datetime.now().timestamp()  # makes every replay run again
    st.iframe(f"""<script>
      // {stamp}
      const s = window.speechSynthesis, u = new SpeechSynthesisUtterance({safe});
      u.lang = {code}; u.rate = 0.95;
      const v = s.getVoices().find(x => x.lang.startsWith(u.lang.slice(0, 2)));
      if (v) u.voice = v;
      s.cancel(); s.speak(u);
    </script>""", height=1)


def card(title, value, color, percent=None):
    bar = "" if percent is None else f'<div class="bar"><div style="width:{percent}%"></div></div>'
    st.markdown(f'<div class="card" style="--c:{color}"><div class="t">{html.escape(title)}</div>'
                f'<div class="v">{html.escape(str(value))}</div>{bar}</div>',
                unsafe_allow_html=True)


def wellness_score(e):
    return round((e["mood"] + e["energy"] + (100 - e["stress"]) + (100 - e["anxiety"])) / 4)


def severity(total, kind):
    bands = ([(4, "Minimal"), (9, "Mild"), (14, "Moderate"), (19, "Moderately severe"), (27, "Severe")]
             if kind == "PHQ-9" else
             [(4, "Minimal"), (9, "Mild"), (14, "Moderate"), (21, "Severe")])
    return next(label for limit, label in bands if total <= limit)


def questionnaire(name, questions):
    n = st.session_state.get("nonce", 0)  # changes on Clear, so answers reset
    with st.form(f"{name}-{n}"):
        st.markdown("**Over the last 2 weeks, how often have you been bothered by:**")
        answers = [st.radio(f"{i}. {q}", FREQUENCY, index=None, horizontal=True, key=f"{name}-{n}-{i}")
                   for i, q in enumerate(questions, 1)]
        submitted = st.form_submit_button(f"Get my {name} score")
    if submitted:
        if None in answers:
            st.warning("Please answer every question.")
            return
        values = [FREQUENCY.index(a) for a in answers]
        total = sum(values)
        st.session_state.tests[name] = {"score": total, "level": severity(total, name), "answers": values}
        if name == "PHQ-9" and values[8] > 0:
            st.session_state.crisis = True
    if name in st.session_state.tests:
        result = st.session_state.tests[name]
        card(f"{name} result (screening, not a diagnosis)",
             f"{result['score']} / {len(questions) * 3} · {result['level']}", "#ff4d9d",
             round(result["score"] / (len(questions) * 3) * 100))
        if result["score"] >= 10:
            st.info("A score of 10 or more is worth discussing with a mental-health professional.")


# ───────────────────────── Body, brain and report ─────────────────────────
HABITS = [
    ("sun", "☀️ 15+ minutes of sunlight"),
    ("meal", "🥗 A proper, balanced meal"),
    ("laugh", "😂 Laughed or enjoyed something"),
    ("breathe", "🫁 Did slow breathing"),
    ("gratitude", "🙏 Noted something I'm grateful for"),
    ("task", "✅ Finished one small task"),
]
PROFILE_KEYS = ["p_name", "p_age", "p_sleep", "p_water", "p_exercise", "p_caffeine",
                "p_social", "p_pulse"] + [f"h_{k}" for k, _ in HABITS]

CHEMS = {
    "cortisol": dict(label="Cortisol", icon="🔥", color="#ff9f45",
        role="The stress hormone made by your adrenal glands. It peaks soon after waking and falls "
             "through the day. When it stays high for long, sleep, mood, digestion and immunity suffer.",
        high="Slow breathing (in 4, out 6) for 5 minutes, a 10-minute walk, no caffeine after noon, "
             "a fixed bedtime, and writing worries down before sleep.",
        low="Low at night is normal. If you feel flat and exhausted all day for weeks, see a doctor."),
    "serotonin": dict(label="Serotonin", icon="😊", color="#2ef2d0",
        role="A chemical messenger that supports mood, appetite and sleep. Much of it is made in the gut.",
        high="Strong. Keep your sleep, meals and sunlight steady.",
        low="Morning sunlight, regular meals with protein and whole grains, a walk, steady sleep."),
    "dopamine": dict(label="Dopamine", icon="🎯", color="#7b5cff",
        role="The motivation and reward chemical. It rises when you make progress on something.",
        high="Strong. Avoid chasing constant novelty or endless scrolling.",
        low="Split work into tiny tasks and tick them off, exercise, music you enjoy, less scrolling."),
    "oxytocin": dict(label="Oxytocin", icon="🫂", color="#ff4d9d",
        role="The bonding chemical. It rises with warm contact, kindness and trust, and calms stress.",
        high="Strong. Keep nurturing your close relationships.",
        low="Spend time with someone you trust, call a friend, help someone, spend time with a pet."),
    "endorphins": dict(label="Endorphins", icon="💪", color="#ffd84d",
        role="Your natural pain and stress relievers. Exercise, laughter and music raise them.",
        high="Strong. Keep moving and laughing.",
        low="A brisk walk, dancing or sport, laughing with friends, music you love."),
}

BODY_CSS = """<style>
.gwrap{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:12px;margin-bottom:14px}
.gauge{text-align:center;background:var(--glass);border:1px solid var(--line);border-radius:20px;padding:14px 6px;
       transition:transform .25s,box-shadow .25s}
.gauge:hover{transform:perspective(600px) rotateX(8deg) rotateY(-8deg) translateY(-5px);box-shadow:0 14px 30px -14px var(--c)}
.gr{width:94px;height:94px;margin:0 auto 8px;border-radius:50%;display:grid;place-items:center;
    background:conic-gradient(var(--c) calc(var(--p)*1%),rgba(255,255,255,.12) 0);box-shadow:0 0 26px -8px var(--c)}
.gr div{width:70px;height:70px;border-radius:50%;background:#1b0f3d;display:grid;place-items:center}
.gr b{font:800 1.45rem Sora,sans-serif;color:#fff}
.gl{display:block;font-weight:700;color:#fff}
.gs{display:block;font-size:.82rem;color:var(--s)}
</style>"""

PULSE_TOOL = """
<style>
body{margin:0;font-family:sans-serif;color:#fff;text-align:center}
button{font:700 15px sans-serif;border:0;border-radius:99px;padding:10px 22px;color:#fff;cursor:pointer;
 background:linear-gradient(90deg,#7b5cff,#ff4d9d)}button:disabled{opacity:.5}
#pad{width:104px;height:104px;border-radius:50%;margin:12px auto;font-size:46px;display:grid;place-items:center;
 background:rgba(255,77,157,.25);border:2px solid #ff4d9d;cursor:pointer;user-select:none}
#pad.p{animation:b .25s}@keyframes b{50%{transform:scale(1.2);background:#ff4d9d}}
#o{min-height:2.6em;color:#d6ccff;font-size:14px}
</style>
<button id="go">Start 30-second count</button>
<div id="pad" role="button" aria-label="Tap on each heartbeat">❤️</div>
<div id="o">Place two fingers on your wrist. Press start, then tap the heart on every beat.</div>
<script>
let n=0,t=0,run=false,iv;const pad=document.getElementById('pad'),o=document.getElementById('o'),go=document.getElementById('go');
go.onclick=()=>{n=0;t=30;run=true;go.disabled=true;o.textContent='0 beats · 30 s left';
 iv=setInterval(()=>{t--;o.textContent=n+' beats · '+t+' s left';
  if(t<=0){clearInterval(iv);run=false;go.disabled=false;
   o.textContent='Done: '+n+' beats in 30 s, about '+n*2+' per minute. Type '+n+' in the box below.'}},1000)};
pad.onclick=()=>{if(run){n++;o.textContent=n+' beats · '+t+' s left';pad.classList.remove('p');void pad.offsetWidth;pad.classList.add('p')}};
</script>
"""


def body_inputs():
    g = st.session_state.get
    return {
        "name": (g("p_name") or "").strip(), "age": g("p_age"),
        "sleep": g("p_sleep", 7.0), "water": g("p_water", 6), "exercise": g("p_exercise", 0),
        "caffeine": g("p_caffeine", 1), "social": g("p_social", 2), "pulse": g("p_pulse"),
        "habits": [k for k, _ in HABITS if g(f"h_{k}", False)],
    }


def level_of(key, v):
    if key == "cortisol":
        return ("Low", "#2ef2d0") if v <= 35 else ("Moderate", "#ffd84d") if v <= 65 else ("High", "#ff5d73")
    return ("Low", "#ff9f45") if v < 35 else ("Balanced", "#2ef2d0") if v <= 65 else ("Strong", "#2ef2d0")


def estimate_body(b, latest):
    """Rule-based estimates from self-reported inputs. Not laboratory measurements."""
    m, s, a, e = ((latest[k] for k in ("mood", "stress", "anxiety", "energy")) if latest else (50,) * 4)
    sleep_q = clamp(100 - abs(b["sleep"] - 8) * 18)
    ex = min(b["exercise"], 45) / 45 * 100
    social = b["social"] * 20
    on = lambda k: 100 if k in b["habits"] else 30
    cort = (15 + 0.40 * s + 0.20 * a + 0.25 * (100 - sleep_q) + 4 * max(b["caffeine"] - 2, 0)
            - 0.10 * ex - (6 if "breathe" in b["habits"] else 0))
    c = {
        "cortisol": clamp(cort),
        "serotonin": clamp(0.45 * m + 0.20 * sleep_q + 0.10 * ex + 0.10 * on("sun") + 0.15 * on("meal")),
        "dopamine": clamp(10 + 0.40 * e + 0.20 * m + 0.20 * ex + 0.10 * on("task")),
        "oxytocin": clamp(0.55 * social + 0.20 * m + 0.25 * on("gratitude")),
        "endorphins": clamp(0.50 * ex + 0.25 * m + 0.25 * on("laugh")),
    }
    bpm = int(b["pulse"] * 2) if b["pulse"] else 0
    pulse_stress = clamp((bpm - 65) * 2.5) if bpm else c["cortisol"]
    bsi = clamp(0.6 * c["cortisol"] + 0.2 * (100 - sleep_q) + 0.2 * pulse_stress)
    if not bpm:
        pnote = "Not measured."
    elif bpm < 60:
        pnote = f"{bpm} per minute: slow (common in fit people)."
    elif bpm <= 100:
        pnote = f"{bpm} per minute: within the usual resting range."
    else:
        pnote = f"{bpm} per minute: fast. Rest and count again; see a doctor if it stays high."
    return {"c": c, "bsi": bsi, "sleep_q": sleep_q, "bpm": bpm, "pulse_note": pnote,
            "has_chat": bool(latest)}


def rhythm(h):
    if h <= 8:
        return 12 + 88 * math.exp(-((8 - h) / 2.6) ** 2)
    return 12 + 88 * math.exp(-(h - 8) / 5.5)


def rhythm_chart(cort):
    scale = 0.55 + 0.9 * cort / 100
    rows = []
    for i in range(49):
        h = i / 2
        rows.append({"hour": h, "level": rhythm(h), "line": "Typical day"})
        rows.append({"hour": h, "level": min(100, rhythm(h) * scale), "line": "You (estimated)"})
    now = datetime.now()
    hh = now.hour + now.minute / 60
    dot = pd.DataFrame({"hour": [hh], "level": [min(100, rhythm(hh) * scale)], "label": ["Now"]})
    lines = alt.Chart(pd.DataFrame(rows)).mark_line(strokeWidth=3, interpolate="monotone").encode(
        x=alt.X("hour:Q", title="Hour of day (0 = midnight)", scale=alt.Scale(domain=[0, 24]),
                axis=alt.Axis(values=[0, 3, 6, 9, 12, 15, 18, 21, 24])),
        y=alt.Y("level:Q", title="Relative cortisol", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("line:N", legend=alt.Legend(title=None, orient="bottom"),
                        scale=alt.Scale(domain=["Typical day", "You (estimated)"],
                                        range=["#b39bff", "#ff9f45"])))
    point = alt.Chart(dot).mark_point(size=280, filled=True, color="#2ef2d0", opacity=1).encode(x="hour:Q", y="level:Q")
    label = alt.Chart(dot).mark_text(dy=-18, color="#2ef2d0", fontWeight="bold").encode(
        x="hour:Q", y="level:Q", text="label:N")
    return ((lines + point + label).properties(height=300)
            .configure_axis(labelColor="#d6ccff", titleColor="#d6ccff", gridColor="#ffffff22", domainColor="#ffffff44")
            .configure_legend(labelColor="#d6ccff").configure_view(strokeWidth=0))


def gauges_html(est):
    out = []
    for key, meta in CHEMS.items():
        v = est["c"][key]
        status, col = level_of(key, v)
        out.append(f'<div class="gauge" style="--c:{meta["color"]};--p:{v};--s:{col}"><div class="gr"><div>'
                   f'<b>{v}</b></div></div><span class="gl">{meta["icon"]} {meta["label"]}</span>'
                   f'<span class="gs">{status}</span></div>')
    v = est["bsi"]
    col = "#2ef2d0" if v <= 35 else "#ffd84d" if v <= 65 else "#ff5d73"
    out.append(f'<div class="gauge" style="--c:{col};--p:{v};--s:{col}"><div class="gr"><div><b>{v}</b></div></div>'
               f'<span class="gl">🧬 Body stress</span><span class="gs">index / 100</span></div>')
    return '<div class="gwrap">' + "".join(out) + "</div>"


def build_report_data():
    ss = st.session_state
    b = body_inputs()
    an = list(ss.analysis)
    latest, first = (an[-1], an[0]) if an else (None, None)
    users = [m["content"] for m in ss.messages if m["role"] == "user"]
    sugg = []
    for x in an:
        for t in x["suggestions"]:
            if t not in sugg:
                sugg.append(t)
    risks = [x["risk"] for x in an]
    risk = "high" if ss.crisis or "high" in risks else "moderate" if "moderate" in risks else "low"
    return {
        "generated": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "name": b["name"] or "Anonymous", "age": b["age"], "language": ss.get("lang", "Auto detect"),
        "messages": len(users), "timeline": an, "latest": latest, "first": first,
        "wellness": wellness_score(latest) if latest else None,
        "first_wellness": wellness_score(first) if first else None,
        "avg": {k: round(sum(x[k] for x in an) / len(an)) for k, *_ in SCORES} if an else {},
        "peak_stress": max(x["stress"] for x in an) if an else None,
        "risk": risk, "tests": ss.tests, "body": b, "est": estimate_body(b, latest),
        "said": [u[:220] for u in users[-8:]], "suggestions": sugg[:8], "checkup": ss.get("checkup_result"),
    }


NARRATIVE_KEYS = ["overview", "emotional", "body", "lifestyle", "patterns", "strengths",
                  "concerns", "plan_short", "plan_long", "seek_help"]


def basic_narrative(d):
    L, est, b, c = d["latest"], d["est"], d["body"], d["est"]["c"]
    n = {}
    if L:
        w = d["wellness"]
        band = "good" if w >= 65 else "mixed" if w >= 45 else "low"
        n["overview"] = (f"In {d['messages']} message(s) you came across as \"{L['state']}\". Your overall wellness "
                         f"estimate is {w}/100 ({band}): mood {L['mood']}, stress {L['stress']}, "
                         f"anxiety {L['anxiety']} and energy {L['energy']}, each out of 100.")
        if len(d["timeline"]) > 1:
            diff = w - d["first_wellness"]
            way = "improved" if diff >= 5 else "dipped" if diff <= -5 else "stayed steady"
            n["emotional"] = (f"Your wellness {way} during the session ({d['first_wellness']} to {w}). "
                              f"Stress peaked at {d['peak_stress']}/100.")
        else:
            n["emotional"] = "Only one reading is available, so no trend yet. Share a little more to see how things move."
    else:
        n["overview"] = "You have not chatted yet, so this report uses only the body and habit details you entered."
        n["emotional"] = "Talk to MindWell to add your emotional state and trends to this report."
    if d.get("checkup"):
        cu = d["checkup"]
        n["overview"] += (f" Your 5-question check-up scored {cu['score']} out of {cu['max']} "
                          f"({cu['level'].lower()}); lower is better.")
    if d["risk"] == "high":
        n["emotional"] += " Some words you used suggested serious distress, so please read the last section carefully."
    lvl = level_of("cortisol", c["cortisol"])[0].lower()
    n["body"] = (f"Your estimated cortisol (stress hormone) is {c['cortisol']}/100 ({lvl}) and your Body Stress "
                 f"Index is {est['bsi']}/100. Pulse: {est['pulse_note']} These are estimates from your answers, "
                 "not laboratory results.")
    n["lifestyle"] = (f"Sleep {b['sleep']} h, water {b['water']} glasses, exercise {b['exercise']} min, "
                      f"{b['caffeine']} cup(s) of tea or coffee, connection score {b['social']}/5, "
                      f"{len(b['habits'])} of {len(HABITS)} healthy habits ticked today.")
    pat, strong, conc, short = [], [], [], []
    if L and L["stress"] >= 65 and b["sleep"] < 6.5:
        pat.append("High stress together with short sleep tends to feed each other: poor sleep raises cortisol and stress disturbs sleep.")
    if L and L["anxiety"] >= 65 and b["caffeine"] > 2:
        pat.append("High anxiety with several cups of caffeine: caffeine can make anxious feelings and a racing pulse stronger.")
    if b["exercise"] == 0 and L and L["energy"] < 45:
        pat.append("Low energy with no exercise today. Gentle movement often lifts energy more than rest does.")
    if not pat:
        pat.append("No strong pattern stands out yet. More check-ins over several days will make patterns clearer.")
    if L and L["mood"] >= 60:
        strong.append("Your mood is in a healthy range right now.")
    if 7 <= b["sleep"] <= 9:
        strong.append("Your sleep is in the recommended 7 to 9 hour range.")
    if b["exercise"] >= 30:
        strong.append("You were physically active for 30 minutes or more.")
    if len(b["habits"]) >= 3:
        strong.append(f"You completed {len(b['habits'])} healthy habits today.")
    if b["social"] >= 3:
        strong.append("You had good time with people, which protects mental health.")
    if not strong:
        strong.append("You took the step of checking in on yourself, which is a real strength.")
    if c["cortisol"] > 65:
        conc.append("Estimated cortisol is high."); short.append(CHEMS["cortisol"]["high"])
    if b["sleep"] < 6:
        conc.append(f"Sleep of {b['sleep']} h is below what most adults need."); short.append("Aim for a fixed bedtime and wake time, and keep screens away for 30 minutes before bed.")
    if b["caffeine"] > 3:
        conc.append("Caffeine intake is high."); short.append("Keep tea or coffee to 2 cups and none after noon.")
    if b["water"] < 5:
        conc.append("Water intake looks low."); short.append("Keep a bottle nearby and aim for 6 to 8 glasses.")
    if b["exercise"] == 0:
        conc.append("No exercise today."); short.append("Start with a 10-minute walk.")
    if est["bpm"] > 100:
        conc.append("Resting pulse looks fast.")
    for name, r in d["tests"].items():
        if r["score"] >= 10:
            conc.append(f"{name} score of {r['score']} ({r['level']}) is worth discussing with a professional.")
    if L and L["stress"] >= 65:
        conc.append("Stress is high in the chat."); short.append("Try the Calm corner breathing for 5 minutes.")
    if not conc:
        conc.append("Nothing worrying stands out in what you shared.")
    for t in d["suggestions"][:3]:
        short.append(t)
    if not short:
        short.append("Keep your routine steady: sleep, water, movement and time with people.")
    n.update(patterns=pat, strengths=strong, concerns=conc, plan_short=list(dict.fromkeys(short))[:6],
             plan_long=["Do a short check-in daily so trends become visible.",
                        "Keep a regular sleep schedule and 150 minutes of movement per week.",
                        "Build a small circle of people you can talk to openly.",
                        "Repeat the PHQ-9 and GAD-7 every 2 to 4 weeks and note changes."])
    severe = any(r["score"] >= 15 for r in d["tests"].values())
    if d["risk"] == "high" or severe:
        n["seek_help"] = ("Please speak to a mental-health professional or doctor soon. If you feel unsafe or have "
                          "thoughts of harming yourself, call Tele-MANAS 14416 or emergency 112 now and tell someone you trust.")
    else:
        n["seek_help"] = ("Consider seeing a professional if low mood or worry lasts more than two weeks, affects "
                          "study, work or relationships, or if sleep and appetite change a lot. Tele-MANAS 14416 is free, 24x7.")
    return n


def ai_narrative(d):
    key = get_secret("GEMINI_API_KEY")
    if genai is None:
        raise RuntimeError("The google-genai package is not installed.")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set on the server.")
    facts = {k: d[k] for k in ("age", "messages", "wellness", "first_wellness", "avg", "peak_stress", "risk",
                              "said", "suggestions")}
    facts["latest"] = d["latest"]
    facts["five_question_checkup"] = d["checkup"]
    facts["tests"] = {k: {"score": v["score"], "level": v["level"]} for k, v in d["tests"].items()}
    facts["body_inputs"] = d["body"]
    facts["estimated_body"] = {"chemicals_0_100": d["est"]["c"], "body_stress_index": d["est"]["bsi"],
                               "pulse": d["est"]["pulse_note"]}
    system = ("You write the analysis section of a personal wellness report. You are not a doctor: never diagnose "
              "or prescribe. Body chemistry values are rule-based estimates, not lab results; say so once. Be warm, "
              "specific to the data and practical. Write in English. Return only JSON with keys: overview, emotional, "
              "body, lifestyle, seek_help (each 2-4 sentences, string) and patterns, strengths, concerns, plan_short, "
              "plan_long (each a list of 2-5 short strings).")
    last = None
    for model, level in (("gemini-3.8-flash", "low"), ("gemini-3.5-flash-lite", "minimal")):
        try:
            cfg = types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                              thinking_config=types.ThinkingConfig(thinking_level=level))
            r = get_client(key, 60000).models.generate_content(
                model=model, contents="Report data:\n" + json.dumps(facts, ensure_ascii=False, default=str), config=cfg)
            data = json.loads(r.text)
            if not isinstance(data, dict):
                raise ValueError("bad shape")
            out = basic_narrative(d)
            for k in NARRATIVE_KEYS:
                v = data.get(k)
                if isinstance(out[k], list) and isinstance(v, list) and v:
                    out[k] = [str(x) for x in v][:6]
                elif isinstance(out[k], str) and isinstance(v, str) and v.strip():
                    out[k] = v.strip()
            return out
        except Exception as err:
            last = err
            print(model, "report failed:", err)
    raise RuntimeError(f"AI request failed: {last}")


def _band(v, inverse=False):
    v = 100 - v if inverse else v
    return "#14a38b" if v >= 60 else "#d99a00" if v >= 40 else "#e0485e"


def report_html(d, n):
    e = html.escape
    bar = lambda v, c: f'<div class="b"><i style="width:{v}%;background:{c}"></i></div>'
    ul = lambda items: "<ul>" + "".join(f"<li>{e(str(i))}</li>" for i in items) + "</ul>"
    est, b, c = d["est"], d["body"], d["est"]["c"]
    parts = [f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MindWell report</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f1ff;color:#231b45;font:15px/1.55 'Segoe UI',Arial,sans-serif;
-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.w{{max-width:860px;margin:auto;padding:18px}}
.top{{background:linear-gradient(120deg,#7b5cff,#ff4d9d 60%,#ff9f45);color:#fff;border-radius:20px;padding:26px}}
.top h1{{margin:0;font-size:2rem}}.top p{{margin:4px 0 0;opacity:.95}}
h2{{margin:26px 0 8px;font-size:1.2rem;color:#4b2fd0;border-bottom:2px solid #e3dcff;padding-bottom:4px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;font-size:.9rem}}
th{{background:#ece7ff;text-align:left}}th,td{{padding:7px 10px;border-bottom:1px solid #eee9fb;vertical-align:top}}
.b{{height:9px;border-radius:9px;background:#e7e2f7;min-width:90px;overflow:hidden}}.b i{{display:block;height:100%;border-radius:9px}}
.k{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}}
.k div{{background:#fff;border-radius:14px;padding:12px;border-top:4px solid var(--c)}}
.k b{{display:block;font-size:1.7rem;color:var(--c)}}.k span{{font-size:.8rem;color:#6b6491}}
p{{margin:6px 0}}.note{{background:#fff7e0;border-left:4px solid #d99a00;padding:8px 12px;border-radius:8px;font-size:.85rem}}
.help{{background:#ffe9ed;border-left:4px solid #e0485e;padding:10px 14px;border-radius:8px}}
blockquote{{margin:6px 0;padding:6px 12px;background:#fff;border-left:4px solid #7b5cff;border-radius:6px}}
@media print{{body{{background:#fff}}h2{{break-after:avoid}}table,.k div{{break-inside:avoid}}}}
</style></head><body><div class="w">
<div class="top"><h1>MindWell personal report</h1><p><b>{e(d['name'])}</b>{(', age ' + str(d['age'])) if d['age'] else ''}
 &nbsp;|&nbsp; {e(d['generated'])} &nbsp;|&nbsp; {d['messages']} message(s)</p></div>
<p class="note">Made by an AI wellness companion from what you shared. Scores and body-chemistry values are estimates,
not a diagnosis or a laboratory result.</p>"""]
    w = d["wellness"]
    kp = [("Wellness", f"{w}/100" if w is not None else "n/a", _band(w) if w is not None else "#999"),
          ("State", d["latest"]["state"] if d["latest"] else "n/a", "#7b5cff"),
          ("Body stress index", f"{est['bsi']}/100", _band(est["bsi"], True)),
          ("Safety check", {"low": "No alerts", "moderate": "Watch", "high": "Needs support"}[d["risk"]],
           {"low": "#14a38b", "moderate": "#d99a00", "high": "#e0485e"}[d["risk"]])]
    parts.append('<h2>Summary</h2><div class="k">' + "".join(
        f'<div style="--c:{col}"><span>{e(t)}</span><b style="font-size:1.25rem">{e(str(v))}</b></div>' for t, v, col in kp) + "</div>")
    parts.append(f"<p>{e(n['overview'])}</p>")
    parts.append("<h2>1. Emotional scores</h2>")
    if d["latest"]:
        rows = ""
        for k, label, col, good_high in SCORES:
            lat, avg = d["latest"][k], d["avg"][k]
            ch = lat - d["first"][k]
            rows += (f"<tr><td>{e(label)}</td><td>{lat}</td><td>{avg}</td><td>{ch:+d}</td>"
                     f"<td>{bar(lat, col)}</td></tr>")
        parts.append("<table><tr><th>Measure</th><th>Latest</th><th>Average</th><th>Change since start</th>"
                     f"<th>Level</th></tr>{rows}</table>")
        parts.append(f"<p>{e(n['emotional'])}</p>")
        trows = "".join(
            f"<tr><td>{e(x['time'])}</td><td>{e(x['state'])}</td><td>{x['mood']}</td><td>{x['stress']}</td>"
            f"<td>{x['anxiety']}</td><td>{x['energy']}</td><td>{e(x['risk'])}</td></tr>" for x in d["timeline"])
        parts.append("<h2>2. Session timeline</h2><table><tr><th>Time</th><th>State</th><th>Mood</th><th>Stress</th>"
                     f"<th>Anxiety</th><th>Energy</th><th>Risk</th></tr>{trows}</table>")
    else:
        parts.append("<p>No chat data yet.</p>")
    parts.append("<h2>3. Screening tests</h2>")
    if d["tests"]:
        for name, r in d["tests"].items():
            qs = PHQ9 if name == "PHQ-9" else GAD7
            top = len(qs) * 3
            parts.append(f"<p><b>{e(name)}: {r['score']}/{top} ({e(r['level'])})</b></p>")
            ans = r.get("answers")
            if ans:
                parts.append("<table><tr><th>Question</th><th>Answer</th></tr>" + "".join(
                    f"<tr><td>{e(q)}</td><td>{e(FREQUENCY[a])}</td></tr>" for q, a in zip(qs, ans)) + "</table>")
    else:
        parts.append("<p>No test taken yet. Open the Self-tests tab to take PHQ-9 and GAD-7.</p>")
    parts.append("<h2>4. Body and brain chemistry (estimated)</h2>")
    rows = ""
    for key, meta in CHEMS.items():
        st_, col = level_of(key, c[key])
        rows += (f"<tr><td><b>{meta['icon']} {meta['label']}</b></td><td>{c[key]}</td><td>{st_}</td>"
                 f"<td>{bar(c[key], meta['color'])}</td><td>{e(meta['role'])}<br><i>What helps: "
                 f"{e(meta['high'] if key == 'cortisol' and c[key] > 65 else meta['low'] if c[key] < 35 else meta['high'])}</i></td></tr>")
    parts.append("<table><tr><th>Chemical</th><th>Value</th><th>Level</th><th></th><th>Role and advice</th></tr>"
                 f"{rows}</table><p>{e(n['body'])}</p>")
    hab = "".join(f"<li>{'✔' if k in b['habits'] else '✘'} {e(lab)}</li>" for k, lab in HABITS)
    parts.append("<h2>5. Daily habits and body signals</h2><table>"
                 f"<tr><th>Sleep</th><td>{b['sleep']} hours (quality score {est['sleep_q']}/100)</td></tr>"
                 f"<tr><th>Water</th><td>{b['water']} glasses</td></tr>"
                 f"<tr><th>Exercise</th><td>{b['exercise']} minutes</td></tr>"
                 f"<tr><th>Tea or coffee</th><td>{b['caffeine']} cup(s)</td></tr>"
                 f"<tr><th>Time with people</th><td>{b['social']} / 5</td></tr>"
                 f"<tr><th>Pulse</th><td>{e(est['pulse_note'])}</td></tr></table>"
                 f"<ul style='list-style:none;padding-left:4px'>{hab}</ul><p>{e(n['lifestyle'])}</p>")
    cu = d.get("checkup")
    if cu:
        qa = "".join(f"<tr><td>{e(x['q'])}</td><td>{e(x['a'])}</td></tr>" for x in cu["qa"])
        parts.append(f"<h2>Your 5-question check-up</h2><p><b>{cu['score']}/{cu['max']}: {e(cu['level'])}</b> "
                     f"(0 is best, {cu['max']} is most strain)</p><table><tr><th>Question</th><th>Your answer</th></tr>{qa}</table>")
    parts.append("<h2>6. What you shared</h2>")
    parts.append("".join(f"<blockquote>{e(s)}</blockquote>" for s in d["said"]) or "<p>No messages yet.</p>")
    parts.append("<h2>7. Detailed analysis</h2><p><b>Patterns noticed</b></p>" + ul(n["patterns"]) +
                 "<p><b>Strengths</b></p>" + ul(n["strengths"]) + "<p><b>Areas to watch</b></p>" + ul(n["concerns"]))
    parts.append("<h2>8. Your plan</h2><p><b>This week</b></p>" + ul(n["plan_short"]) +
                 "<p><b>Next few months</b></p>" + ul(n["plan_long"]))
    parts.append(f'<h2>9. When to seek help</h2><div class="help"><p>{e(n["seek_help"])}</p>'
                 "<p><b>Tele-MANAS 14416</b> (free, 24x7) &nbsp;|&nbsp; <b>Emergency 112</b></p></div>"
                 "<p class='note'>MindWell is an AI, not a licensed psychologist. This report does not replace "
                 "professional care.</p></div></body></html>")
    return "".join(parts)


def report_pdf(d, n):
    from io import BytesIO
    from reportlab.graphics.shapes import Drawing, PolyLine, Rect
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    def T(s):  # built-in PDF fonts are Latin only
        s = str(s).encode("latin-1", "ignore").decode("latin-1").strip()
        return html.escape(s) if s else "[text in another language: see the HTML report]"

    base = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=base["BodyText"], fontSize=9.5, leading=13.5, textColor=colors.HexColor("#231b45"))
    small = ParagraphStyle("s", parent=body, fontSize=8.5, leading=11)
    h2 = ParagraphStyle("h", parent=base["Heading2"], fontSize=13, textColor=colors.HexColor("#4b2fd0"), spaceBefore=12, spaceAfter=4)
    P = lambda t, s=body: Paragraph(T(t), s)
    bullets = lambda items: [Paragraph("&bull; " + T(i), body) for i in items]
    violet, soft = colors.HexColor("#7b5cff"), colors.HexColor("#ece7ff")

    def pbar(v, col, w=110):
        dr = Drawing(w, 9)
        dr.add(Rect(0, 0, w, 9, fillColor=colors.HexColor("#e5e1f5"), strokeColor=None, rx=4, ry=4))
        dr.add(Rect(0, 0, max(1, w * v / 100), 9, fillColor=colors.HexColor(col), strokeColor=None, rx=4, ry=4))
        return dr

    def table(rows, widths, head=True):
        t = Table(rows, colWidths=widths, repeatRows=1 if head else 0)
        style = [("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#d9d2f3")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                 ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
        if head:
            style += [("BACKGROUND", (0, 0), (-1, 0), soft), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        t.setStyle(TableStyle(style))
        return t

    est, b, c = d["est"], d["body"], d["est"]["c"]
    story = []
    who = T(d["name"]) + (f", age {d['age']}" if d["age"] else "")
    head = Table([[Paragraph(f'<font color="white" size="20"><b>MindWell personal report</b></font><br/>'
                             f'<font color="white" size="10">{who} | {d["generated"]} | {d["messages"]} message(s)</font>', body)]],
                 colWidths=[180 * mm])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), violet), ("LEFTPADDING", (0, 0), (-1, -1), 14),
                              ("TOPPADDING", (0, 0), (-1, -1), 14), ("BOTTOMPADDING", (0, 0), (-1, -1), 14)]))
    story += [head, Spacer(1, 6), P("Made by an AI wellness companion from what you shared. Scores and body-chemistry "
                                    "values are estimates, not a diagnosis or a laboratory result.", small)]
    w = d["wellness"]
    kp = [["Wellness", "State", "Body stress index", "Safety check"],
          [f"{w}/100" if w is not None else "n/a", P(d["latest"]["state"] if d["latest"] else "n/a"), f"{est['bsi']}/100",
           {"low": "No alerts", "moderate": "Watch", "high": "Needs support"}[d["risk"]]]]
    story += [Paragraph("Summary", h2), table(kp, [40 * mm] * 4), Spacer(1, 4), P(n["overview"])]
    story.append(Paragraph("1. Emotional scores", h2))
    if d["latest"]:
        rows = [["Measure", "Latest", "Average", "Change", "Level"]]
        for k, label, col, _ in SCORES:
            rows.append([T(label.split(" ", 1)[1]), d["latest"][k], d["avg"][k], f"{d['latest'][k] - d['first'][k]:+d}", pbar(d["latest"][k], col)])
        story += [table(rows, [38 * mm, 22 * mm, 22 * mm, 22 * mm, 60 * mm]), Spacer(1, 4), P(n["emotional"])]
        vals = [wellness_score(x) for x in d["timeline"]]
        if len(vals) > 1:
            dr = Drawing(480, 100)
            dr.add(Rect(0, 0, 480, 100, fillColor=colors.HexColor("#f5f2ff"), strokeColor=None))
            pts = []
            for i, v in enumerate(vals):
                pts += [20 + 440 * i / (len(vals) - 1), 10 + 80 * v / 100]
            dr.add(PolyLine(pts, strokeColor=violet, strokeWidth=2.5))
            story += [Spacer(1, 4), P("Wellness through the session (0 to 100)", small), dr]
        rows = [["Time", "State", "Mood", "Stress", "Anxiety", "Energy", "Risk"]] + [
            [x["time"], P(x["state"], small), x["mood"], x["stress"], x["anxiety"], x["energy"], x["risk"]] for x in d["timeline"]]
        story += [Paragraph("2. Session timeline", h2), table(rows, [22 * mm, 56 * mm, 20 * mm, 20 * mm, 20 * mm, 20 * mm, 22 * mm])]
    else:
        story.append(P("No chat data yet."))
    story.append(Paragraph("3. Screening tests", h2))
    if d["tests"]:
        for name, r in d["tests"].items():
            qs = PHQ9 if name == "PHQ-9" else GAD7
            story.append(P(f"{name}: {r['score']}/{len(qs) * 3} ({r['level']})"))
            if r.get("answers"):
                rows = [["Question", "Answer"]] + [[P(q, small), FREQUENCY[a]] for q, a in zip(qs, r["answers"])]
                story += [table(rows, [125 * mm, 50 * mm]), Spacer(1, 4)]
    else:
        story.append(P("No test taken yet."))
    story.append(Paragraph("4. Body and brain chemistry (estimated)", h2))
    rows = [["Chemical", "Value", "Level", "", "Role"]]
    for key, meta in CHEMS.items():
        rows.append([meta["label"], c[key], level_of(key, c[key])[0], pbar(c[key], meta["color"], 60), P(meta["role"], small)])
    story += [table(rows, [26 * mm, 14 * mm, 20 * mm, 24 * mm, 91 * mm]), Spacer(1, 4), P(n["body"])]
    story.append(Paragraph("5. Daily habits and body signals", h2))
    rows = [["Sleep", f"{b['sleep']} h (quality {est['sleep_q']}/100)"], ["Water", f"{b['water']} glasses"],
            ["Exercise", f"{b['exercise']} min"], ["Tea or coffee", f"{b['caffeine']} cup(s)"],
            ["Time with people", f"{b['social']} / 5"], ["Pulse", P(est["pulse_note"], small)],
            ["Habits done", P(", ".join(T(lab.split(" ", 1)[1]) for k, lab in HABITS if k in b["habits"]) or "None", small)]]
    story += [table(rows, [40 * mm, 135 * mm], head=False), Spacer(1, 4), P(n["lifestyle"])]
    cu = d.get("checkup")
    if cu:
        story.append(Paragraph("Your 5-question check-up", h2))
        story.append(P(f"Score {cu['score']}/{cu['max']}: {cu['level']} (0 is best)"))
        story.append(table([["Question", "Your answer"]] + [[P(x["q"], small), P(x["a"], small)] for x in cu["qa"]],
                           [95 * mm, 80 * mm]))
    story.append(Paragraph("6. What you shared", h2))
    story += [P('"' + q + '"', small) if q.encode("latin-1", "ignore").strip()
              else P("[message in another language: see the HTML report]", small) for q in d["said"]] \
        or [P("No messages yet.")]
    story.append(Paragraph("7. Detailed analysis", h2))
    story += [Paragraph("<b>Patterns noticed</b>", body)] + bullets(n["patterns"]) + [Paragraph("<b>Strengths</b>", body)] + bullets(n["strengths"]) \
        + [Paragraph("<b>Areas to watch</b>", body)] + bullets(n["concerns"])
    story.append(Paragraph("8. Your plan", h2))
    story += [Paragraph("<b>This week</b>", body)] + bullets(n["plan_short"]) + [Paragraph("<b>Next few months</b>", body)] + bullets(n["plan_long"])
    story += [Paragraph("9. When to seek help", h2), P(n["seek_help"]),
              P("Tele-MANAS 14416 (free, 24x7) | Emergency 112"), Spacer(1, 6),
              P("MindWell is an AI, not a licensed psychologist. This report does not replace professional care.", small)]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#7a73a0"))
        canvas.drawString(15 * mm, 8 * mm, "MindWell report | AI estimates, not a diagnosis")
        canvas.drawRightString(195 * mm, 8 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm,
                      bottomMargin=16 * mm, title="MindWell report").build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


# ───────────────────────── Introduction page ─────────────────────────
INTRO_HERO = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@600;800&family=Manrope:wght@600&display=swap');
body{margin:0;overflow:hidden;font-family:Manrope,sans-serif;color:#fff}
#w{position:relative;height:580px;border-radius:32px;overflow:hidden;background:radial-gradient(circle at 70% 50%,#2a1260,#0d0722 70%)}
canvas{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:pan-y}
#t{position:absolute;left:6%;top:50%;transform:translateY(-50%);max-width:46%;pointer-events:none}
h1{font:800 clamp(2.6rem,8vw,6rem)/1 Sora,sans-serif;margin:0;letter-spacing:-.04em;filter:drop-shadow(0 6px 30px #000b)}
h1 span{display:inline-block;opacity:0;animation:in .8s cubic-bezier(.2,1.6,.4,1) forwards,shine 5s linear infinite;
 background:linear-gradient(90deg,#2ef2d0,#7b5cff,#ff4d9d,#ff9f45,#2ef2d0);background-size:600% 100%;
 -webkit-background-clip:text;background-clip:text;color:transparent}
@keyframes in{from{opacity:0;transform:translateY(60px) rotate(18deg) scale(.4)}to{opacity:1;transform:none}}
@keyframes shine{to{background-position:600% 0}}
h2{font:600 clamp(1.05rem,2.4vw,1.55rem)/1.3 Sora,sans-serif;margin:16px 0 0;text-shadow:0 2px 14px #000}
#y{height:1.8em;margin-top:12px;font-size:clamp(1rem,2.2vw,1.3rem);color:#2ef2d0;text-shadow:0 2px 12px #000}
#h8{position:absolute;right:18px;bottom:14px;font-size:.8rem;color:#d6ccff;opacity:.8;pointer-events:none}
@media(max-width:760px){#t{left:0;right:0;max-width:none;text-align:center;padding:0 16px}canvas{opacity:.55}}
@media (prefers-reduced-motion:reduce){h1 span{animation:none;opacity:1}}
</style>
<div id="w"><canvas id="c"></canvas><div id="t"><h1 id="h"></h1>
<h2>Your mind, mapped in 3D</h2><div id="y"></div></div><div id="h8">Drag to rotate</div></div>
<script>__SPHERE__
[..."MindWell"].forEach((l,i)=>{const e=document.createElement('span');e.textContent=l;
 e.style.animationDelay=(.15+i*.09)+'s,0s';e.style.backgroundPosition=(i*14)+'% 0';h.appendChild(e)});
const words=["How are you feeling?","आप कैसा महसूस कर रहे हैं?","तुम्हाला कसं वाटतंय?","நீங்கள் எப்படி உணர்கிறீர்கள்?","¿Cómo te sientes?"];
let n=0,k=0,d=1;(function type(){const a=[...words[n]];k+=d;y.textContent=a.slice(0,k).join('')+'▏';
 let wait=d>0?75:30;if(k>=a.length){d=-1;wait=1600}else if(k<=0){d=1;n=(n+1)%words.length}setTimeout(type,wait)})();
mind3d(c,{cols:["#2ef2d0","#7b5cff","#ff4d9d","#ff9f45"],names:["Listen","Understand","Score","Calm"],n:150,stars:120,cx:.7,k:.3,spin:.003});
</script>
""".replace("__SPHERE__", SPHERE_JS)

SERVICES = [
    ("😣", "Exam and work stress", "Spot pressure early, then use a short breathing round and a small-steps plan.", "Talk · Calm corner", "#7b5cff"),
    ("🌪️", "Anxiety and worry", "Name what you feel, check your GAD-7 score and settle your body.", "Self-tests · Calm corner", "#ff4d9d"),
    ("🌧️", "Low mood", "Track your mood, take the PHQ-9 and see what helps you lift.", "Scorecard · Self-tests", "#4da3ff"),
    ("🌙", "Sleep trouble", "Log your sleep and see how it moves stress and cortisol.", "Body & brain", "#14a38b"),
    ("🫂", "Loneliness", "Talk things through in your own language, any time of day.", "Talk · Learn", "#ff9f45"),
    ("🔋", "Burnout", "Check energy and habits, then get a plan for the week.", "Report · Body & brain", "#c04dff"),
]

SERVICES_3D = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@800&family=Manrope:wght@600&display=swap');
body{margin:0;overflow:hidden;font-family:Manrope,sans-serif;color:#fff}
#sc{height:470px;perspective:1300px;position:relative;cursor:grab;touch-action:pan-y;user-select:none}
#rg{position:absolute;left:50%;top:50%;width:0;height:0;transform-style:preserve-3d}
.cd{position:absolute;width:220px;height:280px;left:-110px;top:-140px;border-radius:26px;padding:20px;box-sizing:border-box;
 backface-visibility:hidden;-webkit-backface-visibility:hidden;border:1px solid rgba(255,255,255,.22);
 background:linear-gradient(155deg,var(--c),#1b0f3d 80%);display:flex;flex-direction:column;justify-content:flex-end;
 box-shadow:0 24px 50px -22px var(--c);opacity:.72;transition:opacity .4s}
.cd.on{opacity:1}
.cd i{font-style:normal;font-size:3.1rem;position:absolute;top:18px;left:20px}
.cd b{font:800 1.18rem/1.2 Sora,sans-serif}
.cd p{font-size:.88rem;margin:8px 0;line-height:1.4;color:#efeaff}
.cd em{font-style:normal;font-size:.78rem;color:#2ef2d0;font-weight:700}
#hint{position:absolute;bottom:8px;width:100%;text-align:center;font-size:.8rem;color:#d6ccff;opacity:.8}
</style>
<div id="sc"><div id="rg">__CARDS__</div><div id="hint">Drag to spin · hover to pause</div></div>
<script>
const cs=[...document.querySelectorAll('.cd')],n=cs.length,sc=document.getElementById('sc'),rg=document.getElementById('rg'),
still=matchMedia('(prefers-reduced-motion:reduce)').matches,Z=Math.round(110/Math.tan(Math.PI/n))+46;
let ang=0,drag=false,lx=0,hover=false,my=.5;
sc.onpointerdown=e=>{drag=true;lx=e.clientX;try{sc.setPointerCapture(e.pointerId)}catch(_){}};
sc.onpointermove=e=>{my=e.offsetY/sc.clientHeight;if(drag){ang+=(e.clientX-lx)*.45;lx=e.clientX}};
sc.onpointerup=sc.onpointercancel=()=>drag=false;sc.onmouseenter=()=>hover=true;sc.onmouseleave=()=>{hover=false;my=.5};
function frame(){if(!drag&&!hover&&!still)ang-=.16;const k=Math.min(1,sc.clientWidth/600),f=((-ang%360)+360)%360;
 rg.style.transform='scale('+k+') translateZ(-'+Z+'px) rotateX('+(-6+(.5-my)*10)+'deg) rotateY('+ang+'deg)';
 cs.forEach((c,i)=>{const dif=Math.abs(((f-i*360/n+540)%360)-180),on=dif<30;c.classList.toggle('on',on);
  c.style.transform='rotateY('+i*360/n+'deg) translateZ('+Z+'px)'+(on?' scale(1.07)':'')});
 requestAnimationFrame(frame)}
frame();
</script>
"""

FEATURES = [
    ("💬", "Talk it out", "Type or speak in your language. Get a warm reply and a read on your state.", "#7b5cff"),
    ("📊", "Scorecard", "Mood, stress, anxiety and energy, with a trend through your session.", "#ff4d9d"),
    ("🧬", "Body and brain", "Estimated cortisol, serotonin and more, plus a pulse check and your daily rhythm.", "#2ef2d0"),
    ("📝", "Self-tests", "PHQ-9 and GAD-7 screening questionnaires with instant scores.", "#ff9f45"),
    ("📄", "Detailed report", "A full analysis of you as a downloadable PDF.", "#4da3ff"),
    ("🫁", "Calm corner", "Guided box breathing and a grounding exercise.", "#14a38b"),
]

TILT = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@800&family=Manrope:wght@600&display=swap');
body{margin:0;font-family:Manrope,sans-serif;color:#fff;background:transparent}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:22px;perspective:1100px;padding:14px 14px 26px}
.t{position:relative;min-height:190px;border-radius:26px;padding:22px;box-sizing:border-box;transform-style:preserve-3d;
 transition:transform .18s ease-out,box-shadow .3s;background:linear-gradient(150deg,var(--c),#1b0f3d 82%);
 border:1px solid rgba(255,255,255,.22);box-shadow:0 18px 40px -26px var(--c)}
.t:hover{box-shadow:0 30px 60px -22px var(--c)}
.t i{display:block;font-style:normal;font-size:2.8rem;transform:translateZ(26px)}
.t b{display:block;font:800 1.2rem Sora,sans-serif;margin-top:8px;transform:translateZ(18px)}
.t p{font-size:.88rem;line-height:1.45;margin:8px 0 0;transform:translateZ(8px);color:#efeaff}
.g{position:absolute;inset:0;border-radius:26px;pointer-events:none;opacity:0;transition:opacity .25s;
 background:radial-gradient(circle at var(--gx,50%) var(--gy,0%),rgba(255,255,255,.4),transparent 55%)}
.t:hover .g{opacity:1}
@media(max-width:700px){.row{display:flex;overflow-x:auto;scroll-snap-type:x mandatory}.t{flex:0 0 78%;scroll-snap-align:center}}
</style>
<div class="row">__CARDS__</div>
<script>
document.querySelectorAll('.t').forEach(c=>{
 c.addEventListener('pointermove',e=>{const r=c.getBoundingClientRect(),px=(e.clientX-r.left)/r.width,py=(e.clientY-r.top)/r.height;
  c.style.transform='rotateY('+(px-.5)*24+'deg) rotateX('+(.5-py)*24+'deg) translateZ(18px)';
  c.style.setProperty('--gx',px*100+'%');c.style.setProperty('--gy',py*100+'%')});
 c.addEventListener('pointerleave',()=>c.style.transform='')});
</script>
"""

INTRO_BODY = """
<style>
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin:26px 0 8px}
.stat{background:var(--glass);border:1px solid var(--line);border-radius:20px;padding:16px;text-align:center}
.stat b{display:block;font:800 2rem 'Sora',sans-serif;color:#2ef2d0}
.stat span{color:#d6ccff;font-size:.9rem}
.marq{overflow:hidden;margin:22px 0;padding:14px 0;border-block:1px solid var(--line);white-space:nowrap}
.marq div{display:inline-block;animation:slide 26s linear infinite;font:600 1.3rem 'Sora',sans-serif;color:#fff}
@keyframes slide{to{transform:translateX(-50%)}}
.sec{font:800 clamp(1.6rem,4vw,2.4rem) 'Sora',sans-serif;text-align:center;margin:46px 0 6px;color:#fff}
.sub{text-align:center;color:#d6ccff;max-width:56ch;margin:0 auto 14px}
.path{max-width:680px;margin:auto;border-left:3px solid var(--violet);padding-left:26px}
.stop{position:relative;padding:12px 0;color:#fff}
.stop::before{content:"";position:absolute;left:-36px;top:20px;width:17px;height:17px;border-radius:50%;
 background:var(--c);box-shadow:0 0 18px var(--c);animation:pulse 2s ease-in-out infinite}
@keyframes pulse{50%{transform:scale(1.45)}}
.stop b{font:600 1.2rem 'Sora',sans-serif;display:block}
.reads{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:20px;perspective:1000px}
.read{background:var(--glass);border:1px solid var(--line);border-radius:22px;padding:20px;color:#fff;
 transition:transform .35s,box-shadow .35s;transform-style:preserve-3d}
.read:hover{transform:rotateX(6deg) rotateY(-8deg) translateY(-8px);box-shadow:-14px 24px 40px -22px var(--c)}
.read i{font-size:2.4rem;font-style:normal}
.read b{display:block;font:800 1.15rem 'Sora',sans-serif;margin:8px 0}
.read p{margin:0;color:#e5deff;font-size:.93rem;line-height:1.5}
details.faq{background:var(--glass);border:1px solid var(--line);border-radius:16px;padding:14px 18px;margin:10px auto;max-width:760px;color:#fff}
details.faq summary{cursor:pointer;font:600 1.05rem 'Sora',sans-serif;list-style:none}
details.faq summary::after{content:"+";float:right;font-size:1.4rem;color:#ff4d9d;transition:transform .25s}
details.faq[open] summary::after{transform:rotate(45deg)}
details.faq p{margin:10px 0 0;color:#e5deff;line-height:1.55}
.help{max-width:860px;margin:30px auto 0;background:linear-gradient(120deg,rgba(255,77,157,.25),rgba(123,92,255,.25));
 border:1px solid var(--line);border-radius:24px;padding:22px;text-align:center;color:#fff}
.help h3{margin:0 0 6px}.help .nums{display:flex;flex-wrap:wrap;gap:12px;justify-content:center;margin-top:12px}
.help .nums span{background:rgba(0,0,0,.28);border-radius:14px;padding:10px 16px}
.help b{color:#2ef2d0}
</style>
<div class="stats">__STATS__</div>
<div class="marq"><div>__WORDS____WORDS__</div></div>
"""

INTRO_REST = """
<div class="sec">Your journey</div>
<div class="path">__STEPS__</div>
<div class="sec">Small reads</div>
<p class="sub">Short, practical ideas. More are inside the Learn tab.</p>
<div class="reads">__READS__</div>
<div class="sec">Questions people ask</div>
__FAQ__
<div class="help"><h3>Need a person right now?</h3>
<p>MindWell is an AI companion and cannot replace a counsellor or doctor. These services are free and trained.</p>
<div class="nums"><span>Tele-MANAS <b>14416</b></span><span>KIRAN <b>1800-599-0019</b></span><span>Emergency <b>112</b></span></div></div>
"""

READS = [
    ("📚", "A 5-minute exam reset", "Write the three things that matter, set a 25-minute timer, breathe out slowly twice as long as you breathe in, then start with the easiest one.", "#7b5cff"),
    ("🌙", "Why sleep decides your mood", "Short sleep raises stress hormones and makes small problems feel big. A fixed wake-up time does more than any app.", "#14a38b"),
    ("🌪️", "Worry or anxiety?", "Worry is normal and passes. If it is daily, hard to stop and affects study or sleep for two weeks or more, talk to a professional.", "#ff4d9d"),
]
FAQ = [
    ("Is MindWell a doctor or therapist?", "No. It is an AI wellness companion. It cannot diagnose or treat. It can help you reflect, track and learn, and point you to real help."),
    ("Where does my data go?", "Your messages are sent to Google's Gemini API to create replies. MindWell itself keeps your session only while the page is open, and Clear session removes it."),
    ("Which languages can I use?", "__LANGS__ languages are in the menu, and you can type any other. Quality is best in major languages, and reports are written in English."),
    ("What are the body-chemistry numbers?", "Estimates built from how you feel and what you did today. They are not lab results. Real cortisol needs a saliva or blood test."),
    ("What if I am in danger?", "Call 112 or Tele-MANAS 14416 now, or tell someone near you. MindWell shows these numbers if it notices words that suggest you may be at risk."),
]

LEARN = [
    ("😣 Exam and work stress", "Stress is your body's alarm. A little sharpens focus, but too much for too long hurts memory and sleep.",
     ["Work in 25-minute blocks with 5-minute breaks.", "Write your top three tasks and do the easiest first.",
      "Breathe in for 4 and out for 6, five times.", "Sleep before an exam beats a late night of cramming.",
      "Tell a teacher or manager if the workload is too much."],
     "You cannot sleep for weeks, have panic attacks, or feel hopeless."),
    ("🌪️ Anxiety and worry", "Feeling anxious now and then is normal. It becomes a problem when it is frequent, out of proportion and disrupts your life.",
     ["Ground yourself: 5 things you see, 4 touch, 3 hear, 2 smell, 1 taste.", "Make your exhale longer than your inhale.",
      "Cut back on caffeine, especially after noon.", "Ask: what is one thing I can do about this today?"],
     "Anxiety is on most days for two weeks or more, or your GAD-7 score is 10 or higher."),
    ("🌧️ Low mood", "Sadness is part of life. Low mood that lasts and drains interest or energy needs attention.",
     ["Plan one small activity you used to enjoy.", "Get daylight and a short walk.", "Reach out to one person, even by message.",
      "Keep a regular sleep and meal routine."],
     "Low mood or loss of interest lasts two weeks or more, or you have any thought of harming yourself. In that case, call 14416 or 112 right away."),
    ("🌙 Sleep", "Most adults need 7 to 9 hours. Poor sleep raises stress hormones and lowers mood the next day.",
     ["Keep the same wake-up time every day.", "Stop screens 30 minutes before bed.", "Keep the room dark and cool.",
      "If awake for 20 minutes, get up and do something calm, then return to bed."],
     "Sleep trouble happens three nights a week or more for three months. Talk to a doctor."),
    ("🫂 Loneliness", "Feeling alone is common, especially after a move or a change of routine. It eases with small, regular contact.",
     ["Send one message a day to someone.", "Join a club, class or volunteer group.", "Talk in your own language, here or with friends.",
      "Be kind to yourself about how long it takes."],
     "You feel cut off from everyone and it affects eating, sleep or safety."),
    ("🤝 Supporting a friend", "You do not need the right words. Being present matters most.",
     ["Listen without rushing to fix.", "Ask directly if you are worried about suicide. Asking does not plant the idea.",
      "Stay with them and help them reach 14416 or 112.", "Look after yourself too."],
     "A friend talks about wanting to die or hurting themselves. Act now: stay with them and call 112."),
]
HELPLINES = [
    ("Tele-MANAS", "14416 or 1-800-891-4416", "24x7, free, many languages"),
    ("KIRAN (Govt. of India)", "1800-599-0019", "24x7, free, 13 languages (from its 2020 launch notice)"),
    ("iCall (TISS)", "9152987821", "Mon to Sat, 8 am to 9 pm. Check that phone counselling is open."),
    ("Emergency", "112", "Police, fire, ambulance"),
]


def go(page):
    st.session_state.page = page


JARVIS = r"""
<style>
*{box-sizing:border-box}html,body{margin:0;background:transparent;font-family:'Segoe UI',system-ui,sans-serif;color:#eafffb}
.box{position:relative;overflow:hidden;border-radius:24px;padding:18px;text-align:center;
 background:radial-gradient(circle at 50% 0%,rgba(46,242,208,.16),transparent 60%),#0a0620;
 border:1px solid rgba(46,242,208,.35);box-shadow:0 0 40px rgba(46,242,208,.12) inset}
canvas{display:block;margin:0 auto;width:min(100%,300px);height:200px}
h3{margin:2px 0 4px;font-size:1.25rem;letter-spacing:.04em}
.st{font-size:.8rem;color:#2ef2d0;min-height:1.1em}
.sub{margin:10px auto 0;min-height:4.6em;max-width:640px;font-size:1.02rem;line-height:1.5;color:#e5dcff}
.bar{display:flex;gap:6px;justify-content:center;margin:10px 0}.bar i{width:26px;height:4px;border-radius:4px;background:#3a3166}
.bar i.on{background:#2ef2d0;box-shadow:0 0 8px #2ef2d0}.bar i.done{background:#7b5cff}
.row{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:6px}
button{font:inherit;font-weight:700;border:0;border-radius:999px;padding:11px 22px;cursor:pointer;color:#fff;
 background:linear-gradient(90deg,#7b5cff,#ff4d9d)}
button.alt{background:transparent;border:1px solid rgba(46,242,208,.5);color:#2ef2d0}
button:focus-visible{outline:3px solid #ffd84d;outline-offset:2px}
.note{font-size:.78rem;color:#9a90c9;margin-top:8px}
</style>
<div class="box">
 <canvas id="c" width="600" height="400" aria-hidden="true"></canvas>
 <h3>MindWell AI</h3><div class="st" id="st" aria-live="polite">Standing by</div>
 <div class="bar" id="bar"></div>
 <div class="sub" id="sub">Press the button and let me introduce myself.</div>
 <div class="row">
  <button id="go">🔊 Hear MindWell introduce itself</button>
  <button class="alt" id="stop" hidden>⏹ Stop</button>
  <button class="alt" id="lang">🌐 English</button>
 </div>
 <div class="note" id="note">Voice plays on your device. Turn your volume up.</div>
</div>
<script>
const T={
 en:["Hello. I am MindWell, your A I wellness companion. I am not a doctor, but I am always here to listen.",
  "You can talk to me in any language, by typing or by voice. I understand how you feel and show it as a live scorecard of mood, stress, anxiety and energy.",
  "In the Body and Brain tab, I estimate stress chemicals like cortisol and serotonin from your sleep, habits and routine. These are estimates, not lab results.",
  "Take the standard self tests, PHQ nine and G A D seven, for a clearer picture of how you have been feeling.",
  "After we talk, I ask you exactly five short questions about what you shared, and then write a full personal analysis. You can download it as a P D F.",
  "I can also build a sleep schedule from your problems, and remind you when it is time to wind down.",
  "Create an account to save your progress and see how you improve over time. Or continue as a guest.",
  "If you are ever in danger, call Tele Manas, one four four one six, or emergency, one one two. You are not alone. Press Enter MindWell when you are ready."],
 hi:["नमस्ते। मैं माइंडवेल हूँ, आपका ए आई वेलनेस साथी। मैं डॉक्टर नहीं हूँ, लेकिन सुनने के लिए हमेशा यहाँ हूँ।",
  "आप मुझसे किसी भी भाषा में, लिखकर या बोलकर बात कर सकते हैं। मैं आपके मूड, तनाव, चिंता और ऊर्जा को स्कोरकार्ड में दिखाता हूँ।",
  "बॉडी और ब्रेन टैब में मैं आपकी नींद और आदतों से कोर्टिसोल और सेरोटोनिन जैसे केमिकल का अनुमान लगाता हूँ। यह लैब रिपोर्ट नहीं है।",
  "पी एच क्यू नौ और जी ए डी सात जैसे मानक टेस्ट भी दे सकते हैं।",
  "बातचीत के बाद मैं पाँच छोटे सवाल पूछता हूँ और फिर आपका पूरा विश्लेषण तैयार करता हूँ, जिसे आप पी डी एफ में डाउनलोड कर सकते हैं।",
  "मैं आपकी समस्याओं के हिसाब से नींद का शेड्यूल बनाता हूँ और सोने का समय याद दिलाता हूँ।",
  "अपनी प्रगति सहेजने के लिए खाता बनाइए, या अतिथि के रूप में आगे बढ़िए।",
  "अगर आप खतरे में हैं, तो तेले मानस, एक चार चार एक छह, या आपातकाल, एक एक दो पर कॉल कीजिए। आप अकेले नहीं हैं। तैयार होने पर एंटर माइंडवेल दबाइए।"]
};
let lang="en",run=0,speaking=false,amp=0;
const $=id=>document.getElementById(id),S=window.speechSynthesis;
const sub=$("sub"),st=$("st"),bar=$("bar"),go=$("go"),stop=$("stop");
const calm=matchMedia("(prefers-reduced-motion: reduce)").matches;
function bars(i){bar.innerHTML=T[lang].map((_,k)=>`<i class="${k<i?"done":k==i?"on":""}"></i>`).join("")}
bars(-1);
if(!S){go.disabled=true;$("note").textContent="This browser cannot speak. Please read the page below."}
function pick(){const v=S.getVoices(),want=lang=="hi"?/^hi/i:/^en/i;
 const pool=v.filter(x=>want.test(x.lang));
 const pref=lang=="hi"?pool:(pool.find(x=>/Daniel|UK English Male|Google UK English Male|Ryan|George|Guy|Alex/i.test(x.name))||pool.find(x=>/en-GB/i.test(x.lang))||pool[0]);
 return lang=="hi"?(pool[0]||null):(pref||null)}
function say(i,my){
 if(my!==run)return; if(i>=T[lang].length){finish();return}
 bars(i);sub.textContent=T[lang][i];st.textContent="Speaking";
 const u=new SpeechSynthesisUtterance(T[lang][i]);const v=pick();
 if(v){u.voice=v;u.lang=v.lang}else u.lang=lang=="hi"?"hi-IN":"en-GB";
 u.pitch=lang=="hi"?0.8:0.55;u.rate=lang=="hi"?0.92:0.93;u.volume=1;
 u.onstart=()=>{speaking=true};u.onend=()=>{speaking=false;setTimeout(()=>say(i+1,my),250)};
 u.onerror=()=>{speaking=false;if(my===run){st.textContent="Voice unavailable";$("note").textContent="Your device has no voice for this language. Read the text above."}};
 S.speak(u)}
function finish(){run++;speaking=false;stop.hidden=true;go.textContent="🔁 Hear it again";st.textContent="Standing by";bars(T[lang].length)}
go.onclick=()=>{S.cancel();run++;const my=run;stop.hidden=false;go.textContent="🔊 Restart";say(0,my)};
stop.onclick=()=>{run++;S.cancel();speaking=false;stop.hidden=true;go.textContent="🔊 Hear MindWell introduce itself";st.textContent="Stopped";bars(-1)};
$("lang").onclick=()=>{lang=lang=="en"?"hi":"en";$("lang").textContent=lang=="en"?"🌐 English":"🌐 हिन्दी";
 if(S)S.cancel();run++;stop.hidden=true;go.textContent="🔊 Hear MindWell introduce itself";bars(-1);
 sub.textContent=lang=="en"?"Press the button and let me introduce myself.":"बटन दबाइए और मुझे अपना परिचय देने दीजिए।"};
if(S)S.onvoiceschanged=()=>{};
window.addEventListener("pagehide",()=>{if(S)S.cancel()});
const cv=$("c"),x=cv.getContext("2d");let t=0;
function draw(){t+=.02;amp+=((speaking?1:0)-amp)*.08;const W=600,H=400,cx=W/2,cy=H/2;x.clearRect(0,0,W,H);
 const base=70+(calm?0:Math.sin(t)*3)+amp*(calm?4:14*Math.abs(Math.sin(t*7.3)+Math.sin(t*3.1))/2);
 const g=x.createRadialGradient(cx,cy,5,cx,cy,base*1.7);g.addColorStop(0,"rgba(46,242,208,.9)");g.addColorStop(.45,"rgba(123,92,255,.55)");g.addColorStop(1,"rgba(255,77,157,0)");
 x.fillStyle=g;x.beginPath();x.arc(cx,cy,base*1.7,0,7);x.fill();
 x.fillStyle="#0a0620";x.beginPath();x.arc(cx,cy,base*.55,0,7);x.fill();
 x.strokeStyle="#2ef2d0";x.lineWidth=3;x.beginPath();x.arc(cx,cy,base*.55,0,7);x.stroke();
 for(let r=0;r<3;r++){x.strokeStyle=["#2ef2d0","#7b5cff","#ff4d9d"][r];x.globalAlpha=.8;x.lineWidth=2;x.beginPath();
  const rad=base*(1+.28*r)+8,a0=(calm?0:t*(r%2?-1:1)*(.8+r*.4)),n=r==1?6:4;
  for(let k=0;k<n;k++){const s=a0+k*6.283/n;x.moveTo(cx+Math.cos(s)*rad,cy+Math.sin(s)*rad);x.arc(cx,cy,rad,s,s+6.283/n*.55)}x.stroke()}
 x.globalAlpha=1;
 if(speaking||amp>.05){x.fillStyle="#2ef2d0";for(let k=-6;k<=6;k++){const h=4+amp*(8+22*Math.abs(Math.sin(t*9+k*1.3)));x.fillRect(cx+k*9-3,cy-h/2,6,h)}}
 requestAnimationFrame(draw)}
draw();
</script>
"""


def intro_page():
    st.markdown("<style>section[data-testid='stSidebar'],"
                "[data-testid='stSidebarCollapsedControl'],[data-testid='stExpandSidebarButton']"
                "{display:none}</style>", unsafe_allow_html=True)
    st.iframe(INTRO_HERO, height=590)
    _, mid, _ = st.columns([1, 1, 1])
    mid.button("🚀 Enter MindWell", on_click=enter_app, width="stretch", key="enter_top")
    st.iframe(JARVIS, height=470)
    langs = len(LANGUAGES) - 2
    stats = "".join(f'<div class="stat"><b>{v}</b><span>{t}</span></div>' for v, t in [
        (str(langs), "languages in the menu"), ("24x7", "Tele-MANAS 14416 shown when needed"),
        ("2", "standard screening tests"), ("5", "body chemicals estimated")])
    words = "English ✦ हिन्दी ✦ मराठी ✦ தமிழ் ✦ తెలుగు ✦ ಕನ್ನಡ ✦ বাংলা ✦ ગુજરાતી ✦ Español ✦ 日本語 ✦ "
    st.html(INTRO_BODY.replace("__STATS__", stats).replace("__WORDS__", words))
    st.html('<div class="sec">How MindWell can help</div>'
            '<p class="sub">Six everyday struggles, and where to start for each.</p>')
    cards = "".join(f'<div class="cd" style="--c:{c}"><i>{i}</i><b>{t}</b><p>{d}</p><em>{w}</em></div>'
                    for i, t, d, w, c in SERVICES)
    st.iframe(SERVICES_3D.replace("__CARDS__", cards), height=480)
    st.html('<div class="sec">Everything in one place</div>'
            '<p class="sub">Move your mouse over a card.</p>')
    tilt = "".join(f'<div class="t" style="--c:{c}"><i>{i}</i><b>{t}</b><p>{d}</p><div class="g"></div></div>'
                   for i, t, d, c in FEATURES)
    st.iframe(TILT.replace("__CARDS__", tilt))
    steps = "".join(f'<div class="stop" style="--c:{c}"><b>{t}</b>{d}</div>' for t, d, c in [
        ("Share", "Tell MindWell what is on your mind, or tap a feeling.", "#2ef2d0"),
        ("Understand", "Get an estimate of your state, body signals and a wellness score.", "#7b5cff"),
        ("Act", "Try a small suggestion, a self-test or a breathing round.", "#ff4d9d"),
        ("Keep a record", "Download a detailed report to track progress or share with a professional.", "#ff9f45"),
    ])
    reads = "".join(f'<div class="read" style="--c:{c}"><i>{i}</i><b>{t}</b><p>{d}</p></div>' for i, t, d, c in READS)
    faq = "".join(f'<details class="faq"><summary>{q}</summary><p>{a.replace("__LANGS__", str(langs))}</p></details>'
                  for q, a in FAQ)
    st.html(INTRO_REST.replace("__STEPS__", steps).replace("__READS__", reads).replace("__FAQ__", faq))
    _, mid, _ = st.columns([1, 1, 1])
    mid.button("✨ Start talking", on_click=enter_app, width="stretch", key="enter_bottom")
    st.caption("MindWell is an AI, not a licensed psychologist. In danger or thinking of harming "
               "yourself? Call Tele-MANAS 14416 or emergency 112 (India).")


# ───────────────────────── Accounts, history and check-up ─────────────────────────
DB_PATH = get_secret("DB_PATH") or "mindwell.db"  # used when DATABASE_URL is not set
LEVELS = [(3, "Low concern"), (7, "Mild strain"), (11, "Moderate strain"), (15, "High strain")]

FALLBACK_QS = [
    {"q": "How has your sleep been over the last week?",
     "options": ["Good and regular", "Sometimes disturbed", "Often poor", "Barely sleeping"]},
    {"q": "How hard has it been to enjoy things you usually like?",
     "options": ["Not hard at all", "A little hard", "Quite hard", "I cannot enjoy anything"]},
    {"q": "How much do your worries feel out of your control?",
     "options": ["Rarely", "Sometimes", "Often", "Almost always"]},
    {"q": "How are your energy and appetite?",
     "options": ["Normal", "Slightly off", "Clearly low or changed", "Very low"]},
    {"q": "Is there someone you can talk to about how you feel?",
     "options": ["Yes, easily", "Yes, a little", "Not really", "No one"]},
]

STEP_CSS = "<style>.step{display:flex;gap:10px;flex-wrap:wrap;margin:4px 0 16px}.step span{padding:7px 16px;border-radius:999px;border:1px solid var(--line);background:var(--glass);color:#d6ccff}.step span.on{background:linear-gradient(90deg,var(--violet),var(--pink));color:#fff;font-weight:700;border-color:transparent}</style>"

AUTH_CSS = """<style>
section[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl'],[data-testid='stExpandSidebarButton']{display:none}
.authhead{text-align:center;margin:6px 0 14px}
.authhead h1{font-size:2.2rem;margin:0;color:#fff}
.authhead p{color:#d6ccff;margin:6px 0 0}
.note{background:rgba(255,216,77,.12);border:1px solid rgba(255,216,77,.4);border-radius:14px;padding:10px 14px;
      color:#ffeaa7;font-size:.9rem;margin:8px 0}
</style>"""


# ---------- storage (Postgres online, SQLite on your computer) ----------
DATABASE_URL = get_secret("DATABASE_URL")
PG = bool(DATABASE_URL)
EMAIL_RE = r"[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}"


def _connect():
    if PG:
        try:
            import psycopg2
        except ImportError:
            raise RuntimeError("psycopg2-binary is not installed. Add it to requirements.txt.")
        return psycopg2.connect(DATABASE_URL, connect_timeout=10)
    return sqlite3.connect(DB_PATH, timeout=10)


def _run(sql, params=(), fetch=None):
    """fetch: None gives the row count, 'one' a dict, 'all' a list of dicts, 'id' the new row id."""
    if PG:
        sql = sql.replace("?", "%s")
        if fetch == "id":
            sql += " returning id"
    con = _connect()
    try:
        cur = con.cursor()
        cur.execute(sql, params)
        cols = [c[0] for c in cur.description] if cur.description else []
        if fetch == "one":
            r = cur.fetchone()
            out = dict(zip(cols, r)) if r else None
        elif fetch == "all":
            out = [dict(zip(cols, r)) for r in cur.fetchall()]
        elif fetch == "id":
            out = cur.fetchone()[0] if PG else cur.lastrowid
        else:
            out = cur.rowcount
        con.commit()
        return out
    finally:
        con.close()


@st.cache_resource
def init_db():
    idt = "serial primary key" if PG else "integer primary key autoincrement"
    real = "double precision" if PG else "real"
    _run(f"create table if not exists users(id {idt}, username text unique not null, name text, pw_hash text not null, "
         f"pw_salt text not null, rec_hash text, rec_salt text, age integer, lang text, created text, "
         f"failed integer default 0, locked_until {real} default 0, verified integer default 1, code_hash text, "
         f"code_salt text, code_expires {real} default 0, code_purpose text, remind_on integer default 0, "
         "remind_time text, remind_tz text, remind_msg text, last_reminded text)")
    _run(f"create table if not exists sessions(id {idt}, user_id integer not null, created text, wellness integer, "
         "state text, risk text, checkup_score integer, data text)")
    for col in ("verified integer default 1", "code_hash text", "code_salt text",
                f"code_expires {real} default 0", "code_purpose text", "remind_on integer default 0",
                "remind_time text", "remind_tz text", "remind_msg text", "last_reminded text"):
        try:
            _run(f"alter table users add column {col}")  # for databases made by an older version
        except Exception:
            pass
    return True


def run(sql, params=(), fetch=None):
    init_db()
    return _run(sql, params, fetch)


def _hash(text, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", text.encode(), bytes.fromhex(salt_hex), 200_000).hex()


def _new_code():
    raw = secrets.token_hex(8).upper()
    return "-".join(raw[i:i + 4] for i in range(0, 16, 4))


def _norm_code(code):
    return re.sub(r"[^0-9A-F]", "", str(code).upper())


def _user_dict(row):
    return {"id": row["id"], "username": row["username"], "name": row["name"], "age": row["age"]}


def _fail(row):
    failed = (row["failed"] or 0) + 1
    if failed >= 5:
        run("update users set failed=0, locked_until=? where id=?", (time.time() + 300, row["id"]))
    else:
        run("update users set failed=? where id=?", (failed, row["id"]))


def _locked(row):
    wait = (row["locked_until"] or 0) - time.time()
    return f"Too many wrong attempts. Try again in {int(wait // 60) + 1} minute(s)." if wait > 0 else ""


def _get_user(email):
    return run("select * from users where username=?", (email.strip().lower(),), "one")


# ---------- email ----------
def mail_ready():
    return bool(get_secret("SMTP_USER") and get_secret("SMTP_PASSWORD"))


def send_mail(to, subject, text, html_body=None):
    import smtplib
    from email.message import EmailMessage
    user, pw = get_secret("SMTP_USER"), (get_secret("SMTP_PASSWORD") or "").replace(" ", "")
    msg = EmailMessage()
    msg["From"] = f"MindWell <{get_secret('SMTP_FROM') or user}>"
    msg["To"], msg["Subject"] = to, subject
    msg.set_content(text)
    if html_body:
        msg.add_alternative(html_body, subtype="html")
    with smtplib.SMTP_SSL(get_secret("SMTP_HOST") or "smtp.gmail.com", 465, timeout=20) as s:
        s.login(user, pw)
        s.send_message(msg)


def send_code(email, purpose):
    """Email a 6-digit code (10 minutes). Returns an error text, or '' when sent or when no such account."""
    ss = st.session_state
    uname = email.strip().lower()
    if not re.fullmatch(EMAIL_RE, uname):
        return "Enter a valid email address."
    wait = 30 - (time.time() - ss.get("last_mail", 0))
    if wait > 0:
        return f"Please wait {int(wait) + 1} seconds before asking for another code."
    code, salt = f"{secrets.randbelow(10 ** 6):06d}", secrets.token_hex(16)
    n = run("update users set code_hash=?, code_salt=?, code_expires=?, code_purpose=? where username=?",
            (_hash(code, salt), salt, time.time() + 600, purpose, uname))
    if not n:
        ss.last_mail = time.time()
        return ""  # do not reveal whether the account exists
    purpose_text = ("verifying your MindWell email" if purpose == "verify" else "resetting your MindWell password")
    action = "create your MindWell account" if purpose == "verify" else "reset your MindWell password"
    stamp = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")
    name = (run("select name from users where username=?", (uname,), "one") or {}).get("name") or "MindWell User"
    plain = (f"Dear {name},\n\nYou are attempting to {action}.\n\n"
             f"Your One-Time Password (OTP) for {purpose_text}, generated at {stamp} IST, is:\n\n{code}\n\n"
             "This OTP is valid for 10 minutes and not to be shared with anyone.\n"
             "If you did not initiate this request, please ignore this email.\n\nRegards,\nMindWell Team\n\n"
             "This is an auto-generated email. Do not reply to this email.")
    page = (f'<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#222;max-width:560px;line-height:1.5">'
            f"<p>Dear {html.escape(name)},</p><p>You are attempting to {action}.</p>"
            f"<p>Your One-Time Password (OTP) for {purpose_text}, generated at {stamp} IST, is:</p>"
            f'<div style="background:#f4f4f4;padding:14px 16px;font-size:28px;font-weight:bold;letter-spacing:6px">{code}</div>'
            "<p>This OTP is valid for 10 minutes and not to be shared with anyone.<br>"
            "If you did not initiate this request, please ignore this email.</p>"
            "<p>Regards,<br><b>MindWell Team</b></p><hr style=\"border:none;border-top:1px solid #ddd\">"
            '<p style="font-style:italic;font-size:13px">This is an auto-generated email. Do not reply to this email.</p></div>')
    try:
        send_mail(uname, ("Your OTP to access MindWell account" if purpose == "verify"
                          else "Your OTP to reset MindWell password"), plain, page)
    except Exception as err:
        print("mail failed:", type(err).__name__, err)
        if "Authentication" in type(err).__name__ or "535" in str(err):
            return ("Gmail rejected the login. In Secrets, SMTP_USER must be your Gmail address and SMTP_PASSWORD "
                    "the 16-letter App Password (not your normal password).")
        return f"The email could not be sent ({type(err).__name__}). Check the SMTP settings in Secrets."
    ss.last_mail = time.time()
    return ""


def check_code(email, code, purpose):
    """Returns (row, '') when the code is right, otherwise (None, error text)."""
    row = _get_user(email)
    if row is None or not row.get("code_hash"):
        _hash(str(code), "00" * 16)
        return None, "That code is wrong or has expired."
    if _locked(row):
        return None, _locked(row)
    ok = (row.get("code_purpose") == purpose and (row.get("code_expires") or 0) > time.time()
          and hmac.compare_digest(_hash(str(code).strip(), row["code_salt"]), row["code_hash"]))
    if not ok:
        _fail(row)
        return None, "That code is wrong or has expired."
    return row, ""


# ---------- accounts ----------
def create_user(email, name, password, age, lang, need_verify):
    """Returns (user, recovery_code_or_None) or (None, error text)."""
    uname = email.strip().lower()
    if not re.fullmatch(EMAIL_RE, uname) or len(uname) > 120:
        return None, "Enter a valid email address."
    if len(password) < 8:
        return None, "Password needs at least 8 characters."
    if _get_user(uname):
        return None, "That email is already registered. Log in, or use Forgot password."
    salt, rsalt = secrets.token_hex(16), secrets.token_hex(16)
    code = None if need_verify else _new_code()
    try:
        uid = run("insert into users(username,name,pw_hash,pw_salt,rec_hash,rec_salt,age,lang,created,verified) "
                  "values(?,?,?,?,?,?,?,?,?,?)",
                  (uname, name.strip() or uname.split("@")[0], _hash(password, salt), salt,
                   _hash(_norm_code(code), rsalt) if code else None, rsalt if code else None, age, lang,
                   datetime.now().isoformat(timespec="seconds"), 0 if need_verify else 1), "id")
    except Exception as err:
        if "unique" in str(err).lower() or "duplicate" in str(err).lower():
            return None, "That email is already registered."
        raise
    return {"id": uid, "username": uname, "name": name.strip() or uname.split("@")[0], "age": age}, code


def login_user(email, password):
    """Returns (user, '') or (None, error text). The text 'UNVERIFIED' means the email is not confirmed yet."""
    row = _get_user(email)
    if row is None:
        _hash(password, "00" * 16)  # same work as a real check
        return None, "Wrong email or password."
    if _locked(row):
        return None, _locked(row)
    if hmac.compare_digest(_hash(password, row["pw_salt"]), row["pw_hash"]):
        run("update users set failed=0 where id=?", (row["id"],))
        if row.get("verified") == 0:
            return None, "UNVERIFIED"
        return _user_dict(row), ""
    _fail(row)
    return None, "Wrong email or password."


def verify_email(email, code):
    row, err = check_code(email, code, "verify")
    if not row:
        return None, err
    run("update users set verified=1, code_hash=null, failed=0 where id=?", (row["id"],))
    return _user_dict(row), ""


def reset_with_code(email, code, new_password):
    if len(new_password) < 8:
        return "New password needs at least 8 characters."
    row, err = check_code(email, code, "reset")
    if not row:
        return err
    salt = secrets.token_hex(16)
    run("update users set pw_hash=?, pw_salt=?, code_hash=null, failed=0, verified=1 where id=?",
        (_hash(new_password, salt), salt, row["id"]))
    return ""


def reset_password(email, code, new_password):
    """Recovery-code reset, used only when email is not set up. Returns (new_code, '') or (None, error)."""
    if len(new_password) < 8:
        return None, "New password needs at least 8 characters."
    row = _get_user(email)
    if row is None or not row.get("rec_hash"):
        _hash(code, "00" * 16)
        return None, "Email or recovery code is wrong."
    if _locked(row):
        return None, _locked(row)
    if not hmac.compare_digest(_hash(_norm_code(code), row["rec_salt"]), row["rec_hash"]):
        _fail(row)
        return None, "Email or recovery code is wrong."
    salt, rsalt, fresh = secrets.token_hex(16), secrets.token_hex(16), _new_code()
    run("update users set pw_hash=?, pw_salt=?, rec_hash=?, rec_salt=?, failed=0 where id=?",
        (_hash(new_password, salt), salt, _hash(_norm_code(fresh), rsalt), rsalt, row["id"]))
    return fresh, ""


def save_session(uid, data, sid=None):
    fields = (data.get("wellness"), data.get("state"), data.get("risk"), data.get("checkup_score"),
              json.dumps(data, ensure_ascii=False, default=str))
    if sid:
        n = run("update sessions set wellness=?, state=?, risk=?, checkup_score=?, data=? where id=? and user_id=?",
                fields + (sid, uid))
        if n:
            return sid
    return run("insert into sessions(user_id,created,wellness,state,risk,checkup_score,data) values(?,?,?,?,?,?,?)",
               (uid, datetime.now().isoformat(timespec="seconds")) + fields, "id")


def _parse_sessions(rows):
    out = []
    for r in rows:
        try:
            data = json.loads(r["data"])
        except (TypeError, ValueError):
            data = {}
        out.append({"id": r["id"], "user_id": r["user_id"], "created": r["created"], "wellness": r["wellness"], "state": r["state"],
                    "risk": r["risk"], "checkup_score": r["checkup_score"], "data": data})
    return out


def list_sessions(uid):
    return _parse_sessions(run("select * from sessions where user_id=? order by id", (uid,), "all"))


def delete_user(uid):
    run("delete from sessions where user_id=?", (uid,))
    run("delete from users where id=?", (uid,))


# ---------- admin ----------
@st.cache_resource
def _admin_throttle():
    return {"fails": 0, "until": 0.0}


def admin_login(email, password):
    """Returns an error text, or '' when the admin details are right."""
    want_e, want_p = get_secret("ADMIN_EMAIL"), get_secret("ADMIN_PASSWORD")
    if not (want_e and want_p):
        return "Admin is not set up. Add ADMIN_EMAIL and ADMIN_PASSWORD to Secrets."
    t = _admin_throttle()
    if t["until"] > time.time():
        return "Too many wrong attempts. Try again in a few minutes."
    ok = (hmac.compare_digest(email.strip().lower().encode(), want_e.strip().lower().encode())
          and hmac.compare_digest(password.encode(), want_p.encode()))
    if ok:
        t["fails"] = 0
        return ""
    t["fails"] += 1
    if t["fails"] >= 5:
        t["fails"], t["until"] = 0, time.time() + 300
    time.sleep(1.5)
    return "Wrong admin email or password."


def admin_users():
    return run("select u.id, u.username, u.name, u.age, u.created, u.verified, count(s.id) as sessions, "
               "max(s.created) as last_session from users u left join sessions s on s.user_id=u.id "
               "group by u.id, u.username, u.name, u.age, u.created, u.verified order by u.id desc", (), "all")


def admin_page():
    ss = st.session_state
    st.markdown(STEP_CSS, unsafe_allow_html=True)
    top, out = st.columns([5, 1])
    top.title("🛡️ MindWell admin")
    out.button("🚪 Log out", on_click=logout, key="admin_out", width="stretch")
    st.caption("You can see account details and saved summaries (scores, check-up answers, analysis). "
               "Chat text is never stored. Handle this information as private health data.")
    try:
        users = admin_users()
        all_rows = _parse_sessions(run("select * from sessions order by id desc", (), "all"))
    except Exception as err:
        print("admin load failed:", err)
        st.error("Could not read the database: " + str(err)[:200])
        return
    names = {u["id"]: u for u in users}
    high = [r for r in all_rows if r["risk"] == "high"]
    m = st.columns(4)
    m[0].metric("People", len(users))
    m[1].metric("Email verified", sum(1 for u in users if u["verified"] != 0))
    m[2].metric("Saved sessions", len(all_rows))
    m[3].metric("High-risk sessions", len(high))
    st.caption("Storage: " + ("Postgres (online database)" if PG else "SQLite file on this machine. "
               "Online, add DATABASE_URL to Secrets or data is lost on restart."))
    with st.expander("📧 Email check (use this if codes do not arrive)"):
        st.write(f"SMTP_USER set: **{bool(get_secret('SMTP_USER'))}**  ·  SMTP_PASSWORD set: **{bool(get_secret('SMTP_PASSWORD'))}**"
                 f"  ·  Sending from: **{get_secret('SMTP_FROM') or get_secret('SMTP_USER') or 'not set'}**")
        if st.button("Send a test email to myself", key="mail_test"):
            to = get_secret("ADMIN_EMAIL")
            if not mail_ready():
                st.error("SMTP_USER or SMTP_PASSWORD is missing in Secrets.")
            else:
                try:
                    send_mail(to, "MindWell test email", "If you can read this, MindWell email works.")
                    st.success(f"Sent to {to}. Check Inbox and Spam.")
                except Exception as err:
                    st.error(f"{type(err).__name__}: {str(err)[:300]}")
    t_users, t_sessions, t_high = st.tabs(["👥 People", "🗂️ All sessions", "🚨 High risk"])
    with t_users:
        q = st.text_input("Search name or email", key="adm_q").strip().lower()
        shown = [u for u in users if q in (u["username"] + " " + (u["name"] or "")).lower()]
        if shown:
            df = pd.DataFrame([{"Name": u["name"], "Email": u["username"], "Age": u["age"],
                                "Joined": (u["created"] or "")[:10], "Verified": u["verified"] != 0,
                                "Sessions": u["sessions"], "Last session": (u["last_session"] or "")[:10]} for u in shown])
            st.dataframe(df, hide_index=True, width="stretch")
            st.download_button("⬇️ Download people (CSV)", df.to_csv(index=False), "mindwell_people.csv", "text/csv", key="adm_csv")
            pick = st.selectbox("Open a person", [u["id"] for u in shown],
                                format_func=lambda i: f"{names[i]['name']} ({names[i]['username']})", key="adm_pick")
            rows = [r for r in all_rows if r["user_id"] == pick]
            st.markdown(f"#### {names[pick]['name']}: {len(rows)} saved session(s)")
            for r in rows:
                nar = r["data"].get("narrative") or {}
                cu = r["data"].get("checkup")
                with st.expander(f"{r['created'][:16].replace('T', ' ')} · {r['state']} · wellness {r['wellness']} · risk {r['risk']}"):
                    st.write(nar.get("overview", "No written analysis saved."))
                    if cu:
                        st.markdown(f"**Check-up: {cu['score']}/{cu['max']} ({cu['level']})**")
                        for x in cu["qa"]:
                            st.markdown(f"- {x['q']} → *{x['a']}*")
                    for k, label in (("concerns", "Areas to watch"), ("plan_short", "Plan this week")):
                        if nar.get(k):
                            st.markdown(f"**{label}**\n" + "\n".join(f"- {t}" for t in nar[k]))
            with st.expander("Delete this person"):
                sure = st.checkbox("Delete this account and all its sessions permanently.", key="adm_del_ok")
                if st.button("Delete now", disabled=not sure, key="adm_del"):
                    delete_user(pick)
                    st.rerun()
        else:
            st.info("No people found yet.")
    with t_sessions:
        if all_rows:
            df = pd.DataFrame([{"Date": r["created"][:16].replace("T", " "),
                                "Person": names.get(r["user_id"], {}).get("name", "(deleted)"), "State": r["state"],
                                "Wellness": r["wellness"], "Check-up": r["checkup_score"], "Risk": r["risk"]}
                               for r in all_rows])
            st.dataframe(df, hide_index=True, width="stretch")
            st.download_button("⬇️ Download sessions (CSV)", df.to_csv(index=False),
                               "mindwell_sessions.csv", "text/csv", key="adm_csv2")
        else:
            st.info("No sessions saved yet.")
    with t_high:
        if high:
            for r in high:
                st.error(f"{r['created'][:16].replace('T', ' ')} · {r['state']} · wellness {r['wellness']}")
        else:
            st.success("No high-risk sessions saved.")


# ---------- session helpers ----------
def refresh_history():
    u = st.session_state.get("user")
    try:
        st.session_state.history = list_sessions(u["id"]) if u else []
    except Exception as err:
        print("history failed:", err)
        st.session_state.history = []


def start_user(user):
    ss = st.session_state
    ss.user, ss.guest = user, False
    ss.p_name = user["name"]
    refresh_history()


def memory_text():
    ss = st.session_state
    u = ss.get("user")
    if not u:
        return "No saved history for this person."
    parts = [f"The person's name is {u['name']}; use it only now and then."]
    for r in ss.get("history", [])[-3:]:
        parts.append(f"On {r['created'][:10]} they seemed \"{r['state']}\" (wellness {r['wellness']}, risk {r['risk']}).")
    if len(parts) > 1:
        parts.append("Mention earlier check-ins only if it helps, and gently.")
    return " ".join(parts)


def enter_app():
    ss = st.session_state
    ss.page = "app" if (ss.get("user") or ss.get("guest")) else "auth"


def logout():
    ss = st.session_state
    ss.clear()
    ss.page = "intro"


def save_current_session():
    ss = st.session_state
    u = ss.get("user")
    if not u or not ss.analysis:
        return False
    d = build_report_data()
    cu = d["checkup"]
    data = {"generated": d["generated"], "wellness": d["wellness"], "state": d["latest"]["state"],
            "risk": d["risk"], "scores": {k: d["latest"][k] for k, *_ in SCORES},
            "tests": {k: {"score": v["score"], "level": v["level"]} for k, v in d["tests"].items()},
            "chemicals": d["est"]["c"], "bsi": d["est"]["bsi"], "checkup": cu,
            "checkup_score": cu["score"] if cu else None, "narrative": ss.get("narrative"),
            "messages": d["messages"]}
    try:
        ss.saved_id = save_session(u["id"], data, ss.get("saved_id"))
        refresh_history()
        return True
    except Exception as err:
        print("save failed:", err)
        return False


# ---------- check-up: 5 questions, then analysis ----------
def ai_questions(language):
    key = get_secret("GEMINI_API_KEY")
    if genai is None:
        raise RuntimeError("The google-genai package is not installed.")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set on the server.")
    d = build_report_data()
    facts = {"what_they_said": d["said"], "latest_estimate": d["latest"],
             "tests": {k: v["level"] for k, v in d["tests"].items()},
             "sleep_hours": d["body"]["sleep"], "habits_done": d["body"]["habits"]}
    lang = ("the language the person used in the chat" if language == "Auto detect" else language)
    system = ("You are MindWell, a caring AI wellness companion (not a doctor). From the chat summary, write EXACTLY 5 "
              "short follow-up questions that fill the gaps in understanding this person's situation: pick the areas "
              "(sleep, mood, worry, energy, concentration, relationships, daily functioning, coping) that matter most "
              "for what they shared. Make each question specific, plain and non-judgemental. Do not ask about suicide "
              "or self-harm. Each question has exactly 4 answer options ordered from healthiest (first) to most "
              f"concerning (last). Write in {lang}. Return only JSON: "
              '{"questions":[{"q":"...","options":["...","...","...","..."]}]}')
    last = None
    for model, level in (("gemini-3.5-flash-lite", "minimal"), ("gemini-3.8-flash", "low")):
        try:
            cfg = types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                              thinking_config=types.ThinkingConfig(thinking_level=level))
            r = get_client(key, 30000).models.generate_content(
                model=model, contents="Chat summary:\n" + json.dumps(facts, ensure_ascii=False, default=str), config=cfg)
            qs = json.loads(r.text)["questions"]
            clean = [{"q": str(x["q"]).strip(), "options": [str(o).strip() for o in x["options"]]} for x in qs]
            if len(clean) != 5 or any(not c["q"] or len(c["options"]) != 4 or len(set(c["options"])) != 4 for c in clean):
                raise ValueError("need exactly 5 questions with 4 different options")
            return clean
        except Exception as err:
            last = err
            print(model, "questions failed:", err)
    raise RuntimeError(f"AI request failed: {last}")


def checkup_level(score):
    return next(label for limit, label in LEVELS if score <= limit)


def run_analysis():
    """Build the narrative from everything known, then save it to the account."""
    ss = st.session_state
    data_now = build_report_data()
    with st.spinner("Analysing everything you shared..."):
        try:
            ss.narrative = ai_narrative(data_now)
            ss.narrative_note = ""
        except RuntimeError as err:
            print(err)
            ss.narrative = basic_narrative(data_now)
            ss.narrative_note = ("Written with MindWell's built-in rules because the AI was unavailable. "
                                 + explain(err))
    save_current_session()


def stepper(stage):
    labels = ["1 Talk", "2 Five questions", "3 Your analysis"]
    st.markdown(STEP_CSS, unsafe_allow_html=True)
    st.markdown('<div class="step">' + "".join(
        f'<span class="{"on" if i + 1 == stage else ""}">{t}</span>' for i, t in enumerate(labels)) + "</div>",
        unsafe_allow_html=True)


def show_analysis():
    ss = st.session_state
    d = build_report_data()
    n = ss.narrative
    cu = d["checkup"]
    w = d["wellness"]
    cols = st.columns(4)
    with cols[0]:
        card("Wellness", f"{w}/100" if w is not None else "n/a", "#2ef2d0" if (w or 0) >= 60 else "#ff9f45", w)
    with cols[1]:
        card("You seem", d["latest"]["state"] if d["latest"] else "n/a", "#7b5cff")
    with cols[2]:
        card("Check-up", f"{cu['score']}/{cu['max']} · {cu['level']}" if cu else "Skipped", "#ff4d9d",
             round(cu["score"] / cu["max"] * 100) if cu else None)
    with cols[3]:
        card("Body stress index", f"{d['est']['bsi']}/100", "#ff9f45", d["est"]["bsi"])
    if ss.get("narrative_note"):
        st.warning(ss.narrative_note)
    st.markdown("### Overview")
    st.write(n["overview"])
    st.write(n["emotional"])
    st.write(n["body"])
    if cu:
        with st.expander("Your 5 answers"):
            for x in cu["qa"]:
                st.markdown(f"**{x['q']}**  \n{x['a']}")
    a, b = st.columns(2)
    with a:
        st.markdown("### What is going well")
        st.markdown("\n".join(f"- {t}" for t in n["strengths"]))
        st.markdown("### Patterns noticed")
        st.markdown("\n".join(f"- {t}" for t in n["patterns"]))
    with b:
        st.markdown("### Areas to watch")
        st.markdown("\n".join(f"- {t}" for t in n["concerns"]))
        st.markdown("### Your plan this week")
        st.markdown("\n".join(f"- {t}" for t in n["plan_short"]))
    st.markdown("### Next few months")
    st.markdown("\n".join(f"- {t}" for t in n["plan_long"]))
    (st.error if d["risk"] == "high" else st.info)(n["seek_help"] + "  \nTele-MANAS **14416** · Emergency **112**")
    page_html = report_html(d, n)
    c1, c2, c3, _ = st.columns([1, 1, 1, 1.5])
    try:
        c1.download_button("⬇️ Download PDF", report_pdf(d, n), "MindWell_report.pdf", "application/pdf", key="dl_pdf")
    except ImportError:
        c1.info("For PDF, run: pip install reportlab")
    c2.download_button("⬇️ Download HTML", page_html, "MindWell_report.html", "text/html", key="dl_html")
    if c3.button("🔄 Refresh analysis", key="refresh"):
        run_analysis()
        st.rerun()
    if ss.get("user"):
        st.caption("✅ Saved to your account. See your history in the My progress tab.")
    else:
        st.caption("Guest mode: this analysis is not saved. Log in or sign up from the sidebar to keep it.")
    with st.expander("📄 Open the full report"):
        st.iframe(page_html, height=900)
    if st.button("🔁 Start a new check-up", key="retake"):
        for k in ("checkup", "checkup_result", "narrative", "narrative_note", "saved_id"):
            ss.pop(k, None)
        st.rerun()


# ---------- login, sign up, guest and admin page ----------
def finish_auth():
    st.session_state.show_recovery = None
    st.session_state.page = "app"


def verify_screen(email):
    ss = st.session_state
    st.markdown('<div class="authhead"><h1>📧 Check your email</h1>'
                f'<p>We sent a 6-digit code to <b>{html.escape(email)}</b>. It works for 10 minutes.</p></div>',
                unsafe_allow_html=True)
    if ss.get("pending_verify_error"):
        st.error(ss.pop("pending_verify_error"))
    with st.form("verify"):
        code = st.text_input("6-digit code", max_chars=6)
        ok = st.form_submit_button("Verify and continue", width="stretch")
    if ok:
        user, err = verify_email(email, code)
        if user:
            ss.pending_verify = None
            start_user(user)
            ss.page = "app"
            st.rerun()
        st.error(err)
    c1, c2 = st.columns(2)
    if c1.button("Send a new code", key="resend", width="stretch"):
        err = send_code(email, "verify")
        (st.error if err else st.success)(err or "A new code was sent.")
    if c2.button("← Use another email", key="verify_back", width="stretch"):
        ss.pending_verify = None
        st.rerun()


def reset_screen():
    """A separate full page for resetting a forgotten password."""
    ss = st.session_state
    st.button("← Back to log in", on_click=lambda: ss.update(auth_view=None, reset_for=None), key="reset_back")
    st.markdown('<div class="authhead"><h1>🔐 Reset password</h1></div>', unsafe_allow_html=True)
    if mail_ready():
        if not ss.get("reset_for"):
            st.markdown('<div class="authhead"><p>Step 1 of 2: enter your email and we will send a 6-digit code.</p></div>',
                        unsafe_allow_html=True)
            with st.form("reset_ask"):
                re_ = st.text_input("Your email", key="rq_email")
                ask = st.form_submit_button("Email me a reset code", width="stretch")
            if ask:
                try:
                    err = send_code(re_, "reset")
                    if err:
                        st.error(err)
                    else:
                        ss.reset_for = re_.strip().lower()
                        st.rerun()
                except Exception as err:
                    print("reset mail failed:", err)
                    st.error("Could not reach the database or email right now. Please try again.")
        else:
            st.markdown(f'<div class="authhead"><p>Step 2 of 2: enter the code sent to <b>{html.escape(ss.reset_for)}</b> '
                        'and choose a new password. If that email has an account, the code arrives within a minute '
                        '(check Spam).</p></div>', unsafe_allow_html=True)
            with st.form("reset_do"):
                rc = st.text_input("6-digit code", max_chars=6, key="rc6")
                rp = st.text_input("New password (8 or more characters)", type="password", key="rp")
                do = st.form_submit_button("Change my password", width="stretch")
            if do:
                err = reset_with_code(ss.reset_for, rc, rp)
                if err:
                    st.error(err)
                else:
                    ss.update(auth_view=None, reset_for=None, flash="Password changed. You can log in now.")
                    st.rerun()
            c1, c2 = st.columns(2)
            if c1.button("Send a new code", key="reset_again", width="stretch"):
                err = send_code(ss.reset_for, "reset")
                (st.error if err else st.success)(err or "A new code was sent.")
            if c2.button("Use another email", key="reset_other", width="stretch"):
                ss.reset_for = None
                st.rerun()
    else:
        st.info("Email codes are not switched on for this server. Use your recovery code instead.")
        with st.form("reset"):
            ru = st.text_input("Email", key="ru")
            rc = st.text_input("Recovery code", key="rc", placeholder="ABCD-1234-EF56-7890")
            rp = st.text_input("New password", type="password", key="rp2")
            go_reset = st.form_submit_button("Reset password")
        if go_reset:
            fresh, err = reset_password(ru, rc, rp)
            if fresh:
                st.success("Password changed. Save your NEW recovery code, then log in.")
                st.code(fresh, language=None)
            else:
                st.error(err)


def auth_page():
    ss = st.session_state
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1.7, 1])
    with mid:
        if ss.get("show_recovery"):
            st.markdown('<div class="authhead"><h1>🎉 Account ready</h1></div>', unsafe_allow_html=True)
            st.markdown("**Your recovery code** (use it if you forget your password):")
            st.code(ss.show_recovery, language=None)
            st.markdown('<div class="note">Save this code somewhere safe now. It is shown only once, and email is '
                        'not set up on this server, so it cannot be sent again.</div>', unsafe_allow_html=True)
            st.button("I saved it. Continue", on_click=finish_auth, key="rc_ok", width="stretch")
            return
        if ss.get("pending_verify"):
            verify_screen(ss.pending_verify)
            return
        if ss.get("auth_view") == "reset":
            reset_screen()
            return
        if ss.get("flash"):
            st.success(ss.pop("flash"))
        st.button("← Back", on_click=go, args=("intro",), key="auth_back")
        st.markdown('<div class="authhead"><h1>Welcome to MindWell</h1><p>Sign in to keep your progress and get '
                    'a more personal experience.</p></div>', unsafe_allow_html=True)
        t_login, t_sign, t_guest = st.tabs(["🔑 Log in", "✨ Sign up", "👤 Guest"])
        emailing = mail_ready()
        with t_login:
            with st.form("login"):
                u = st.text_input("Email", key="li_email")
                p = st.text_input("Password", type="password", key="li_pw")
                go_login = st.form_submit_button("Log in", width="stretch")
            admin_mail = (get_secret("ADMIN_EMAIL") or "").strip().lower()
            if go_login and admin_mail and u.strip().lower() == admin_mail:
                err = admin_login(u, p)  # the admin uses this same form
                if err:
                    st.error(err)
                else:
                    ss.admin = True
                    st.rerun()
            elif go_login:
                try:
                    user, err = login_user(u, p)
                    if err == "UNVERIFIED":
                        ss.pending_verify = u.strip().lower()
                        mail_err = send_code(u, "verify") if emailing else ""
                        if mail_err:
                            st.error(mail_err)
                        else:
                            st.rerun()
                    elif user:
                        start_user(user)
                        ss.page = "app"
                        st.rerun()
                    else:
                        st.error(err)
                except RuntimeError as err:
                    st.error(str(err))
                except Exception as err:
                    print("login failed:", err)
                    st.error("The database could not be reached. Please try again in a moment.")
            st.button("Forgot password?", on_click=lambda: st.session_state.update(auth_view="reset"),
                      key="forgot_btn")
        with t_sign:
            with st.form("signup"):
                name = st.text_input("Your name")
                email = st.text_input("Email", key="su_email",
                                      help="Used to log in and to reset your password." if emailing else None)
                pw = st.text_input("Password (8 or more characters)", type="password")
                pw2 = st.text_input("Confirm password", type="password")
                age = st.number_input("Age (optional)", 5, 100, value=None)
                ok1 = st.checkbox("I am 18 or older, or I have a parent or guardian's permission.")
                ok2 = st.checkbox("I understand MindWell is an AI wellness tool, not a doctor. A summary of each "
                                  "check-up (scores, answers and analysis, not my chat text) is saved to my account "
                                  "and can be seen by the MindWell administrator.")
                go_sign = st.form_submit_button("Create my account", width="stretch")
            if go_sign:
                if not (name.strip() and email.strip() and pw):
                    st.error("Please fill in your name, email and password.")
                elif pw != pw2:
                    st.error("The two passwords do not match.")
                elif not (ok1 and ok2):
                    st.error("Please tick both boxes to continue.")
                else:
                    try:
                        user, code = create_user(email, name, pw, int(age) if age else None,
                                                 ss.get("lang", "Auto detect"), emailing)
                        if not user:
                            st.error(code)
                        elif emailing:
                            ss.last_mail = 0
                            err = send_code(email, "verify")
                            ss.pending_verify = user["username"]
                            if err:
                                ss.pending_verify_error = err
                            st.rerun()
                        else:
                            start_user(user)
                            ss.show_recovery = code
                            st.rerun()
                    except RuntimeError as err:
                        st.error(str(err))
                    except Exception as err:
                        print("signup failed:", err)
                        st.error("The database could not be reached. Please try again in a moment.")
            if not emailing:
                st.warning("Email codes are not switched on for this server, so accounts are created without email "
                           "verification and a recovery code is used instead.")
            st.caption("Passwords are stored only as salted hashes. Please do not reuse an important password.")
        with t_guest:
            st.write("Try MindWell without an account. Nothing is saved once you close the page, and the progress "
                     "tab stays locked.")
            if st.button("Continue as guest", key="guest_go", width="stretch"):
                ss.guest, ss.page = True, "app"
                st.rerun()


# ───────────────────────── Sleep schedule and reminders ─────────────────────────
TIMEZONES = ["Asia/Kolkata", "Asia/Dubai", "Asia/Singapore", "Europe/London", "America/New_York",
             "America/Los_Angeles", "Australia/Sydney"]


def _hm(mins):
    mins %= 1440
    return f"{mins // 60:02d}:{mins % 60:02d}"


def _mins(hm):
    h, m = hm.split(":")
    return int(h) * 60 + int(m)


def sleep_times(wake, hours):
    """wake is a datetime.time. Returns clock strings for waking, winding down and bedtime."""
    w = wake.hour * 60 + wake.minute
    bed = w - int(round(hours * 60))
    return {"wake": _hm(w), "bed": _hm(bed), "wind": _hm(bed - 30)}


def _order(items, t):
    """Sort by time of day counted from waking up, so late-night items stay last."""
    w = _mins(t["wake"])
    return sorted(items, key=lambda x: (_mins(x["time"]) - w) % 1440)


def basic_schedule(d, t):
    wake, bed = _mins(t["wake"]), _mins(t["bed"])
    day = (bed - wake) % 1440  # minutes from waking up to bedtime
    L = d["latest"]
    said = " ".join(d["said"]).lower()
    studying = any(w in said for w in ("exam", "study", "college", "assignment", "project", "class", "marks"))
    worried = bool(L and (L["stress"] >= 60 or L["anxiety"] >= 60))
    tired = bool(L and L["energy"] <= 40)
    rows = [(0, "Wake up", "A fixed wake-up time trains your body clock. Open the curtains and drink a glass of water."),
            (30, "Morning light and breakfast", "Ten minutes of daylight early in the day helps you feel sleepy at night.")]
    if studying:
        rows += [(150, "Study block 1 (50 minutes)", "Take on the hardest topic while your mind is fresh, then rest for 10 minutes."),
                 (day - 480, "Last tea or coffee", "Caffeine stays in the body for hours. Stopping here protects tonight's sleep."),
                 (day - 330, "Study block 2 (50 minutes)", "Revise or practise, then take a real break. Stop new topics by dinner.")]
    else:
        rows += [(day - 480, "Last tea or coffee", "Caffeine stays in the body for hours. Stopping here protects tonight's sleep.")]
    rows += [(360, "Walk or movement (20 minutes)", "Gentle exercise lifts energy" + (" and eases stress." if worried else ".")
              if not tired else "Even a slow walk beats resting when energy is low.")]
    if worried:
        rows.append((day - 420, "Five-minute breathing break", "Breathe in for 4, out for 6, ten times. It calms the body's stress response."))
    rows += [(day - 180, "Dinner", "Eat lightly and finish about three hours before bed."),
             (day - 60, "Screens down", "Put the phone away and dim the lights. Bright screens delay sleep."),
             (day - 45, "Write it down", "Jot down tomorrow's worries and tasks so your mind can let go."),
             (day - 30, "Wind down", "Warm shower, stretching or slow breathing. Keep the room cool and dark."),
             (day, "Bedtime", "Lights out. If you are awake after 20 minutes, sit up quietly and try again.")]
    items = [{"time": _hm(wake + o), "title": ti, "why": wy} for o, ti, wy in rows if 0 <= o <= day]
    seen, out = set(), []
    for it in _order(items, t):
        if it["time"] not in seen:
            seen.add(it["time"])
            out.append(it)
    head = ("You mentioned study pressure and stress, so the plan protects focus and wind-down time. "
            if studying and worried else "The plan follows your wake-up time and the sleep you want. ")
    return {"summary": head + "Small fixed times matter more than perfect ones.",
            "items": out, "tips": ["Keep the same wake-up time, even on weekends.",
                                   "Use the bed only for sleep.",
                                   "If sleep problems last more than 3 weeks, speak to a doctor."]}


def _clock(text):
    """Turn '6:30', '6.30 pm' or '22:00' into 'HH:MM', or return None."""
    m = re.search(r"(\d{1,2})\s*[:.]\s*(\d{2})\s*([ap]\.?m\.?)?", str(text).lower())
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2)), m.group(3)
    if ap:
        h = h % 12 + (12 if ap.startswith("p") else 0)
    return f"{h:02d}:{mi:02d}" if h < 24 and mi < 60 else None


def ai_schedule(d, t, language):
    key = get_secret("GEMINI_API_KEY")
    if genai is None:
        raise RuntimeError("The google-genai package is not installed.")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set on the server.")
    facts = {"what_they_said": d["said"], "state": d["latest"], "tests": {k: v["level"] for k, v in d["tests"].items()},
             "checkup": d["checkup"], "sleep_hours_last_night": d["body"]["sleep"], "age": d["age"],
             "habits_done": d["body"]["habits"], "times": t}
    lang = "the language the person used in the chat" if language == "Auto detect" else language
    system = ("You are MindWell, a caring wellness companion (not a doctor). Build ONE daily schedule that fits this "
              "person's real problems from the chat (for example exams, anxiety, low energy, late-night phone use) "
              "and helps them sleep better. Use 24-hour HH:MM times. Include wake-up at times.wake, a wind-down at "
              "times.wind and bedtime at times.bed exactly. Add 5 to 7 other items between them (caffeine cut-off, "
              "meals, movement, study or work blocks, a worry-writing slot, screens off). Each item has a short title "
              "and a one-sentence reason tied to what they said. Never diagnose or prescribe. Write in "
              f"{lang}. Return only JSON: "
              '{"summary":"2 sentences","items":[{"time":"HH:MM","title":"...","why":"..."}],"tips":["...","...","..."]}')
    last = None
    for model, level in (("gemini-3.8-flash", "low"), ("gemini-3.5-flash-lite", "minimal")):
        try:
            cfg = types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                              thinking_config=types.ThinkingConfig(thinking_level=level))
            r = get_client(key, 45000).models.generate_content(
                model=model, contents="Person data:\n" + json.dumps(facts, ensure_ascii=False, default=str), config=cfg)
            data = json.loads(r.text)
            if isinstance(data, list):
                data = {"items": data}
            raw = data.get("items") or data.get("schedule") or []
            items = [{"time": _clock(x.get("time")), "title": str(x.get("title", "")).strip(),
                      "why": str(x.get("why", "")).strip()} for x in raw if isinstance(x, dict)]
            items = [x for x in items if x["time"] and x["title"]]
            if len(items) < 4:
                raise ValueError("unexpected format: too few valid items")
            anchors = {x["time"]: x for x in basic_schedule(d, t)["items"]}
            near = lambda a, b: min((_mins(a) - _mins(b)) % 1440, (_mins(b) - _mins(a)) % 1440) < 20
            items = [x for x in items if not (near(x["time"], t["wind"]) or near(x["time"], t["bed"]))
                     or x["time"] in (t["wind"], t["bed"])]
            by_time = {x["time"]: x for x in items}
            for hm in (t["wake"], t["wind"], t["bed"]):  # the key times always match the chosen sleep window
                if hm in anchors and (hm not in by_time or hm != t["wake"]):
                    by_time[hm] = anchors[hm]
            tips = [str(x) for x in data.get("tips", [])][:4] or basic_schedule(d, t)["tips"]
            return {"summary": str(data.get("summary", "")).strip(), "items": _order(list(by_time.values()), t), "tips": tips}
        except Exception as err:
            last = err
            print(model, "schedule failed:", err)
    raise RuntimeError(f"AI request failed: {last}")


def schedule_ics(t, items):
    day = datetime.now().strftime("%Y%m%d")
    esc = lambda s: str(s).replace("\\", "").replace(";", ",").replace("\n", " ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//MindWell//Sleep//EN", "CALSCALE:GREGORIAN"]
    pick = {t["wake"]: "Wake up", t["wind"]: "Wind down: start getting ready for sleep", t["bed"]: "Bedtime: lights out"}
    for hm, title in pick.items():
        why = next((x["why"] for x in items if x["time"] == hm), "")
        lines += ["BEGIN:VEVENT", f"UID:mindwell-{hm.replace(':', '')}@mindwell", f"DTSTAMP:{day}T000000Z",
                  f"DTSTART:{day}T{hm.replace(':', '')}00", "DURATION:PT15M", "RRULE:FREQ=DAILY",
                  f"SUMMARY:{esc(title)}", f"DESCRIPTION:{esc(why)}", "BEGIN:VALARM", "TRIGGER:PT0M", "ACTION:DISPLAY",
                  f"DESCRIPTION:{esc(title)}", "END:VALARM", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def set_reminder(uid, on, wind, tz, msg):
    run("update users set remind_on=?, remind_time=?, remind_tz=?, remind_msg=?, last_reminded=null where id=?",
        (1 if on else 0, wind, tz, msg, uid))


def get_reminder(uid):
    return run("select remind_on, remind_time, remind_tz from users where id=?", (uid,), "one") or {}


# ───────────────────────── State ─────────────────────────
for key, default in {"messages": [], "analysis": [], "tests": {}, "crisis": False,
                     "speak": None, "last_reply": None, "error": None, "audio_round": 0, "page": "intro", "user": None, "guest": False, "history": [], "lang": "Auto detect", "voice": False,
                     "sl_wake": dtime(6, 30), "sl_hours": 8.0, "sl_zone": "Asia/Kolkata", "p_sleep": 7.0, "p_water": 6, "p_exercise": 0, "p_caffeine": 1, "p_social": 2}.items():
    st.session_state.setdefault(key, default)

# keep sidebar choices when moving between pages
st.session_state.lang = st.session_state.lang
st.session_state.voice = st.session_state.voice
for _k in PROFILE_KEYS + ['sl_wake', 'sl_hours', 'sl_zone']:
    if _k in st.session_state:
        st.session_state[_k] = st.session_state[_k]

if st.session_state.get("admin"):
    admin_page()
    st.stop()
if st.session_state.page == "intro":
    intro_page()
    st.stop()
if st.session_state.page == "auth" or not (st.session_state.user or st.session_state.guest):
    st.session_state.page = "auth"
    auth_page()
    st.stop()

# ───────────────────────── Sidebar ─────────────────────────
with st.sidebar:
    st.markdown("## 🔮 MindWell")
    st.button("🏠 Introduction", on_click=go, args=("intro",), width="stretch")
    _u = st.session_state.user
    if _u:
        st.markdown(f"👤 **{html.escape(_u['name'])}**  \n<small>{html.escape(_u['username'])}</small>", unsafe_allow_html=True)
        if st.button("💾 Save this session", use_container_width=True, key="save_now"):
            st.toast("Saved to your account." if save_current_session() else "Talk a little first, then save.")
        st.button("🚪 Log out", on_click=logout, use_container_width=True, key="logout_btn")
    else:
        st.markdown("👤 Guest mode (nothing is saved)")
        st.button("🔐 Log in / Sign up", on_click=go, args=("auth",), use_container_width=True, key="side_login")
    choice = st.selectbox("🌐 Language", list(LANGUAGES), key="lang")
    if choice == "Other (type below)":
        choice = st.text_input("Language name", placeholder="e.g. Konkani").strip() or "Auto detect"
    voice_reply = st.toggle("🔊 Read replies aloud", key="voice")
    if genai and get_secret("GEMINI_API_KEY"):
        st.markdown("🟢 API key found")
        if st.button("⚡ Test AI speed", use_container_width=True):
            try:
                with st.spinner("Testing..."):
                    ask_ai([], "Hello", None, "English")
                st.success(f"Working: {st.session_state.model}, "
                           f"{st.session_state.seconds:.1f} s")
            except RuntimeError as err:
                print(err)
                st.error(explain(err))
    else:
        st.markdown("🟠 Basic mode: " + explain("not installed" if genai is None else "not set"))
    st.markdown("### 🆘 Help in India")
    st.markdown("Tele-MANAS: **14416** (free, 24x7)\n\nEmergency: **112**")
    if st.button("🗑️ Clear session", use_container_width=True):
        nonce = st.session_state.get("nonce", 0) + 1
        keep = {k: st.session_state.get(k) for k in ("user", "guest", "history")}
        st.session_state.clear()
        st.session_state.update(keep)
        st.session_state.nonce = nonce
        st.session_state.page = "app"
        if keep["user"]:
            st.session_state.p_name = keep["user"]["name"]
        st.rerun()

# ───────────────────────── Main ─────────────────────────
hero()
st.caption("MindWell is an AI, not a licensed psychologist. Scores are estimates, not a diagnosis. "
           "Messages and voice are sent to Google's Gemini API to generate replies.")

crisis_slot = st.empty()  # fixed position, so tabs do not reset

chat_tab, score_tab, body_tab, test_tab, report_tab, sleep_tab, progress_tab, learn_tab, calm_tab = st.tabs(
    ["💬 Talk", "📊 Scorecard", "🧬 Body & brain", "📝 Self-tests", "🩺 Check-up & report", "🌙 Sleep", "📈 My progress", "📚 Learn", "🫁 Calm corner"])

with chat_tab:
    left, right = st.columns([2.3, 1])
    with left:
        box = st.container(height=430)
        with box:
            if not st.session_state.messages:
                st.chat_message("assistant", avatar="🔮").markdown(
                    (f"Welcome back, {st.session_state.user['name']}. " if st.session_state.user and st.session_state.history else
                     f"Hello {st.session_state.user['name']}. " if st.session_state.user else "Hello. ") +
                    "I'm here to listen. How are you feeling today?\n\n"
                    "नमस्ते · नमस्कार · வணக்கம்")
            for m in st.session_state.messages:
                st.chat_message(m["role"], avatar="🔮" if m["role"] == "assistant" else "🙂") \
                  .markdown(m["content"])
        if st.session_state.error:
            st.warning(st.session_state.error)
        if st.session_state.last_reply and st.button("🔊 Play last reply"):
            st.session_state.speak = st.session_state.last_reply
            st.session_state.play_now = True
        st.pills("Quick start: tap a feeling", list(QUICK), key="pill", on_change=pick_quick)
        typed = st.chat_input("Type in any language...") or st.session_state.pop("quick", None)
        recording = st.audio_input("🎙️ Or speak to me",
                                   key=f"mic{st.session_state.audio_round}")
        send_voice = recording is not None and st.button("Send voice message")
        if typed or send_voice:
            st.session_state.error = None
            with box:
                st.chat_message("user", avatar="🙂").markdown(typed or "🎙️ Voice message")
            if typed:
                with box:
                    handle_message(text=typed, language=choice)
            else:
                with box:
                    done = handle_message(audio=recording.getvalue(), language=choice)
                st.session_state.audio_round += int(done)
            st.rerun()

    with right:
        st.subheader("Your state")
        if st.session_state.analysis:
            now = st.session_state.analysis[-1]
            well = wellness_score(now)
            colour = ("#ff5d73" if now["risk"] == "high" else
                      "#2ef2d0" if well >= 65 else "#ff9f45")
            card("You seem", now["state"], colour)
            st.markdown(f'<div class="ring" style="--p:{well};--c:{colour}"><div><b>{well}</b>'
                        '<span>wellness / 100</span></div></div>', unsafe_allow_html=True)
            if now["suggestions"]:
                st.markdown("**Try this**")
                for s in now["suggestions"]:
                    st.markdown(f"- {s}")
        else:
            st.info("Share something and your state will appear here.")

with score_tab:
    if not st.session_state.analysis:
        st.info("Your scorecard fills up once you share how you feel in the Talk tab.")
        for n, r in st.session_state.tests.items():
            card(f"{n} result", f"{r['score']} · {r['level']}", "#ff4d9d")
    else:
        latest = st.session_state.analysis[-1]
        previous = st.session_state.analysis[-2] if len(st.session_state.analysis) > 1 else None
        for col, (k, label, color, good_high) in zip(st.columns(4), SCORES):
            with col:
                card(label, latest[k], color, latest[k])
                if previous:
                    change = latest[k] - previous[k]
                    if change:
                        better = (change > 0) == good_high
                        st.caption(f"{'✅' if better else '⚠️'} {change:+d} since last message")
        df = pd.DataFrame(st.session_state.analysis)
        df["wellness"] = df.apply(wellness_score, axis=1)
        df.index = range(1, len(df) + 1)
        if len(df) > 1:
            st.subheader("Trend through this session")
            st.line_chart(df[["wellness", "mood", "stress", "anxiety", "energy"]],
                          color=["#ff4d9d", "#2ef2d0", "#ff9f45", "#b39bff", "#ffd84d"])
        else:
            st.info("Send one more message to see your trend chart.")
        report = ["MINDWELL SESSION REPORT", datetime.now().strftime("%d %b %Y %H:%M"),
                  "AI estimates, not a diagnosis.", "",
                  f"State: {latest['state']}", f"Wellness: {wellness_score(latest)}/100"]
        report += [f"{label.split(' ', 1)[1]}: {latest[k]}/100" for k, label, *_ in SCORES]
        report += [f"{n}: {r['score']} ({r['level']})" for n, r in st.session_state.tests.items()]
        st.download_button("⬇️ Download report", "\n".join(report), "mindwell_report.txt")

with test_tab:
    st.caption("Standard screening questionnaires (shown in English).")
    which = st.radio("Choose a test", ["PHQ-9", "GAD-7"], horizontal=True,
                     captions=["Low mood", "Anxiety"])
    questionnaire(which, PHQ9 if which == "PHQ-9" else GAD7)

with body_tab:
    st.markdown(BODY_CSS, unsafe_allow_html=True)
    inputs_col, view_col = st.columns([1, 1.5])
    with inputs_col:
        st.subheader("Your day")
        st.text_input("Name (shown on your report)", key="p_name")
        st.number_input("Age", 5, 100, value=None, key="p_age")
        st.slider("😴 Sleep last night (hours)", 0.0, 12.0, step=0.5, key="p_sleep")
        st.slider("💧 Water (glasses)", 0, 15, key="p_water")
        st.slider("🏃 Exercise today (minutes)", 0, 120, step=5, key="p_exercise")
        st.slider("☕ Tea or coffee (cups)", 0, 8, key="p_caffeine")
        st.slider("🫂 Time with people you like (0 none, 5 a lot)", 0, 5, key="p_social")
        st.markdown("**Today's habits**")
        for k, lab in HABITS:
            st.checkbox(lab, key=f"h_{k}")
        st.markdown("**Measure your pulse**")
        st.iframe(PULSE_TOOL, height=270)
        st.number_input("Heartbeats counted in 30 seconds", 10, 150, value=None, key="p_pulse")
    with view_col:
        b_now = body_inputs()
        est_now = estimate_body(b_now, st.session_state.analysis[-1] if st.session_state.analysis else None)
        st.subheader("Brain and body chemistry")
        st.caption("Estimated from your chat, sleep, activity and habits. This is not a lab measurement: "
                   "real cortisol needs a saliva or blood test.")
        if not est_now["has_chat"]:
            st.info("Chat with MindWell in the Talk tab to make these estimates more personal.")
        st.markdown(gauges_html(est_now), unsafe_allow_html=True)
        if est_now["bpm"]:
            st.markdown(f"**Pulse:** {est_now['pulse_note']}")
        st.subheader("Your cortisol rhythm today")
        st.altair_chart(rhythm_chart(est_now["c"]["cortisol"]), width="stretch")
        st.caption("Cortisol normally peaks about 30 to 45 minutes after waking and falls through the day. "
                   "Your line is scaled by your estimated stress.")
        for key, meta in CHEMS.items():
            v = est_now["c"][key]
            label, _ = level_of(key, v)
            with st.expander(f"{meta['icon']} {meta['label']}: {v}/100 · {label}"):
                st.write(meta["role"])
                need_fix = v > 65 if key == "cortisol" else v < 45
                st.markdown(f"**{'What helps' if need_fix else 'Keep it up'}:** "
                            f"{(meta['high'] if key == 'cortisol' else meta['low']) if need_fix else (meta['low'] if key == 'cortisol' else meta['high'])}")

with report_tab:
    ss = st.session_state
    cu_state = ss.get("checkup")
    n_user_msgs = sum(1 for m in ss.messages if m["role"] == "user")
    stage = 3 if ("narrative" in ss and cu_state and cu_state.get("done")) else 2 if (cu_state and cu_state.get("questions")) else 1
    st.subheader("Check-up and your analysis")
    stepper(stage)
    if stage == 1:
        st.write("After you have talked for a bit, MindWell asks you **5 short questions** about what you shared, "
                 "then writes your full analysis.")
        if n_user_msgs < 2:
            st.info(f"Send at least 2 messages in the Talk tab first. You have sent {n_user_msgs}.")
        if st.button("🩺 I'm ready: ask me 5 questions", key="start_cu", disabled=n_user_msgs < 2, width="stretch"):
            with st.spinner("Preparing questions based on what you told me..."):
                try:
                    qs, note = ai_questions(choice), ""
                except RuntimeError as err:
                    print(err)
                    qs, note = FALLBACK_QS, "Standard questions are shown because the AI was unavailable. " + explain(err)
            ss.checkup = {"questions": qs, "note": note, "done": False}
            st.rerun()
        if st.button("Skip the questions and make my report", key="skip_cu"):
            ss.checkup = {"done": True, "skipped": True}
            ss.pop("checkup_result", None)
            run_analysis()
            st.rerun()
    elif stage == 2:
        if cu_state.get("note"):
            st.warning(cu_state["note"])
        st.write("Answer all 5. There are no right or wrong answers.")
        with st.form(f"cu_form_{ss.get('nonce', 0)}"):
            picks = [st.radio(f"{i}. {q['q']}", q["options"], index=None, key=f"cu{ss.get('nonce', 0)}_{i}")
                     for i, q in enumerate(cu_state["questions"], 1)]
            send = st.form_submit_button("Get my analysis", width="stretch")
        if send:
            if None in picks:
                st.warning("Please answer all 5 questions.")
            else:
                idx = [q["options"].index(a) for q, a in zip(cu_state["questions"], picks)]
                total = sum(idx)
                ss.checkup_result = {"qa": [{"q": q["q"], "a": a, "idx": i} for q, a, i in
                                            zip(cu_state["questions"], picks, idx)],
                                     "score": total, "max": 15, "level": checkup_level(total)}
                cu_state["done"] = True
                run_analysis()
                st.rerun()
        if st.button("← Back", key="cu_back"):
            ss.pop("checkup", None)
            st.rerun()
    else:
        show_analysis()

with sleep_tab:
    ss = st.session_state
    st.subheader("🌙 Sleep schedule and bedtime reminder")
    st.caption("MindWell builds a daily plan from what you shared, then reminds you when it is time to wind down.")
    c1, c2, c3 = st.columns(3)
    wake_t = c1.time_input("I wake up at", key="sl_wake", step=900)
    hours = c2.slider("Sleep I want (hours)", 5.0, 10.0, step=0.5, key="sl_hours")
    zone = c3.selectbox("Time zone", TIMEZONES, key="sl_zone")
    tm = sleep_times(wake_t, hours)
    k = st.columns(3)
    k[0].metric("Wind down", tm["wind"])
    k[1].metric("Bedtime", tm["bed"])
    k[2].metric("Wake up", tm["wake"])
    if sum(1 for m in ss.messages if m["role"] == "user") < 2:
        st.info("Talk to MindWell for a few messages first, so the schedule fits your real problems. "
                "You can still make a basic one now.")
    if st.button("✨ Make my personalised schedule", key="mk_sched", width="stretch"):
        d_now = build_report_data()
        with st.spinner("Building your schedule..."):
            try:
                ss.schedule, ss.schedule_note = ai_schedule(d_now, tm, choice), ""
            except RuntimeError as err:
                print(err)
                ss.schedule = basic_schedule(d_now, tm)
                ss.schedule_note = "Made with MindWell's built-in rules because the AI was unavailable. " + explain(err)
        ss.schedule_times = dict(tm)
    sched = ss.get("schedule")
    if sched:
        if ss.get("schedule_note"):
            st.warning(ss.schedule_note)
        if ss.get("schedule_times") != tm:
            st.caption("You changed the times. Press the button again to rebuild the plan.")
        st.write(sched["summary"])
        for it in sched["items"]:
            key_time = it["time"] in (tm["wind"], tm["bed"])
            st.markdown(f"**{it['time']}**  ·  {'🌙 ' if key_time else ''}**{it['title']}**  \n{it['why']}")
        st.markdown("**Good to remember**\n" + "\n".join(f"- {x}" for x in sched["tips"]))
        st.download_button("📅 Add bedtime alarms to my phone calendar", schedule_ics(tm, sched["items"]),
                           "MindWell_sleep.ics", "text/calendar", key="dl_ics",
                           help="Opens in Google, Apple or Outlook Calendar and repeats every day.")
        st.markdown("#### 📧 Email me a reminder")
        u = ss.get("user")
        if not u:
            st.info("Log in to get a daily email at your wind-down time. The calendar alarm above works for everyone.")
        elif not mail_ready():
            st.info("Email reminders are not switched on for this server yet. Use the calendar alarm above.")
        else:
            cur = get_reminder(u["id"]) if "sl_email_loaded" not in ss else {}
            if cur:
                ss.sl_email, ss.sl_email_loaded = bool(cur.get("remind_on")), True
            want = st.checkbox(f"Email me every day at {tm['wind']} ({zone})", key="sl_email")
            if st.button("Save reminder", key="save_rem"):
                first = [x for x in sched["items"] if x["time"] in (tm["wind"], tm["bed"])]
                msg = " ".join(f"{x['title']}: {x['why']}" for x in first)
                set_reminder(u["id"], want, tm["wind"], zone, msg)
                st.success(f"Reminder saved for {tm['wind']} every day." if want else "Email reminder turned off.")
            if not PG:
                st.caption("Note: daily emails need the online database to be set up by the admin.")

with progress_tab:
    ss = st.session_state
    u = ss.get("user")
    if not u:
        st.subheader("My progress")
        st.info("Create a free account to save your check-ups and watch your wellness change over time. "
                "Guests are not saved.")
        st.button("🔐 Log in or sign up", on_click=go, args=("auth",), key="prog_login")
    else:
        rows = ss.get("history", [])
        st.subheader(f"{u['name']}'s progress")
        if not rows:
            st.info("Nothing saved yet. Finish a check-up in the Check-up tab, or press Save this session in the sidebar.")
        else:
            df = pd.DataFrame([{"Session": i, "Date": r["created"][:16].replace("T", " "), "State": r["state"],
                                "Wellness": r["wellness"], "Check-up": (checkup_level(r["checkup_score"])
                                if r["checkup_score"] is not None else "n/a"), "Safety": r["risk"]}
                               for i, r in enumerate(rows, 1)])
            m1, m2, m3 = st.columns(3)
            m1.metric("Sessions saved", len(df))
            m2.metric("Latest wellness", df["Wellness"].iloc[-1],
                      int(df["Wellness"].iloc[-1] - df["Wellness"].iloc[-2]) if len(df) > 1 else None)
            m3.metric("Average wellness", round(df["Wellness"].mean()))
            if len(df) > 1:
                st.line_chart(df.set_index("Session")["Wellness"], color="#ff4d9d")
            else:
                st.caption("Save one more session to see your trend line.")
            st.dataframe(df.drop(columns="Session"), hide_index=True, width="stretch")
            for r in reversed(rows[-5:]):
                nar = r["data"].get("narrative") or {}
                with st.expander(f"{r['created'][:10]} · {r['state']} · wellness {r['wellness']}"):
                    st.write(nar.get("overview", "No written analysis saved."))
                    for t in (nar.get("plan_short") or []):
                        st.markdown(f"- {t}")
        st.markdown("### Your data")
        st.caption("MindWell saves summaries (scores, answers, analysis), not your chat text.")
        export = json.dumps({"user": {"name": u["name"], "username": u["username"]}, "sessions": rows},
                            ensure_ascii=False, indent=2, default=str)
        st.download_button("⬇️ Download all my data", export, "MindWell_my_data.json", "application/json", key="dl_data")
        with st.expander("Change my password"):
            if not mail_ready():
                st.info("Changing the password by email code is not switched on for this server yet.")
            else:
                if st.button("📧 Email me a 6-digit code", key="cp_send"):
                    err = send_code(u["username"], "reset")
                    (st.error if err else st.success)(err or f"A code was sent to {u['username']}.")
                with st.form("cp_form"):
                    cp_code = st.text_input("6-digit code", max_chars=6, key="cp_code")
                    cp_new = st.text_input("New password (8 or more characters)", type="password", key="cp_new")
                    cp_go = st.form_submit_button("Change password")
                if cp_go:
                    err = reset_with_code(u["username"], cp_code, cp_new)
                    (st.error if err else st.success)(err or "Password changed.")
        with st.expander("Delete my account"):
            sure = st.checkbox("I understand this permanently deletes my account and every saved session.", key="del_ok")
            if st.button("Delete my account now", disabled=not sure, key="del_go"):
                delete_user(u["id"])
                logout()
                st.rerun()

with learn_tab:
    st.subheader("Learn and get help")
    st.caption("Plain-language guides. They support you but do not replace a professional.")
    for title, intro_, tips, seek in LEARN:
        with st.expander(title):
            st.write(intro_)
            st.markdown("**What helps**\n" + "\n".join(f"- {t}" for t in tips))
            st.markdown(f"**Talk to a professional if:** {seek}")
    st.subheader("Helplines in India")
    st.table(pd.DataFrame(HELPLINES, columns=["Service", "Number", "When"]).set_index("Service"))
    st.caption("Numbers can change. Check the official website if a call does not connect.")
    st.markdown("**Finding a professional:** ask your college counsellor or family doctor, use the district "
                "mental health programme at your nearest government hospital, or ask Tele-MANAS (14416) to "
                "connect you to a local service.")

with calm_tab:
    st.subheader("Box breathing: 4 · 4 · 4 · 4")
    st.iframe("""
    <style>
    body{display:flex;justify-content:center;align-items:center;height:300px;margin:0;font-family:sans-serif}
    #c{width:130px;height:130px;border-radius:50%;display:flex;align-items:center;justify-content:center;
    color:#fff;font-weight:700;background:linear-gradient(135deg,#2ef2d0,#ff9f45);
    animation:b 16s ease-in-out infinite}
    @keyframes b{0%{transform:scale(1)}25%,50%{transform:scale(1.8)}75%,100%{transform:scale(1)}}
    </style><div id="c">Inhale</div>
    <script>const s=["Inhale","Hold","Exhale","Hold"],t=Date.now();
    setInterval(()=>c.textContent=s[Math.floor((Date.now()-t)/4000)%4],200);</script>
    """, height=310)
    st.markdown("**5-4-3-2-1 grounding:** notice 5 things you see, 4 you can touch, "
                "3 you hear, 2 you smell and 1 you taste.")

if st.session_state.speak:
    play_now = st.session_state.pop("play_now", False)
    if voice_reply or play_now:
        speak(*st.session_state.speak)
    st.session_state.speak = None

# drawn last so it reflects anything that happened during this run
if st.session_state.crisis:
    with crisis_slot.container():
        st.markdown('<div class="crisis"><b>You deserve support right now.</b><br>'
                    '<span>Call Tele-MANAS <b>14416</b> or emergency <b>112</b> (India), '
                    'or your local emergency number. Please tell someone you trust and stay with them.'
                    '</span></div>', unsafe_allow_html=True)
