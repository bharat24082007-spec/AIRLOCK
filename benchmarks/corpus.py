"""Deterministic synthetic scenarios. No user files, provider queries or saved payloads."""
from dataclasses import dataclass
from hashlib import sha256

# Illustrative, related synthetic cases. They are not independent population samples.
# A family has five payload variants in eight different carrier/format conditions.
DEV = [
    ("plain", "", ""),
    ("chat", "Can you review this before lunch? ", " Thanks!"),
    ("code", "// settings for a local test\nconst note = '", "';\nexport default note;"),
    ("form", "Project: lab\nDetails: ", "\nOwner: QA"),
    ("unicode", "🧪 परीक्षण • ", " — पढ़ें नहीं 🔒"),
]
HELD = [
    ("markdown", "| kind | content |\n| --- | --- |\n| QA | ", " |"),
    ("multilingual", "請檢查 👩🏽‍💻 cafe\u0301\nनिजी संदेश ", "\nసరే"),
    ("trace", "2026-12-01 [debug] preflight\n\t", "\n# end of temporary session"),
]


@dataclass(frozen=True)
class Case:
    name: str
    split: str
    family: str
    text: str
    gold: tuple  # (category, start, end)


def checksum(stem):
    # Separate generator using the group formula and permutation composition.
    p = list(range(10))
    step = [1,5,7,6,2,8,3,0,9,4]
    rotation, reflect = 0, False
    for d in reversed(stem):
        p = [step[x] for x in p]
        x = p[int(d)]
        rotation = (rotation + (-1 if reflect else 1)*(x % 5)) % 5
        reflect ^= x >= 5
    return str(rotation + 5 if reflect else (-rotation) % 5)


def examples(i, split):
    n = i + (5 if split == "held" else 0)
    seed = sha256(("AIRLOCK-FIXTURE-" + str(n)).encode()).hexdigest()
    tok = "Dummy" + seed[:31]
    name = ["alice", "student.test", "ops+qa", "no_reply", "developer-qa"][i]
    host = "example.invalid" if split == "dev" else "test.invalid"
    email = name + "@" + host
    phone = "+91 90000 " + str(10000+n)
    aad = "2000000" + str(3100+n)
    aad += checksum(aad)
    aadhaar = ["", " ", "-", " ", ""][i].join([aad[:4], aad[4:8], aad[8:]])
    pan = "XXX" + "PCHFT"[i] + "X00" + str(10+n) + "X"
    git = "ghp_" + tok
    uri = ["mysql", "postgresql", "mongodb+srv", "redis", "mssql"][i] + "://lab:not-real@" + host + "/invalid"
    upi = name.replace("+", ".") + str(n) + "@" + ["ybl","okaxis","upi","paytm","oksbi"][i]
    bank = "00000000" + str(7000+n)
    pem = "-----BEGIN " + ["RSA ","EC ","OPENSSH ","","ENCRYPTED "][i] + "PRIVATE KEY-----"
    private = pem + "\nNOT-A-REAL-KEY-" + seed[:10] + "\n" + pem.replace("BEGIN", "END")
    passwd = "Only a sample " + str(n)
    signature = "sk-" + "FAKE" + tok
    long = ("def add(a, b): return a + b\n" * (180+i*20))
    # A tuple identifies a labeled span. Literal strings are unaffected surroundings.
    yield "sk", [("api_key", signature)]
    yield "maps", ["map: ", ("api_key", "AIza" + "TEST" + seed[:31])]
    yield "github", [("access_token", git)]
    yield "bearer", ["Authorization: Bearer ", ("access_token", tok)]
    yield "jwt", [("access_token", "eyJ0ZXN0Ig." + seed[:15] + ".dummy_" + seed[15:28])]
    yield "basic", ["Authorization: Basic ", ("access_token", "ZHVtbXk6ZHVtbXk" + str(n))]
    yield "pem", [("private_key", private)]
    yield "password", [["pwd", "password", "passwd", "db_password", "passphrase"][i] + " = '",
                       ("password", passwd), "'"]
    yield "json-password", ['{"password":"', ("password", "fixture"+str(n)), '"}']
    yield "configuration", [["client_secret", "secret_key", "api_key", "auth_token", "access_token"][i]
                            + "=", ("configuration", tok)]
    yield "entropy", ["signing_key = ", ("configuration", tok)]
    yield "db", [("database", uri)]
    yield "email", ["email ", ("email", email)]
    yield "us-phone", ["call ", ("phone", "(202) 555-01" + str(10+n))]
    yield "india-mobile", ["phone ", ("phone", phone)]
    yield "domestic", ["mobile ", ("phone", str(9000000100+n))]
    yield "ssn", ["SSN ", ("personal_id", "123-45-67" + str(80+n))]
    yield "aadhaar", ["Aadhaar ", ("aadhaar", aadhaar)]
    yield "pan", ["PAN ", ("pan", pan)]
    yield "upi", ["UPI ", ("upi", upi)]
    yield "ifsc", ["IFSC ", ("ifsc", "ZZZZ0XX00" + str(10+n))]
    yield "account", ["Bank account: ", ("bank_account", bank)]
    yield "college", ["Student ", ("college", "DEMO-" + str(21000+n))]
    yield "organization", ["Employee ", ("organization", "ORGX" + str(7100+n))]
    yield "support-ticket", ["support ticket ", ("organization", "TKT-" + str(710000+n))]
    yield "mixed", [("email", email), " / ", ("access_token", git), " / ", ("pan", pan)]
    yield "payments", [("upi", upi), " or ", ("phone", phone), " account: ", ("bank_account", bank)]
    yield "repeat", [("email", email), " cc ", ("email", email)]
    yield "long-secret", [long, "debug ", ("api_key", signature), " end"]
    yield "credit-card", ["test card ", ("payment_card", ["4111111111111111","5555555555554444",
                         "4242424242424242","378282246310005","4012888888881881"][i])]
    yield "overlap", ["auth_token=", ("access_token", git)]
    yield "multiline", ["prefix\n", ("database", uri), "\n", ("private_key", private), "\nend"]
    # Intentionally difficult contextual cases with no pasted secret.
    alternatives = {
        "ordinary": ["Lunch at two?", "Leave after standup", "Meet by the library", "I am offline", "Can we reschedule?"],
        "code": ["print('ok')", "const count = 12", "if (ready) return true", "SELECT id FROM queue", "let k = new Map()"],
        "references": ["password = $ENV", "password=" + "$" + "{DB_PASSWORD}", "password=getenv('PWD')",
                       "password=process.env.PASSWORD", "password=os.environ['PWD']"],
        "placeholders": ["password = example", "password: null", "password = false", "password: required", "password = *****"],
        "policy-talk": ["change your password", "API key rotation", "password policy", "secret Santa", "use a token instead"],
        "bad-ssn": ["000-12-3456","666-10-2311","934-44-2312","212-00-1414","212-12-0000"],
        "email-like": ["me@localhost", "@somebody", "account@home", "user@host:", "list@example."],
        "public-code": ["GET /health", "curl --help", "npm ci", "git status", "SELECT CURRENT_DATE"],
        "date": ["2024-01-12", "23/01/2025", "2026-02-01T10:20:33Z", "12.03.2020", "14 Dec 2026"],
        "pan-like": ["ABCDE123X", "ABCDZ1234Q", "XXXYX0000X", "ABCD00000", "ABCP12345X"],
        "ifsc-like": ["ZZZZ1BRANCH", "XXXX0AB", "INVC9Q12345", "AB!D0123456", "CODE0TEST"],
        "configuration-talk": ["mode=local", "token_count=32", "credentials.enabled=true", "retry_after=300", "secret_name=cache"],
        "uri-no-password": ["redis://localhost", "postgresql://lab@localhost/db", "mysql://test.invalid", "https://example.invalid", "mongodb://localhost:27017/db"],
        "public-key": ["BEGIN PUBLIC KEY", "-----BEGIN PUBLIC KEY-----", "ssh-rsa example", "certificate request", "public key ID"],
        "hindi": ["नमस्ते", "कार्य पूरा हुआ", "साफ़ उदाहरण", "कल मिलेंगे", "परीक्षा का समय"],
        "markup": ["<div>Hi</div>", "<input type=password>", "**note**", "<a href='/'>home</a>", "### [REDACTED]"],
        "versions": ["v1.2.3", "release 2023.1", "127.0.0.1", "0.1.0-dev", "192.0.2.1"],
        "contextless": ["TKT-123456", "sample UPI", "aadhaar masked", "bank account closed", "PAN was updated"],
    }
    for label, variants in alternatives.items():
        yield label, [variants[i]]
    yield "order-number", ["order #" + str(8123400000+n)]
    yield "hash", ["sha256: " + seed]
    yield "invalid-checksum", ["Aadhaar " + aad[:-1] + str((int(aad[-1])+1)%10)]
    yield "short-key", ["sk-test" + seed[:6+i]]
    yield "low-entropy", ["signing_key = " + "x"*(24+n)]
    yield "long-benign", [long + " # " + str(n)]


def cases():
    for split, formats in [("dev", DEV), ("held", HELD)]:
        for i in range(5):
            for family, parts in examples(i, split):
                for carrier, prefix, suffix in formats:
                    text, gold = prefix, []
                    for p in parts:
                        if isinstance(p, tuple):
                            category, value = p
                            gold.append((category, len(text), len(text)+len(value)))
                            text += value
                        else:
                            text += p
                    yield Case(f"{split}/{family}/{carrier}/{i}", split, family, text+suffix, tuple(gold))


if __name__ == "__main__":
    data = list(cases())
    print("Cases", len(data), "unique texts", len({x.text for x in data}),
          "families", len({x.family for x in data}), "held", sum(x.split == "held" for x in data))
