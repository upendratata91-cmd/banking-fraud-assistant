from flask import Flask, request, render_template_string
import os
app = Flask(__name__)
HTML = """
<!DOCTYPE html><html><head><title>Banking Fraud Assistant</title>
<style>
body{font-family:Arial;background:#eef4ff;margin:0;padding:20px}
h1{color:#0b3d91}.main{display:flex;gap:20px;flex-wrap:wrap}
.left,.right{background:white;padding:20px;border-radius:15px;flex:1;min-width:280px}
textarea,input{width:95%;padding:12px;margin:8px 0;border:1px solid #aaa;border-radius:8px}
button{background:#075fe0;color:white;border:0;padding:14px;width:100%;border-radius:8px;font-size:18px}
.result{background:#ffecec;color:#b00000;padding:15px;border-radius:10px;margin-top:15px}
.safe{background:#e8f8ec;color:#087f23;padding:15px;border-radius:10px;margin-top:15px}
#chat{height:300px;overflow:auto;border:1px solid #ddd;padding:10px;border-radius:10px}
.bot{background:#eef4ff;padding:8px;margin:6px;border-radius:8px}
.user{background:#075fe0;color:white;padding:8px;margin:6px;border-radius:8px;text-align:right}
</style></head><body>
<h1>Banking Fraud Assistant</h1><p>Stay safe. Check suspicious messages in seconds.</p>
<div class="main"><div class="left"><h2>Check a Bank Message for Fraud</h2>
<form method="POST"><label>Paste Bank Message</label>
<textarea name="message" rows="5" placeholder="Paste SMS, WhatsApp or UPI message">{{message}}</textarea>
<label>Enter Amount</label><input type="number" name="amount" placeholder="e.g. 25000" value="{{amount}}">
<button type="submit">Check Fraud</button></form>
{% if result %}<div class="{{box}}"><h2>{{result}}</h2>
<p><b>Risk Score:</b> {{score}} / 100</p><p><b>Suspicious Words:</b> {{words}}</p>
<p><b>Amount:</b> Rs. {{amount}}</p><p>Do not click the link. Do not share OTP, PIN or CVV.</p></div>{% endif %}
</div><div class="right"><h2>Fraud Assistant Chatbot</h2>
<div id="chat"><div class="bot">Hello, ask me anything about fraud.</div></div>
<input id="q" placeholder="Type your message..."><button onclick="send()">Send</button></div></div>
<script>
function send(){let q=document.getElementById('q').value;let c=document.getElementById('chat');
c.innerHTML+='<div class="user">'+q+'</div>';
let a='Please do not share OTP, PIN or password with anyone.';let t=q.toLowerCase();
if(t.includes('otp'))a='No, never share OTP with anyone. Bank will never ask OTP.';
else if(t.includes('link'))a='Do not click unknown links. Open bank app directly.';
else if(t.includes('block'))a='Call your bank official number or visit branch to block card.';
c.innerHTML+='<div class="bot">'+a+'</div>';document.getElementById('q').value='';}
</script></body></html>
"""
@app.route("/", methods=["GET","POST"])
def home():
    result="";box="result";score=0;words="";message="";amount=""
    if request.method=="POST":
        message=request.form.get("message","");amount=request.form.get("amount","")
        bad=["otp","pin","blocked","urgent","kyc","click","link","verify","suspended","password"]
        found=[w for w in bad if w in message.lower()]
        score=min(100,len(found)*20)
        if amount and int(amount)>=50000: score=min(100,score+20)
        words=", ".join(found) if found else "None"
        result="FRAUD / HIGH RISK" if score>=40 else "SAFE / LOW RISK"
        box="result" if score>=40 else "safe"
    return render_template_string(HTML,result=result,box=box,score=score,words=words,message=message,amount=amount)
if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))