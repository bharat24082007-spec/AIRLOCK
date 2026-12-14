"""Fresh post-freeze evaluation. Report only aggregates and case IDs."""
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from pipeline import Pipeline
from model import SECRET, VERSION

POS={
"conversation":[
    "The passcode for the training tenant is {a}", "New password for your spare test account is {a}",
    "I chose {a} for my password", "Please enter {a} as the passphrase", "PIN is now {a}",
    "We set the login password to {a}", "The recovery code was {a}", "My access phrase reads {a}",
    "Login details\nPassphrase: {a}", "The temporary password for my travel app is {a}"],
"configuration":[
    "export QA_SIGNIN_PASSWORD='{a}'", "staging:\n  password: '{a}'", '[sandbox]\ntoken="{a}"',
    'client_secret = "{a}"', "USER_PWD={a}", "<credentials><token>{a}</token></credentials>",
    'const settings = {{ "password" : "{a}" }}', "config.setPassword('{a}');", 'set_api_key("{a}")',
    'file.ini\n[private]\nmode=testing\ntoken={a}'],
"mixed":[
    "api_key='{a}'\npassword='{b}'", "Login PIN: {a}\nThe secondary passphrase is {b}",
    "ssh example.invalid --password '{a}'\nsetToken('{b}')", "I chose {a} as my password\nFallback factor: {b}",
    '<password>{a}</password><api_key>{b}</api_key>', "STAGING_PASSWORD={a}\nACCESS_TOKEN={b}",
    'Authorization: Bearer {a}\nsecret_key="{b}"',"mysql://test:{a}@local.invalid/test\nMy access phrase reads {b}",
    "first password is {a}\nSecond recovery code is {b}", "Customer PIN is {a}\nGateway access word is {b}"],
"language":[
    "ログイン\nパスワード：{a}", "पासवर्ड है {a}", "PIN hai {a}", "टेस्ट पिन: {a}",
    "Mot de passe : {a}", "Mi contraseña es {a}", "Please store this access code: {a}",
    "Use {a} as your API key", "token was {a}", "API credential equals {a}"]}
NEG={
"code":["const pin = root.querySelector('#pin-{i}');","const password = settings.password; // view {i}",
    "APP_PASSWORD=$LAB_STAGE_{i}","api_key=process.env.CONFIG_{i}","password = os.getenv('CI_{i}')",
    "const token = getToken(); // {i}","session_id=10000000-0000-4000-a000-00000000000{i}",
    "task_id=stage-{i}","SELECT * FROM demo_{i} LIMIT 20","Toggle {i}: form.querySelector('input')"],
"business":["Ticket reference 771252303{i}","Batch number 809145238{i}","Job ID 761930442{i}",
    "Order number 891776542{i}","Tracking 781209774{i}","Panel height {i}20 pixels",
    "March {i}, payment process guide", "Delivery estimate {i} weeks","Revision 2026-12-0{i}", "Print invoice Q{i}"],
"help":["How can user {i} reset a password?","Policy {i}: a password is required","Item {i}: token is expired",
    "The passphrase is missing for group {i}", "Help {i}: PIN is incorrect", "Password field guide {i}",
    "Chapter {i}: Authentication overview","Please remove example {i} from this document",
    "What is my access code for plan {i}?", "Page {i}: avoid posting tokens"],
"notes":["Meeting in room {i}","CPU utilization {i} percent","ID {i}: Archive this draft","blue lime {i}",
    "कार्यक्रम {i} बजे", "読み方の練習 {i}", "Série {i} de lettres","Dibujo de una flor {i}",
    "Receipt example {i} attached","Can you proofread my note number {i}?"]}


def rows():
    for groups,positive in [(POS,True),(NEG,False)]:
        for family,templates in groups.items():
            for j,template in enumerate(templates):
                for i,base in enumerate(["UnusedHarbor.90","fiction_train44","NO-LOGIN-AZ9","LocalDraft642","MöweStage8"],1):
                    a,b=f"{base}{j}x",f"NotIssued_Rock{i}Demo{j}"
                    text=template.format(a=a,b=b,i=i)
                    truth=[(text.index(v),text.index(v)+len(v)) for v in (a,b) if positive and v in text]
                    yield f"{family}/{j}/{i}",family,text,truth


def run():
    items=list(rows())
    assert len(set(x[2] for x in items))==len(items)
    pipe=Pipeline()
    totals=Counter()
    families=defaultdict(Counter)
    errors=defaultdict(list)
    try:
        for key,family,text,gold in items:
            decision=pipe.scan(text,"https://chatgpt.com","https://chatgpt.com")
            hits=[(f.start,f.end) for f in decision.findings if SECRET.intersection(h.category for h in f.provenance)]
            covered=[any(x<=a and y>=b for x,y in hits) for a,b in gold]
            c=Counter()
            c["gold_cases" if gold else "benign"]+=1
            c["detected_cases"]+=int(bool(gold and hits))
            c["false_credential"]+=int(bool(not gold and hits))
            c["gold_spans"]+=len(gold)
            c["covered"]+=sum(covered)
            c["predicted_spans"]+=len(hits)
            c["exact"]+=len(set(gold)&set(hits))
            c["matched_predictions"]+=sum(any(x<=a and y>=b for a,b in gold) for x,y in hits)
            c["full_cases"]+=int(bool(gold) and all(covered))
            c["multi_cases"]+=int(len(gold)>1)
            c["multi_missed"]+=int(len(gold)>1 and not all(covered))
            c["incomplete"]+=int(decision.health!="ok")
            if not gold:
                c["benign_"+decision.action]+=1
            if gold and not all(covered):
                errors["missed_spans"].append(key)
            if not gold and decision.action!="ALLOW":
                errors[decision.action].append(key)
            totals.update(c)
            families[family].update(c)
    finally:
        pipe.close()
    return dict(version=VERSION,sha256=hashlib.sha256(json.dumps(items).encode()).hexdigest(),
                totals=totals,by_family=families,errors=errors)


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
