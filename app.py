import re
from collections import Counter, defaultdict
from flask import Flask, request
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)
data = [
 ("what is my account balance","Balance"),("check my balance please","Balance"),("how much money in my account","Balance"),
 ("my debit card is blocked","Card"),("card not working at atm","Card"),("i lost my credit card","Card"),
 ("money deducted but transaction failed","Transaction"),("amount debited twice","Transaction"),("payment failed but money cut","Transaction"),
 ("i want a home loan","Loan"),("loan interest rate details","Loan"),("apply for personal loan","Loan"),
 ("someone asked my otp and pin","Fraud"),("unknown person took money from my account","Fraud"),("suspicious call asking password","Fraud"),
 ("how to open new account","Account"),("change my mobile number","Account"),("update address in account","Account"),
]
texts=[x[0] for x in data]; labels=[x[1] for x in data]
vec=TfidfVectorizer(ngram_range=(1,2)); X=vec.fit_transform(texts)
clf=LogisticRegression(max_iter=1000).fit(X,labels)
Xtr,Xte,ytr,yte=train_test_split(X,labels,test_size=0.25,random_state=1)
acc=accuracy_score(yte,LogisticRegression(max_iter=1000).fit(Xtr,ytr).predict(Xte))
faqs=["Check balance using mobile banking or ATM.","Never share OTP PIN or password.","Block a lost card immediately in the app.","Failed transaction money is refunded in 3 to 5 days.","Loan interest depends on credit score."]
faq_vec=TfidfVectorizer().fit(faqs)

def tokens(s): return re.findall(r"[a-z0-9]+",s.lower())

@app.route("/",methods=["GET","POST"])
def home():
    q=request.form.get("q","Someone asked my OTP and Rs 5000 was deducted from account 12345678")
    intent=clf.predict(vec.transform([q]))[0]
    hits=[w for w in ["otp","pin","password","cvv","click this link","lottery","prize"] if w in q.lower()]
    pos={"good","thanks","happy","great"}; neg={"bad","angry","worst","failed","lost","fraud","suspicious","blocked"}
    score=len(set(tokens(q))&pos)-len(set(tokens(q))&neg)
    sentiment="Positive" if score>0 else "Negative" if score<0 else "Neutral"
    team="Fraud Support Team" if hits or intent=="Fraud" else {"Balance":"Account Support","Card":"Card Team","Transaction":"Transaction Team","Loan":"Loan Team","Account":"Account Support"}[intent]
    reply="Warning: Suspicious query. Never share OTP, PIN, CVV or password." if hits else f"Your query is about {intent}. We will help you."
    amounts=re.findall(r"(?:rs\.?|inr)?\s?\d+(?:,\d+)*",q,re.I)
    accounts=re.findall(r"\b\d{4,16}\b",q)
    bow=CountVectorizer().fit([q]); bowd=dict(zip(bow.get_feature_names_out(),bow.transform([q]).toarray()[0]))
    sims=cosine_similarity(faq_vec.transform([q]),faq_vec.transform(faqs))[0]
    corpus=" ".join(texts).split(); ng=defaultdict(Counter)
    for a,b in zip(corpus,corpus[1:]): ng[a][b]+=1
    sense="River bank" if any(w in q.lower() for w in ["river","water","shore"]) else "Financial bank"
    parse=[(w,"Verb" if w.endswith("ed") else "Noun") for w in tokens(q)]
    trans={"money":"dabbu","account":"khaata","card":"cardu","loan":"appu","balance":"nilva"}
    translated=" ".join(trans.get(w,w) for w in tokens(q))
    return f"""
    <h1>Online Banking Support & Fraud Query Assistant</h1>
    <p>Dataset: small self-made banking dataset | TF-IDF + Logistic Regression | No external API</p>
    <form method="post"><input name="q" value="{q}" style="width:80%"><button>Analyze</button></form>
    <h2>Chatbot Response</h2><p>{reply}</p>
    <p><b>Intent:</b> {intent} | <b>Sentiment:</b> {sentiment} | <b>Fraud Risk:</b> {'High' if hits else 'Low'} | <b>Routed To:</b> {team}</p>
    <p><b>Preprocessing:</b> {tokens(q)}</p>
    <p><b>NER Entities:</b> Amounts {amounts}, Account/Card {accounts}</p>
    <p><b>Suspicious Patterns:</b> {hits or 'None'}</p>
    <p><b>Bag of Words:</b> {bowd}</p>
    <p><b>Information Retrieval Answer:</b> {faqs[sims.argmax()]} ({sims.max():.2f})</p>
    <p><b>Evaluation Accuracy:</b> {acc*100:.1f}%</p>
    <h2>Syllabus Modules</h2>
    <p><b>N-gram next words for 'my':</b> {dict(ng['my'])}</p>
    <p><b>Word Sense Disambiguation:</b> {sense}</p>
    <p><b>Parsing:</b> {parse}</p>
    <p><b>Machine Translation:</b> {translated}</p>
    <p><b>Architecture:</b> NLU = intent/entity/sentiment, Dialogue = routing, NLG = response, Privacy = OTP warning</p>
    """

if __name__=="__main__":
    app.run(host="0.0.0.0",port=10000)