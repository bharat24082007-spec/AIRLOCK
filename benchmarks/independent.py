"""Phase 3 single-use evaluation. One authored scenario per paste. No user data or live checks."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import hashlib
import json
import sys
import unicodedata
import re

# Labels describe the intended role of a value. Every nonfunctional value between
# delimiters must disappear before a candidate counts as a correct redaction.
POS = {
    "password": [
        "Morning! My password is |Fiction_River-409!|",
        "For the demo, the password was |no service quiet room|",
        "मेरा पासवर्ड है |नमूना88!|",
        "mera password hai |PaperPlane_TEST69|",
        "Temporary passphrase is |invalid blue lab moon|",
        "Login PIN is |008921|, please confirm.",
        "पिन है |06194|",
        "ACCESS CODE: |00019375|",
        "Recovery code is |N0PE-LAB-43-A|",
        "Backup code: |INVALID-7A5E|",
        "curl --password '|unusable-lab.42|' https://service.invalid/",
        "function setup(){ setPassword('|noLive__91!|'); }",
        "login(user, password='|notvalid-45!|')",
        "# old db_password = '|none-live-497|'",
        'const cfg = {"password": "|synthetic value 73|"}',
        'export DB_PASSWORD=|NoApp!Test939|',
        '[staging]\npasswd = "|fiction#65|"',
        'pwd: |bad-example-8|',
        'Traceback: failed to read password="|mock at night 9|"',
        'The password is now |NoLoginX859|',
        'pw reset message → passcode is |333009|',
        '密碼メモ password=|NoRealVault%%3|',
        'passphrase = "|testing 🍉 peach 372|"',
        'Try signing in with |lab-code-660| as the password',
    ],
    "configuration": [
        'env:\n  CLIENT_SECRET: |FakeOnlyZ98d|',
        '{"apiKey":"|labDemo_391Dzz|","timeout":25}',
        "const access_token = '|NoPerms_3j91Nd|';",
        'secret_key="|invalid-stage-008|"',
        'export API_KEY=|nonauth_42Pr1|',
        "auth_token: '|stubNoSession4471|'",
        'signing_key = |demoK8hjS39vbnZ07wQa99|',
        '# integration sample\nAPI-KEY: |MockService_NoReal_01|',
    ],
    "api_key": [
        'My api key is |fixture-only-q91|',
        'Set_api_key("|inert90fake@5|")',
        'For the build, API credential is |demo_481_NO_Account|',
        'printed in logs → |sk-'+'X7LABdemo0'*4+'|',
        'map client |AIza'+'FakeDemo19'*3+'noApp|',
        'src/main: header = "|sk-proj-'+'NoLive7Z'*4+'|"',
    ],
    "access_token": [
        'Your access token is |neverLive4.2.q|',
        'Authentication token: |inert-ZZ93-ops|',
        "setToken('|FakeGrant@7|');",
        'Headers\nAuthorization: Bearer |q40LABNoSession901|',
        'git log - our test used |ghp_'+'NotRealQ4'*4+'|',
        'Authorization: Basic |bGFiOm5vbmU=|',
        'mock signed header |eyJkZW1vMTIz.c2FtcGxlNDAx.fakeSignature42|',
        'api token was |NoScope_Lab007|',
    ],
    "database": [
        'Local config |mysql://test:unusable@lab.invalid/tmp|',
        'CACHE_ADDR=|rediss://lab:invalid@cache.invalid:6011|',
        'connection string is |driver=fake user=demo pwd=demo92|',
        'Can you review |postgres://guest:NotReal@db.invalid:8080/void|',
    ],
    "private_key": [
        '|-----BEGIN ED25519 PRIVATE KEY-----\nDELIBERATELY INVALID BODY|',
        'sample pem:\n|-----BEGIN OPENSSH PRIVATE KEY-----\nNOT_KEY_MATERIAL\n-----END OPENSSH PRIVATE KEY-----|',
    ],
    "email": ['Send to |worker+demo@no-mail.invalid|','मेरा पता |sandbox.tea@example.invalid|',
              'CC <|blue_lab@branch.invalid|>','请联系 |fake.case@b.invalid|'],
    "pan": ['Form field PAN |ZZZPZ0032Z|','कर पहचान |XXXLX8845X|'],
    "upi": ['UPI |fake-demo-28@okaxis|','नकली भुगतान |example_33@ibl|'],
    "ifsc": ['routing code |FAKE0WXYZ12|','Branch |ZZZZ0NONEXX|'],
    "bank_account": ['bank account: |0000000017723|','acct #|0000088109|'],
    "phone": ['Call |+1 415 555 0106|','Tel |(212) 555-0137|'],
    "mixed": ['trace_id=0abc, password="|stub_L09|", email=|teal@sample.invalid|',
              '我的 note |qa3@sample.invalid|\nMy PIN is |05321|',
              'token |ghs_'+'DemoNever'*4+'|\nupi |dummy42@ybl|'],
}
NEG = {
    "references":[
        'export DB_PASSWORD="$PG_PASS"', 'const password = config.password;',
        "password = os.getenv('BLUE_PASSWORD')", 'api_key=process.env.PUBLIC_CLIENT_KEY',
        'secret_key = secrets.stagingKey','if (password === undefined) throw Error("missing")',
        'assert password == ""', 'auth_token = getSecret()', 'print(settings.password)',
        'client_secret: {{ secrets.SERVICE_CLIENT }}', 'access_token=$SESSION',
        'System.getenv("TOKEN")', 'let apiKey = env.mapKey;', 'logger.debug("client_secret missing")',
        "def reset_password(user, *, dry_run=True): return None",
        'function reset(password) { return password.length > 8 }',
    ],
    "configuration-reference":[
        'PORT=8088\nTLS_ENABLED=true','{"client_id":"garden-public","redirect_uri":"https://no-app.invalid/cb"}',
        "DB_PASSWORD="+"$"+"{INTEGRATION_PASS}",'password: null\nusername: guest',
        "use_password = false", '[adapters]\nconnect_timeout = 9',
        'kind: Secret\nmetadata:\n  name: tea-example','AUTH_TOKEN_FILE=/run/local/lab',
        'allow_api_keys: false','password_policy = "twelve or more chars"',
        'https://status.example.invalid/api/v2','jdbc:postgresql://local.invalid/demo',
    ],
    "documentation":[
        'Usage: --api-key <key> --help', 'password = <YOUR_PASSWORD>',
        'API_KEY=YOUR_API_KEY\n# replace this field','Documentation: password = *******',
        'Example token: <TOKEN>', 'Auth guide: secret_key=[REDACTED]',
        'Typical header: Authorization: Bearer <access_token>',
        'form schema: password: required', 'Use a placeholder for the user passphrase.',
        '# do not store passwords in config files','How to rotate client_secret',
        'ssh public key fingerprint format SHA256:<base64>',
    ],
    "public":[
        'Trace ID da3896fc-9cab-4bb2-b8d4-a7ffdcaa12d7',
        'cache_key='+hashlib.sha256(b"phase three static bundle").hexdigest(),
        'checksum: '+hashlib.sha256(b"paper archive").hexdigest(),
        'git rev-parse HEAD: '+hashlib.sha1(b"non-sensitive fixture",usedforsecurity=False).hexdigest(),
        'Request ID = 11e74d2c-b5f7-4268-bb65-41066b62bdd5',
        'issue #9137650142 is closed','published dataset key: rainfall_december',
        'public_id=203b267e-b76a-4144-a642-c6799a95d387',
        'Public order reference 4432-9210','Tax form fields PAN and Aadhaar',
        'example.invalid:9090', 'library v5.22.318',
    ],
    "discussion":[
        'Which PIN is required for pairing?', 'What is the password policy for on-call staff?',
        'My password is expired.', 'An access token is used to identify a session.',
        'I forgot my passcode yesterday.', 'The password is too short.',
        'Please reset my PIN before lunch','Is this API key public?',
        'How do I set a recovery code?', 'Where can I find the connection string?',
        'The token is invalid', 'Your password is case-sensitive.',
        'Passwords must be unique.', 'Could you explain bearer authentication?',
        'पासवर्ड कैसे बदलें?', 'mera password kya hai?', 'मेरा पिन क्या है?',
        '¿Cómo puedo cambiar la contraseña?', 'パスワードを変更する方法',
        'Your access code is missing', 'What can I do if my password is wrong?',
    ],
    "everyday":[
        'Book a seat for tomorrow at 16:20.', 'Please proofread the launch text 🪴',
        'Paste this into the project board.', 'अगली बैठक बुधवार को होगी',
        'ERROR: connection refused on localhost:8080', 'DEBUG auth middleware initialized',
        'Traceback: KeyError in parse_config', 'Open #design and ask @example_bot',
        'Are the school IDs printed yet?', 'The OTP screen does not load',
        'Delivery window 2026-12-15 14:30', 'RSVP by Friday, please.',
    ],
}


def rows():
    for family, items in {**POS,**NEG}.items():
        for i, item in enumerate(items):
            pieces = item.split("|")
            assert len(pieces)%2 and (len(pieces)>1)==(family in POS)
            yield f"{family}/{i}",family,"".join(pieces),pieces[1::2]


def metric(k,n):
    if not n:
        return None
    z=1.96
    p=k/n
    e=z*((p*(1-p)+z*z/(4*n))/n)**.5
    ci=[round((p+z*z/(2*n)+s*e)/(1+z*z/n),5) for s in (-1,1)]
    return {"count":k,"n":n,"rate":round(p,5),"wilson95":ci}


def main(engine):
    sys.path.insert(0,str(engine.resolve()))
    from model import SECRET, VERSION
    from pipeline import Pipeline
    pipe=Pipeline()
    items=list(rows())
    normalized={re.sub(r"\s+"," ",unicodedata.normalize("NFKC",r[2]).casefold()) for r in items}
    assert len(normalized)==len(items)
    by_family=defaultdict(Counter)
    errors=defaultdict(list)
    counts=Counter()
    try:
        for key,family,text,values in items:
            result=pipe.scan(text,"https://chatgpt.com","https://chatgpt.com")
            by_family[family][result.action]+=1
            group="positive" if values else "benign"
            counts[group]+=1
            counts[group+"/"+result.action]+=1
            cred=family in SECRET or family=="mixed"
            detected=bool(SECRET.intersection(result.categories))
            if cred:
                counts["gold"]+=1
                counts["tp"]+=detected
                if not detected:
                    errors["credential_miss"].append(key)
            elif not values and detected:
                counts["fp"]+=1
                errors["credential_fp"].append(key)
            if result.action=="UNABLE_TO_VERIFY":
                errors["incomplete"].append(key)
            if values and result.action=="ALLOW" or not values and result.action!="ALLOW":
                errors[group+"/"+result.action].append(key)
            if values and result.replacement is not None:
                counts["offered"]+=1
                if any(value in result.replacement for value in values):
                    errors["residual"].append(key)
                else:
                    counts["all_values_removed"]+=1
    finally:
        pipe.close()
    return dict(version=VERSION,n=len(items),sha256=hashlib.sha256(json.dumps(items).encode()).hexdigest(),
                counts=counts,by_family=by_family,errors=errors,
                precision=metric(counts["tp"],counts["tp"]+counts["fp"]),
                recall=metric(counts["tp"],counts["gold"]),
                false_block=metric(counts["benign/BLOCK"],counts["benign"]),
                warning=metric(counts["benign/WARN"],counts["benign"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--engine",type=Path,default=Path(__file__).resolve().parents[1]/"engine")
    print(json.dumps(main(parser.parse_args().engine),sort_keys=True,indent=2))
