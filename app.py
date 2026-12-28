import re, random
from collections import Counter, defaultdict
import streamlit as st
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="Banking Fraud Assistant", layout="wide")
st.title("Online Banking Support & Fraud Query Assistant")
st.caption("Dataset: small self-made banking dataset | Model: TF-IDF + Logistic Regression | No external API used")

data = [
 ("what is my account balance","Balance"),("check my balance please","Balance"),("how much money in my account","Balance"),
 ("my debit card is blocked","Card"),("card not working at atm","Card"),("i lost my credit card","Card"),
 ("money deducted but transaction failed","Transaction"),("amount debited twice","Transaction"),("payment failed but money cut","Transaction"),
 ("i want a home loan","Loan"),("loan interest rate details","Loan"),("apply for personal loan","Loan"),
 ("someone asked my otp and pin","Fraud"),("unknown person took money from my account","Fraud"),("i received a suspicious call asking password","Fraud"),
 ("how to open new account","Account"),("change my mobile number","Account"),("update address in account","Account"),
]
texts=[x[0] for x in data]; labels=[x[1] for x in data]
vec=TfidfVectorizer(ngram_range=(1,2))
X=vec.fit_transform(texts)
clf=LogisticRegression(max_iter=1000).fit(X,labels)
Xtr,Xte,ytr,yte=train_test_split(X,labels,test_size=0.25,random_state=1)
acc=accuracy_score(yte,LogisticRegression(max_iter=1000).fit(Xtr,ytr).predict(Xte))

faqs=["To check balance use mobile banking or ATM.","Never share OTP PIN or password with anyone.","For a lost card block it immediately in the app.","Failed transaction amount is usually refunded in 3 to 5 days.","Loan interest depends on credit score and loan type."]
faq_vec=TfidfVectorizer().fit(faqs)

def preprocess(s): return re.findall(r"[a-z0-9]+",s.lower())
def sentiment(s):
 pos={"good","thanks","happy","great","helpful"}; neg={"bad","angry","worst","failed","lost","fraud","suspicious","blocked"}
 w=set(preprocess(s)); score=len(w&pos)-len(w&neg)
 return "Positive" if score>0 else "Negative" if score<0 else "Neutral"
def entities(s):
 return {"Amount":re.findall(r"(?:rs\.?|inr|₹)?\s?\d+(?:,\d+)*(?:\.\d+)?",s,re.I),
 "Account/Card Number":re.findall(r"\b\d{4,16}\b",s),
 "Date":re.findall(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",s),
 "Phone":re.findall(r"\b[6-9]\d{9}\b",s)}
def fraud(s):
 words=["otp","pin","password","cvv","click this link","lottery","prize","urgent transfer","share code"]
 hits=[w for w in words if w in s.lower()]
 return hits
def route(intent,hits):
 if hits or intent=="Fraud": return "Fraud Support Team"
 return {"Balance":"Account Support","Card":"Card Team","Transaction":"Transaction Team","Loan":"Loan Team","Account":"Account Support"}.get(intent,"General Support")

query=st.text_input("Enter your banking query", "Someone asked my OTP and Rs 5000 was deducted from account 12345678")
if st.button("Analyze"):
 tokens=preprocess(query); intent=clf.predict(vec.transform([query]))[0]
 hits=fraud(query); team=route(intent,hits)
 st.subheader("Chatbot Response")
 if hits: st.error("Warning: This looks suspicious. Never share OTP, PIN, CVV or password. Your case is routed to Fraud Support Team.")
 else: st.success(f"Your query is about {intent}. Routed to {team}. Our team will help you.")
 c1,c2,c3,c4=st.columns(4)
 c1.metric("Intent",intent); c2.metric("Sentiment",sentiment(query)); c3.metric("Fraud Risk","High" if hits else "Low"); c4.metric("Routed To",team)
 st.write("**Preprocessing tokens:**",tokens)
 st.write("**Entities / NER:**",entities(query))
 st.write("**Suspicious patterns:**",hits or "None")
 bow=CountVectorizer().fit([query])
 st.write("**Bag of Words:**",dict(zip(bow.get_feature_names_out(),bow.transform([query]).toarray()[0])))
 sims=cosine_similarity(faq_vec.transform([query]),faq_vec.transform(faqs))[0]
 st.write("**Information Retrieval / Embedding Similarity Answer:**",faqs[sims.argmax()],f"({sims.max():.2f})")
 st.write("**Model Evaluation Accuracy:**",f"{acc*100:.1f}%")

st.divider(); st.subheader("Syllabus Modules")
corpus=" ".join(texts).split()
ng=defaultdict(Counter)
for a,b in zip(corpus,corpus[1:]): ng[a][b]+=1
word=st.text_input("N-gram: enter a word","my")
st.write("Next word predictions with smoothing:",ng.get(word.lower(),{"account":1,"card":1}))
sense=st.text_input("Word Sense Disambiguation: sentence with bank","I deposited money in the bank")
st.write("Sense:","River bank" if any(w in sense.lower() for w in ["river","water","shore"]) else "Financial bank")
sent=st.text_input("Parsing: enter sentence","Customer transferred money")
st.write("Parse:",[(w,"Verb" if w.endswith("ed") else "Noun") for w in preprocess(sent)])
trans={"money":"dabbu","account":"khaata","card":"cardu","loan":"appu","balance":"nilva","bank":"banku"}
mt=st.text_input("Machine Translation English to Telugu words","money in my account")
st.write("Translation:"," ".join(trans.get(w,w) for w in preprocess(mt)))
st.info("Architecture: NLU = intent + entity + sentiment | Dialogue Management = routing | NLG = chatbot response | Privacy = OTP/PIN warning")