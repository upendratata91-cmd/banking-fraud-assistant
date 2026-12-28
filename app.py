from flask import Flask, request, render_template_string
import re, os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

app = Flask(__name__)

# Small documented dataset: banking queries with labels
data = [
 ("check my account balance","Balance"),("how much money in my account","Balance"),
 ("show my last transaction","Balance"),("mini statement please","Balance"),
 ("block my debit card","Card Block"),("my card is lost block it","Card Block"),
 ("card stolen please block","Card Block"),("stop my atm card","Card Block"),
 ("share otp to verify kyc","Fraud"),("your account blocked click link","Fraud"),
 ("urgent verify password suspended","Fraud"),("win prize send pin","Fraud"),
 ("someone took money from my account","Fraud"),("fraud transaction happened","Fraud"),
 ("apply for personal loan","Loan"),("home loan interest rate","Loan"),
 ("loan eligibility check","Loan"),("emi amount for loan","Loan"),
 ("open new savings account","Account"),("change my mobile number","Account"),
 ("update address in account","Account"),("net banking login problem","Account"),
]
X=[d[0] for d in data]; y=[d[1] for d in data]
vec=TfidfVectorizer(ngram_range=(1,2))  # Bag of Words + TF-IDF + N-grams
model=LogisticRegression(max_iter=1000)
model.fit(vec.fit_transform(X),y)

def analyze(msg):
    text=msg.lower()
    category=model.predict(vec.transform([text]))[0]
    prob=max(model.predict_proba(vec.transform([text]))[0])*100
    bad=["otp","pin","cvv","password","blocked","urgent","kyc","click","link","verify","suspended","prize","won"]
    found=[w for w in bad if w in text]
    score=min(100,len(found)*20)
    if category=="Fraud": score=max(score,70)
    risk="FRAUD / HIGH RISK" if score>=40 else "SAFE / LOW RISK"
    # Sentiment (lexicon based)
    neg=["angry","worried","scared","lost","stolen","fraud","blocked","urgent","problem","worst"]
    pos=["thank","good","happy","great","please help"]
    sentiment="Negative / Worried" if any(w in text for w in neg) else "Positive" if any(w in text for w in pos) else "Neutral"
    # NER: entity extraction
    amount=re.findall(r"(?:rs\.?|inr|₹)?\s*(\d{3,})",text)
    phone=re.findall(r"\b[6-9]\d{9}\b",msg)
    upi=re.findall(r"[\w.\-]+@[\w]+",msg)
    links=re.findall(r"https?://\S+|www\.\S+",msg)
    # Privacy masking
    masked=re.sub(r"\b\d{9,18}\b","XXXXXX",msg)
    masked=re.sub(r"\b(otp|pin|cvv)\s*\d+\b",r"\1 XXXX",masked,flags=re.I)
    # Routing
    route={"Fraud":"Fraud Investigation Team","Card Block":"Card Support Team","Balance":"Account Support Team","Loan":"Loan Team","Account":"General Banking Support"}[category]
    if score>=40: route="Fraud Investigation Team (Priority)"
    return category,round(prob,1),risk,score,found,sentiment,amount,phone,upi,links,masked,route

HTML="""
<!DOCTYPE html><html><head><title>Online Banking Support & Fraud Query Assistant</title>
<style>
body{font-family:Arial;background:#eef4ff;margin:0;padding:20px}h1{color:#0b3d91}
.main{display:flex;gap:20px;flex-wrap:wrap}.left,.right{background:white;padding:20px;border-radius:15px;flex:1;min-width:280px}
textarea,input{width:95%;padding:12px;margin:8px 0;border:1px solid #aaa;border-radius:8px}
button{background:#075fe0;color:white;border:0;padding:14px;width:100%;border-radius:8px;font-size:18px}
.result{background:#ffecec;color:#b00000;padding:15px;border-radius:10px;margin-top:15px}
.safe{background:#e8f8ec;color:#087f23;padding:15px;border-radius:10px;margin-top:15px}
#chat{height:300px;overflow:auto;border:1px solid #ddd;padding:10px;border-radius:10px}
.bot{background:#eef4ff;padding:8px;margin:6px;border-radius:8px}
.user{background:#075fe0;color:white;padding:8px;margin:6px;border-radius:8px;text-align:right}
</style></head><body>
<h1>Online Banking Support & Fraud Query Assistant</h1>
<p>Classifies banking queries, detects fraud, extracts entities and routes to support.</p>
<div class="main"><div class="left"><h2>Check Banking Query / Message</h2>
<form method="POST"><label>Paste Bank Message or Query</label>
<textarea name="message" rows="5" placeholder="e.g. Your account blocked, share OTP 123456, Rs 25000">{{message}}</textarea>
<label>Enter Amount</label><input type="number" name="amount" placeholder="e.g. 25000" value="{{amount}}">
<button type="submit">Analyze</button></form>
{% if result %}<div class="{{box}}"><h2>{{result}}</h2>
<p><b>Query Category (TF-IDF + ML):</b> {{category}} ({{prob}}%)</p>
<p><b>Risk Score:</b> {{score}} / 100</p>
<p><b>Suspicious Words:</b> {{words}}</p>
<p><b>Sentiment:</b> {{sentiment}}</p>
<p><b>Entities:</b> Amount={{entities_amount}} Phone={{phone}} UPI={{upi}} Link={{links}}</p>
<p><b>Privacy Masked Text:</b> {{masked}}</p>
<p><b>Routed To:</b> {{route}}</p>
<p>Do not click unknown links. Do not share OTP, PIN or CVV.</p></div>{% endif %}
</div><div class="right"><h2>Banking Support Chatbot</h2>
<div id="chat"><div class="bot">Hello, ask me about OTP, card block, balance or fraud.</div></div>
<input id="q" placeholder="Type your message..."><button onclick="send()">Send</button></div></div>
<script>
function send(){let q=document.getElementById('q').value;let c=document.getElementById('chat');
c.innerHTML+='<div class="user">'+q+'</div>';let t=q.toLowerCase();
let a='I routed your query to General Banking Support. Please describe more.';
if(t.includes('otp'))a='No, never share OTP with anyone. Bank will never ask OTP. Routed to Fraud Team.';
else if(t.includes('block')||t.includes('lost'))a='To block card, call bank official number or visit branch. Routed to Card Support Team.';
else if(t.includes('balance'))a='Check balance in bank app, ATM or mini statement. Routed to Account Support.';
else if(t.includes('fraud')||t.includes('money'))a='Do not click links. Report to bank and cyber helpline 1930. Routed to Fraud Team.';
else if(t.includes('loan'))a='Loan eligibility depends on income and credit score. Routed to Loan Team.';
c.innerHTML+='<div class="bot">'+a+'</div>';document.getElementById('q').value='';}
</script></body></html>
"""

@app.route("/",methods=["GET","POST"])
def home():
    d=dict(result="",box="result",category="",prob=0,score=0,words="",sentiment="",entities_amount="",phone="",upi="",links="",masked="",route="",message="",amount="")
    if request.method=="POST":
        msg=request.form.get("message","");amt=request.form.get("amount","")
        cat,prob,risk,score,found,sent,amounts,phone,upi,links,masked,route=analyze(msg)
        if amt and int(amt)>=50000: score=min(100,score+20)
        d.update(result=risk,box="result" if score>=40 else "safe",category=cat,prob=prob,score=score,
        words=", ".join(found) if found else "None",sentiment=sent,
        entities_amount=amounts or amt or "None",phone=phone or "None",upi=upi or "None",
        links=links or "None",masked=masked,route=route,message=msg,amount=amt)
    return render_template_string(HTML,**d)

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))