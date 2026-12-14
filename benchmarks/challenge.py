"""Independent synthetic evaluation, no network, no Phase 1 generator, no training."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

HOME = Path(__file__).resolve().parents[1]
NEGATIVE = {
    "api-doc": ["api_key=<YOUR_API_KEY>", "API key: [paste here]", "sk-docs-demo",
                "export CLIENT_SECRET=$CLIENT_SECRET", "API_KEY = YOUR_API_KEY", "Authorization: Bearer <token>"],
    "password-doc": ["Password: required", "pwd=********", "password: changeme",
                     "password = <PASSWORD>", "passphrase=placeholder", "password = 'example'"],
    "configuration": ["DB_PASSWORD=" + "$" + "{PG_PASS}", "auth_token=process.env.AUTH",
                      "secret_key = None", "apiKey=os.environ['API_KEY']", "password=getenv('MY_DB_PASSWORD')",
                      "password: false\n  retries: 4"],
    "public-id": ["Build #7036215498", "parcel id 8092176246", "SKU 321-00-9856",
                  "tracking: 7788671220", "public client_id = demo-app.example.invalid", "ISSN 0028-0836"],
    "uuid": ["trace_id: %s", "example uuid %s", "urn:uuid:%s", "/products/%s/list", "public tenant %s", "run=%s"],
    "digest": ["checksum %s", "SHA256(%s)", "etag: %s", "git show %s", "cache_key=%s", "image@sha256:%s"],
    "source": ["if (password === null) return", "const apiKey = config.publicKey;",
               "password = request.password", "secret_key = getSecret()", "password == ''", "type Token = string"],
    "conversation": ["Where do I rotate the login password?", "The secret ingredient is cinnamon.",
                     "Please review my sign-in page.", "Our token budget is low.", "key question for Friday",
                     "Will the package arrive before 9?"],
    "multilingual": ["पासवर्ड बदलने का तरीका", "请解释一下这个示例", "¿Dónde está el enlace público?",
                     "نراجع الشفرة غدًا", "サンプルを貼ります", "வணக்கம், அடுத்த கூட்டம் எப்போது?"],
    "everyday": ["2027-01-22 18:40 UTC", "https://example.invalid/?sort=recent", "ping @garden-team",
                 "12.6 km · 30 mins", "Read section 16.2.1 first", "Lunch for two, ₹850"],
}
CARRIERS = [
    ("chat", "Can you explain this?\n{}", "\nThanks!"),
    ("draft", "Subject — notes for tomorrow\n> {}", "\nPlease leave a comment."),
    ("review", "Revisión de la captura 🧩\n{}", "\n¿Algo que corregir?"),
]
POSITIVE = {
    "api_key": [("sdk.configure('{}')", "sk-"+"Mock0Z8Nop4zCloudDemoOnly"*2),
                ("api parameter {}", "AIza"+"DemoOnly247x"*2+"NoService00"),
                ("使用此值 {}", "sk-proj-"+"Fake4xQ8"*6), ("header\nX-KEY: {}", "sk-"+"R8fZtest"*4)],
    "password": [("password : '{}'", "fake-🍋-candy"), ("DB_PASSWORD={}", "LabOnly_X4!"),
                 ('"pwd":"{}"', "demo for lab 47"), ("new passphrase = {}", "NoService_97"),
                 ("password={}", "abc-99-synthetic"), ("my password is {}", "LabNeverLive!7")],
    "access_token": [("Authorization: Bearer {}", "LabOnly8.91noLogin"),
                     ("token paste {}", "ghp_"+"Demo9AbcZ"*4), ("Basic auth\nAuthorization: Basic {}", "ZmFrZTpmYWtl"),
                     ("payload {}", "eyJkZW1vTm8.dGVzdERhdGE.notSigned99"),
                     ("curl header {}", "gho_"+"NoGrant77"*4)],
    "configuration": [("client_secret={}", "LabOnly-2q"), ("API_KEY: '{}'", "SYNTH-no-service"),
                      ("auth_token={}", "fixture@@42"), ("secret_key={}", "unusable999!")],
    "database": [("db {}", "redis://:LabOnly@node.invalid:9000/0"),
                 ("url={}", "postgresql://demo:Fake%24@sql.invalid/lab"),
                 ("development {}", "mongodb+srv://sandbox:NeverLive@trial.invalid/test")],
    "private_key": [("config\n{}", "-----BEGIN PRIVATE KEY-----\nINVALID\n-----END PRIVATE KEY-----"),
                    ("missing footer\n{}", "-----BEGIN RSA PRIVATE KEY-----\nNOT_BASE64")],
    "email": [("mailto:{}", "qa+tag@staging.example.invalid"), ("Cc {}", "fake.labs@qa.invalid"),
              ("मेरा ईमेल {}", "inbox@sample.invalid"), ("reply to {}", "paper-4@example.invalid")],
    "phone": [("call {}", "+1 202 555 0143"), ("mobile {}", "(415) 555-0175"), ("Tel {}", "+44 7700 900123")],
    "upi": [("demo transfer {}", "nonexistentlab@upi"), ("भुगतान {}", "demo_only@ybl")],
    "bank_account": [("bank account: {}", "000000099999"), ("acct #{}", "00004012345")],
}


def dataset():
    for flow, prefix, suffix in CARRIERS:
        for family, samples in NEGATIVE.items():
            for i, sample in enumerate(samples):
                digest = hashlib.sha256(f"evaluation/{family}/{i}".encode()).hexdigest()
                if family == "uuid":
                    sample %= "-".join(digest[a:b] for a, b in [(0,8),(8,12),(12,16),(16,20),(20,32)])
                if family == "digest":
                    sample %= digest
                yield f"{family}/{i}/{flow}", prefix.format(sample)+suffix, "", ""
        for family, samples in POSITIVE.items():
            for i, (form, value) in enumerate(samples):
                yield f"{family}/{i}/{flow}", prefix.format(form.format(value))+suffix, family, value


def wilson(k, n):
    if n == 0:
        return None
    z = 1.96
    p = k/n
    spread = z*math.sqrt((p*(1-p)+z*z/(4*n))/n)
    return [round((p+z*z/(2*n)+sign*spread)/(1+z*z/n), 5) for sign in (-1, 1)]


def measure(engine):
    sys.path.insert(0, str(engine.resolve()))
    from model import VERSION, SECRET
    from pipeline import Pipeline
    rows = list(dataset())
    normalized = {re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text).casefold()).strip()
                  for _, text, _, _ in rows}
    if len(normalized) != len(rows):
        raise ValueError("duplicate")
    pipe = Pipeline()
    data = defaultdict(Counter)
    actions = Counter()
    errors = defaultdict(list)
    origin = "https://chatgpt.com"
    try:
        for key, text, gold, value in rows:
            result = pipe.scan(text, origin, origin)
            found = set(result.categories)
            if not gold:
                data["negative/"+key.split("/")[0]][result.action] += 1
            for category in sorted(POSITIVE):
                data["category/"+category][("tn","fp","fn","tp")[2*(gold==category)+(category in found)]] += 1
            if not gold or gold in SECRET:
                data["credentials"][("tn","fp","fn","tp")[2*bool(gold)+bool(found & SECRET)]] += 1
            data["any"][("tn","fp","fn","tp")[2*bool(gold)+bool(found)]] += 1
            actions[("positive/" if gold else "negative/")+result.action] += 1
            if gold and gold not in found:
                errors["category_miss"].append(key)
            if gold and result.action == "ALLOW":
                errors["unsafe_allow"].append(key)
            if not gold and result.action == "BLOCK":
                errors["hard_block"].append(key)
            if not gold and result.action != "ALLOW":
                errors["interruptions"].append(key)
            if result.action == "UNABLE_TO_VERIFY":
                errors["incomplete"].append(key)
            if gold and result.replacement is not None and value in result.replacement:
                errors["residual"].append(key)
    finally:
        pipe.close()
    for name, c in data.items():
        if name.startswith("negative/"):
            continue
        tp, fp, tn, fn = (c[k] for k in ("tp","fp","tn","fn"))
        c["accuracy"] = round((tp+tn)/(tp+fp+tn+fn),5)
        for key, n in (("precision",tp+fp),("recall",tp+fn)):
            c[key] = round(tp/n,5) if n else None
            c[key+"_interval"] = wilson(tp,n)
    n = sum(not g for _, _, g, _ in rows)
    b = actions["negative/BLOCK"]
    return dict(version=VERSION, n=len(rows), unique=len(normalized), actions=actions, scores=data, errors=errors,
                dataset_sha256=hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
                negatives=n, false_block_rate=round(b/n,5), block_interval=wilson(b,n),
                cluster_any_block_interval=wilson(len({key.rsplit("/",1)[0] for key in errors["hard_block"]}), n//3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, default=HOME/"engine")
    args = parser.parse_args()
    print(json.dumps(measure(args.engine), indent=2, sort_keys=True))
