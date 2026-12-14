"""Post-freeze synthetic challenge. No production data, provider checks or raw output."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import math
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from pipeline import Pipeline
from model import SECRET, VERSION

POS={
"conversation":[
"Could you set {a} as my password", "Password for our small rehearsal site is {a}", "I wrote down the passcode: {a}",
"Backup code is {a}", "I'll use {a} as the temporary password", "The unlocking PIN equals {a}",
"We typed {a} as the login passcode", "Set the demo password to {a}", "Here is the actual access word: {a}",
"Save this passphrase for tomorrow: {a}"],
"settings":[
"export PILOT_STAGE_PASSWORD='{a}'", "LOGIN_PASSWD={a}", "credentials:\n  password: '{a}'",
"[backup.target]\nport=4555\nTOKEN={a}", "sandbox:\n  user_pwd: {a}", "APP_SIGNING_SECRET='{a}'",
"export HELP_TEST_PWD='{a}'", "<settings><passphrase>{a}</passphrase></settings>",
'{{"api_key":"{a}","mode":"local"}}', "loginPassword = '{a}'"],
"application":[
"setPassword('{a}')", "test -n \"x\" && app --password '{a}'", "My connection string is postgres://sandbox:{a}@example.invalid/test",
"profile\nclient_secret = '{a}'", "const auth = {{'access_token':'{a}'}}", "curl --api-key '{a}'",
"set_api_key('{a}')", "setToken('{a}')", "vault.save_password('{a}')", "Automatic test recorded password={a}"],
"languages":[
"Le mot de passe est {a}", "Mot de passe : {a}", "Mi contraseña es {a}", "Contraseña del laboratorio: {a}",
"ログイン情報\nパスワード：{a}", "प्रयोगशाला का पासवर्ड है {a}", "Área de ensayo\nLa clave es {a}",
"Το συνθηματικό είναι {a}", "Senha de teste: {a}", "Demo passwort: {a}"],
"multi":[
"API key: {a}\nPassphrase is {b}", "Password for the test portal is {a}\nbackup code: {b}",
"Primary: password={a}\nFallback factor: {b}", "setPassword('{a}')\nexport TEST_PWD='{b}'",
"Authorization: Bearer {a}\nDB password is {b}", "<password>{a}</password><token>{b}</token>",
"Test PIN: {a}\nSecond challenge answer reads {b}", "[group]\nmode=demo\ntoken={a}\nAPP_PASSWORD={b}",
"Password: {a}\nMi contraseña es {b}", "My passphrase is '{a}'\nFallback secret: {b}"],
"log":[
"INFO authentication note: password is {a}", "TRACE Authorization: Bearer {a}", "INPUT Authorization: Basic {a}",
"INFO | temporary login code={a}", "ERROR password field was {a}", "DEBUG auth_token={a}",
"INFO login helper '--password' '{a}'", "Worker finished. api credential was {a}",
"2027-01-02 notice: pin hai {a}", "DEBUG recovery code equals {a}"]}
NEG={
"code":[
"const pin = root.querySelector('#pin-{i}');","const password = config.password;", "DEMO_PASSWORD=$LOGIN_STAGE_{i}",
"APP_PWD=os.getenv('LOCAL_PWD_{i}')", "access_token=settings.dev_token", "return getToken(); // {i}",
"session_id=25700000-0100-4000-8000-00000100000{i}","console.log('pin', {i});", "Login field name = PIN_{i}",
"Class Demo{i} {{ public string Password; }}"],
"identifiers":[
"Job ID 789003021{i}","Ticket reference 981005046{i}","Batch number 782003117{i}",
"Order number 655160241{i}","Package tracking 656429804{i}","Queue item 610104403{i}",
"Build reference 815381023{i}","Shipment number 749903115{i}","Invoice no. 910008311{i}","serial reference 714661799{i}"],
"explanations":[
"Should I renew the passphrase for test {i}?", "The password is missing for account {i}",
"Password policy version {i} applies to trainees.","PIN is incorrect. Test number {i}",
"Would changing your password for room {i} help?", "Why does the sign-in token keep expiring?",
"Token is stored in the test client. Level {i}.","Choose a passphrase that works with build {i}.",
"Second factor field is hidden in layout {i}.","Check help page {i} about recovery codes."],
"ordinary":[
"Please send a copy of page {i}.","Module {i} finishes after lunch.","Area code for stage {i} is unchanged.",
"Dataset measurements in run {i} are not yet available.","Meeting {i} moved to the front office.",
"Ride the subway to the public exhibit at {i}.","This is group {i}'s final registration checklist.",
"Morning print job count {i} more than expected.","Transport ticket for gate {i}.","Status of houseplant {i} after repotting"],
"locales":[
"Vous cherchez la page de connexion {i} ?", "Le mot de passe est absent du guide {i}.",
"¿Dónde está el formulario {i}?", "Consultar la política de la contraseña del curso {i}.",
"メールの下書きを確認します {i}", "アカウントの説明書 v{i}", "अपने फ़ोन पर सूचना देखें {i}",
"جلسة الاختبار {i}", "Passwort zurücksetzen für Übung {i}","Pergunta {i} sobre a configuração"],
"records":[
"job_id={i}-blue", "request_id=4c7a6f1c0d31ab74e6d0bc1cdbb90ff{i}a",
"sha256=59a2ff85d4f701c19dc19c6ac1db8a5008a2f5f942e24030253318570000000{i}",
"server port 505{i}", "Sample code example {i}: Passphrase", "64-byte packet, sequence {i}",
"Demo job / stack event {i}","Batch receipt is in bin {i}.","Retry count is {i}, reason pending",
"Medical appointment reference D{i} for the synthetic office"]}

STEMS=["LocalTicket.Sandbox","DemoUnused_Liane","OnlyLab_Arc","Nivéole.Papier","Dry.Rehearsal#"]

def rows():
    for positive,groups in ((True,POS),(False,NEG)):
        for family,templates in groups.items():
            for number,template in enumerate(templates,1):
                for i,stem in enumerate(STEMS,1):
                    a=f"{stem}{number}{i}Q"
                    b=f"InventedOnly-Zinnia{number}{i}Q"
                    value=template.format(a=a,b=b,i=i)
                    if not positive:
                        value+=f"\nGenerated worksheet {i}" if "{i}" not in template else ""
                    gold=[(value.index(v),value.index(v)+len(v)) for v in (a,b) if positive and v in value]
                    yield f"{family}/{number}/{i}",family,value,gold


def interval(n,total):
    if not total:
        return None
    p=n/total
    z=1.96
    d=1+z*z/total
    a=(p+z*z/(2*total))/d
    b=z*math.sqrt(p*(1-p)/total+z*z/(4*total**2))/d
    return dict(n=n,total=total,rate=round(p,6),wilson95=[round(a-b,6),round(a+b,6)])


def main():
    records=list(rows())
    assert len({r[2] for r in records})==len(records)==600
    totals=Counter()
    groups=defaultdict(Counter)
    failures=defaultdict(list)
    service=Pipeline()
    try:
        for id,family,text,gold in records:
            response=service.scan(text,"https://chatgpt.com","https://chatgpt.com")
            predicted=[(f.start,f.end) for f in response.findings if any(h.category in SECRET for h in f.provenance)]
            covered=[any(x<=a and b<=y for x,y in predicted) for a,b in gold]
            delta=Counter(positive=bool(gold),benign=not gold,hit=bool(gold and predicted),
                          false_credential=bool(not gold and predicted),spans=len(gold),covered=sum(covered),
                          exact=len(set(gold)&set(predicted)),full=bool(gold and all(covered)),
                          multi=len(gold)>1,multi_missing=len(gold)>1 and not all(covered),
                          block=not gold and response.action=="BLOCK",warn=not gold and response.action=="WARN",
                          incomplete=response.health!="ok")
            totals.update(delta)
            groups[family].update(delta)
            if gold and not all(covered):
                failures["missing_spans"].append(id)
            if not gold and response.action!="ALLOW":
                failures[response.action].append(id)
    finally:
        service.close()
    metrics={label:interval(totals[num],denom) for label,num,denom in [
        ("case_precision","hit",totals["hit"]+totals["false_credential"]), ("case_recall","hit",totals["positive"]),
        ("span_coverage","covered",totals["spans"]),("exact_span_coverage","exact",totals["spans"]),
        ("all_values","full",totals["positive"]),("false_block","block",totals["benign"]),("warning","warn",totals["benign"])]}
    print(json.dumps({"version":VERSION,"n":len(records),"sha":hashlib.sha256(json.dumps(records).encode()).hexdigest(),
                      "totals":totals,"family":groups,"metrics":metrics,"failures":failures},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
