from flask import Flask, request
import sqlite3, re, random, os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

app = Flask(__name__)
texts = ["check my balance","account statement","balance low","upi payment failed","money deducted","transaction failed refund","otp asked unknown person","account hacked fraud","suspicious transaction","card blocked","lost debit card","atm card not working","loan status","home loan interest","personal loan"]
labels = ["Account","Account","Account","Transaction","Transaction","Transaction","Fraud","Fraud","Fraud","Card","Card","Card","Loan","Loan","Loan"]
vectorizer = TfidfVectorizer()
model = MultinomialNB()
model.fit(vectorizer.fit_transform(texts), labels)
conn = sqlite3.connect("bank.db", check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS tickets (id TEXT, message TEXT, category TEXT, risk INTEGER, team TEXT)")
conn.commit()

def analyze(msg):
    category = model.predict(vectorizer.transform([msg]))[0]
    bad = ["otp","pin","password","blocked","urgent","hacked","fraud","unknown","share","click"]
    risk = min(sum(18 for w in bad if w in msg.lower()), 100)
    if category == "Fraud":
        risk = max(risk, 75)
    amount = re.findall(r"(?:rs\.?|₹)\s?([\d,]+)", msg.lower())
    upi = re.findall(r"[\w.-]+@[\w]+", msg)
    account = re.findall(r"\b\d{9,18}\b", msg)
    date = re.findall(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", msg)
    team = "Fraud Team" if risk >= 40 else "Customer Support Team"
    ticket = "TKT" + str(random.randint(1000,9999))
    conn.execute("INSERT INTO tickets VALUES (?,?,?,?,?)", (ticket,msg,category,risk,team))
    conn.commit()
    return category, risk, amount, upi, account, date, team, ticket

@app.route("/", methods=["GET","POST"])
def home():
    result = ""
    msg = ""
    if request.method == "POST":
        msg = request.form["message"]
        category, risk, amount, upi, account, date, team, ticket = analyze(msg)
        status = "Suspicious" if risk >= 40 else "Safe"
        color = "#dc2626" if risk >= 40 else "#16a34a"
        result = f"<div class='result'><h3 style='color:{color}'>{status} - Risk Score: {risk}%</h3><p><b>Category:</b> {category}</p><p><b>Amount:</b> {amount[0] if amount else 'Not found'}</p><p><b>UPI ID:</b> {upi[0] if upi else 'Not found'}</p><p><b>Account:</b> {account[0] if account else 'Not found'}</p><p><b>Date:</b> {date[0] if date else 'Not found'}</p><p><b>Ticket ID:</b> {ticket}</p><p><b>Routed To:</b> {team}</p></div>"
    return f"""
    <html><head><title>Banking Fraud Assistant</title><style>
    body{{font-family:Arial;background:#eef2ff;margin:0;padding:30px}} h1{{text-align:center;color:#1e3a8a}}
    .wrap{{display:flex;gap:20px;max-width:1100px;margin:auto}} .box{{background:white;padding:25px;border-radius:15px;flex:1;box-shadow:0 4px 15px #ccc}}
    textarea,input{{width:95%;padding:12px;margin:10px 0;border:1px solid #ccc;border-radius:8px}}
    button{{background:#2563eb;color:white;border:0;padding:12px 20px;border-radius:8px;cursor:pointer}}
    .result{{background:#f8fafc;padding:15px;border-radius:10px;margin-top:15px}} #chat{{height:300px;overflow:auto;background:#f8fafc;padding:10px;border-radius:10px}}
    </style></head><body>
    <h1>Online Banking Support & Fraud Query Assistant</h1><div class="wrap">
    <div class="box"><h2>Customer Query Analysis</h2><form method="POST"><textarea name="message" rows="5" placeholder="Enter banking message or query">{msg}</textarea><button type="submit">Analyze</button></form>{result}</div>
    <div class="box"><h2>Support Chatbot</h2><div id="chat"><p><b>Bot:</b> Hello, please tell me your banking problem. I will help you.</p></div><input id="chatInput" placeholder="Type your problem"><button onclick="sendChat()">Send</button></div>
    </div><script>
    function sendChat(){{let input=document.getElementById('chatInput');let text=input.value.toLowerCase();
    let reply='Please enter your query on the left side and click Analyze. A support ticket will be created.';
    if(text.includes('otp')||text.includes('fraud')) reply='Do not share your OTP with anyone. Please analyze the message on the left side, and the ticket will be routed to the Fraud Team.';
    else if(text.includes('upi')||text.includes('transaction')) reply='For a transaction problem, please enter the message with the amount on the left side.';
    else if(text.includes('card')) reply='For a card problem, please contact your bank and block your card immediately.';
    else if(text.includes('balance')) reply='You can check your balance using your bank app or ATM.';
    document.getElementById('chat').innerHTML += '<p><b>You:</b> '+input.value+'</p><p><b>Bot:</b> '+reply+'</p>';input.value='';}}
    </script></body></html>"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))