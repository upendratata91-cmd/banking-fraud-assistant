from flask import Flask, request
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import os
app = Flask(__name__)
texts = ["share otp click link account blocked","send money win lottery prize","enter pin cvv kyc urgent","hello how are you","meeting tomorrow morning","salary credited your account"]
labels = [1,1,1,0,0,0]
v = TfidfVectorizer()
model = LogisticRegression()
model.fit(v.fit_transform(texts), labels)
@app.route("/", methods=["GET","POST"])
def home():
    result = ""
    if request.method == "POST":
        msg = request.form.get("message","")
        p = round(model.predict_proba(v.transform([msg]))[0][1]*100,2)
        result = f"<h2>{'FRAUD MESSAGE' if p>=50 else 'SAFE MESSAGE'}</h2><p>Fraud chance: {p}%</p>"
    return f"""<html><head><meta name="viewport" content="width=device-width,initial-scale=1"></head>
    <body style="font-family:Arial;background:#0f172a;color:white;text-align:center;padding:25px">
    <h2>Banking Fraud Assistant</h2><p>Paste your message here</p>
    <form method="POST"><textarea name="message" style="width:90%;height:110px"></textarea><br><br>
    <button style="padding:12px 30px;background:#22c55e;color:white;border:0;border-radius:8px">Check</button></form>
    {result}</body></html>"""
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))