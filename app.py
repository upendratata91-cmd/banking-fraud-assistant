from flask import Flask, request, render_template_string
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import re, sqlite3, uuid, os

app = Flask(__name__)
DB = "/tmp/tickets.db"

def init_db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS tickets(id TEXT, team TEXT, priority TEXT, category TEXT, sentiment TEXT, masked TEXT)")
    con.commit(); con.close()
init_db()

# ---------- ML: Fraud Classification (TF-IDF) ----------
fraud_data = [
 ("your account blocked share otp urgently",1),("send otp to verify account",1),
 ("click link and enter pin immediately",1),("you won lottery send bank details",1),
 ("share cvv to refund money",1),("update kyc click this link now",1),
 ("your card will be blocked enter password",1),("transfer money to claim prize",1),
 ("what is my account balance",0),("how to block my lost card",0),
 ("bank branch timings please",0),("how to open savings account",0),
 ("interest rate for home loan",0),("my salary credited thank you",0),
 ("how to change mobile number",0),("atm near me please",0),
]
vec = TfidfVectorizer(ngram_range=(1,2))
X = vec.fit_transform([t for t,_ in fraud_data])
clf = LogisticRegression(max_iter=1000).fit(X,[y for _,y in fraud_data])

# ---------- NER: Entity Extraction ----------
def extract_entities(text):
    e = {}
    m = re.search(r'(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)|([\d,]+)\s*(?:rupees|rs)', text, re.I)
    if m: e["Amount"] = "Rs " + (m.group(1) or m.group(2))
    m = re.search(r'\b[6-9]\d{9}\b', text)
    if m: e["Phone"] = m.group()
    m = re.search(r'\b[\w.-]+@[a-zA-Z]{2,}\b', text)
    if m: e["UPI/Email"] = m.group()
    m = re.search(r'\b\d{9,18}\b', text)
    if m and m.group() != e.get("Phone"): e["Account"] = m.group()
    m = re.search(r'card\s*(?:ending|no\.?|number)?\s*(\d{4})\b', text, re.I)
    if m: e["Card Last 4"] = m.group(1)
    m = re.search(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b', text)
    if m: e["Date"] = m.group()
    return e

def mask(text):
    text = re.sub(r'\b(\d{4})\d+(\d{4})\b', r'\1****\2', text)   # account/card
    text = re.sub(r'\b([6-9]\d{2})\d{4}(\d{3})\b', r'\1****\2', text)  # phone
    text = re.sub(r'\botp\s*\d+\b', 'otp ****', text, flags=re.I)
    return text

# ---------- Sentiment ----------
def sentiment(text):
    t = text.lower()
    neg = ["angry","worst","fraud","lost","stolen","blocked","urgent","complaint","bad","not working","failed","cheated"]
    pos = ["thank","good","great","happy","excellent","please help"]
    n = sum(w in t for w in neg); p = sum(w in t for w in pos)
    return "Negative" if n>p else "Positive" if p>n else "Neutral"

# ---------- Intent + Dialogue ----------
INTENTS = {
 "card_block": (["lost card","block card","card stolen","block my card"], "Card Blocking", "Call 1800-XXX-XXXX or use app > Cards > Block. I created a support case for you."),
 "balance": (["balance","account balance"], "Balance Enquiry", "Check balance in mobile app > Accounts. Never share OTP with anyone."),
 "loan": (["loan","interest rate"], "Loan Enquiry", "Home loan starts at 8.5% p.a. Visit branch with ID and income proof."),
 "kyc": (["kyc","update kyc"], "KYC", "Complete KYC only in official app or branch. Bank never sends KYC links by SMS."),
 "complaint": (["complaint","not working","failed","cheated"], "Complaint", "Sorry for the trouble. Your complaint is routed to support team."),
}
def detect_intent(text):
    t = text.lower()
    for k,(keys,cat,reply) in INTENTS.items():
        if any(w in t for w in keys): return cat, reply
    return "General Query", "I can help with card block, balance, loan, KYC and complaints."

def route(risk, category):
    if risk == "HIGH": return "Fraud Team", "P1 - Urgent"
    if category in ["Card Blocking","Complaint"]: return "Support Team", "P2 - High"
    return "General Support", "P3 - Normal"

HTML = """
<h1>Online Banking Support & Fraud Query Assistant</h1>
<p>Text Classification | NER | Sentiment | Dialogue Flow | Privacy Masking | Ticket Routing</p>
<form method="post">
 <textarea name="message" rows="4" cols="60" placeholder="Ex: I lost my card ending 4321, Rs 25000 debited, call 9876543210">{{msg}}</textarea><br><br>
 <button type="submit">Analyze & Create Ticket</button>
</form>
{% if r %}
<hr>
<p><b>Classification:</b> {{r.label}} | <b>Risk:</b> {{r.risk}} | <b>Fraud Probability:</b> {{r.prob}}%</p>
<p><b>Category:</b> {{r.category}} | <b>Sentiment:</b> {{r.sentiment}}</p>
<p><b>Entities (NER):</b> {{r.entities}}</p>
<p><b>Privacy Masked Text:</b> {{r.masked}}</p>
<p><b>Assistant:</b> {{r.reply}}</p>
<p><b>Ticket:</b> {{r.ticket}} | <b>Routed To:</b> {{r.team}} | <b>Priority:</b> {{r.priority}} | <b>Saved in SQLite</b></p>
{% endif %}
"""

@app.route("/", methods=["GET","POST"])
def home():
    r, msg = None, ""
    if request.method == "POST":
        msg = request.form["message"]
                         ;prob=float(clf.predict_proba(vec.transform([msg]))[0][1])
        label = ("FRAUD" if prob >= 0.5 else"SAFE")
        risk = ("HIGH" if prob >= 0.7 else "MEDIUM" if prob >= 0.4 else "LOW")
        category, reply = detect_intent(msg)
        sent, entities, masked = sentiment(msg), extract_entities(msg), mask(msg)
        team, priority = route(risk, category)
        ticket = "TKT-" + uuid.uuid4().hex[:6].upper()
        con = sqlite3.connect(DB)
        con.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?)",(ticket,team,priority,category,sent,masked))
        con.commit(); con.close()
        r = dict(label=label,risk=risk,prob=round(prob*100,1),category=category,sentiment=sent,entities=entities or "None found",masked=masked,reply=reply,ticket=ticket,team=team,priority=priority)
    return render_template_string(HTML, r=r, msg=msg)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))