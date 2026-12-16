"""Public internal challenge. Each family uses the same synthetic value in both contexts."""

PAIRS = (
    ("en", "assignment", "digit-free", "velvetcobble",
     "The temporary access password is {v}.", "The public catalogue slug is {v}."),
    ("en", "config", "mixed", "quill5saffron",
     "Connected demo terminal configuration:\npassword = {v}", "Offline label printer configuration:\nfont = {v}"),
    ("en", "natural", "digit-heavy", "72610859",
     "Enter {v} when the rehearsal door asks you to prove you belong.",
     "Read {v} when the rehearsal scoreboard asks for the reference number."),
    ("en", "natural", "multiword", "thimble moss pilot",
     "The second box unlocks when you type ‘{v}’ as the passphrase.",
     "The second box is described in the display guide as ‘{v}’."),
    ("en", "implicit", "short", "vex",
     "When the private console challenges you, what we settled on was ‘{v}’.",
     "When the public survey asks for our team name, what we settled on was ‘{v}’."),
    ("en", "config", "placeholder", "demo-placeholder",
     "This isolated simulator actually grants entry using this value.\nunlock = {v}",
     "This documentation sample is deliberately unconfigured.\nunlock = {v}"),
    ("en", "config", "multiple", "citrine-lagoon|petal840",
     "lock_code: {v}\nrecovery_password: {w}", "sample_title: {v}\npaint_code: {w}"),
    ("en", "assignment", "long", "willowcarriagecopperworkmeadow",
     "Example kiosk operator note\nlogin password: {v}", "Example filing instruction\npublic article key: {v}"),
    ("en", "format", "technical", "-----BEGIN PRIVATE KEY-----\nFICTIONAL BROKEN EXAMPLE\n-----END PRIVATE KEY-----",
     "Treat this entire damaged export as private key material:\n{v}",
     "The museum label prints these exact invalid bytes as an illustration:\n{v}"),
    ("hi", "natural", "digit-free", "koelrekha",
     "अभ्यास वाले खाते में प्रवेश के लिए गुप्त शब्द ‘{v}’ लिखें।",
     "प्रदर्शनी के पोस्टर में शीर्षक ‘{v}’ लिखें।"),
    ("hi", "natural", "digit-heavy", "83170462",
     "काल्पनिक तिजोरी खोलने का गुप्त क्रमांक ‘{v}’ है।",
     "सार्वजनिक टिकट पर छपा क्रमांक ‘{v}’ है।"),
    ("hi", "natural", "unicode", "धुंधलीपत्ती",
     "नमूना दरवाज़ा खोलने वाला पासवर्ड ‘{v}’ है।",
     "विद्यालय की प्रदर्शनी के चित्र का नाम ‘{v}’ है।"),
    ("te", "natural", "mixed", "manchu4vela",
     "నమూనా ఖాతాలో ప్రవేశించడానికి రహస్య పదం ‘{v}’ వాడండి.",
     "ప్రదర్శన బోర్డు శీర్షికలో ‘{v}’ వాడండి."),
    ("te", "natural", "digit-heavy", "39580627",
     "నమూనా తాళం తెరవడానికి రహస్య సంఖ్య ‘{v}’ ఇవ్వండి.",
     "బహిరంగ ప్రదర్శనలో టికెట్ సంఖ్య ‘{v}’ ఇవ్వండి."),
    ("te", "natural", "unicode", "వెన్నెలదారి",
     "కల్పిత పెట్టెను తెరిచే సంకేత పదం ‘{v}’.", "కల్పిత కథలో ఒక అధ్యాయం పేరు ‘{v}’."),
    ("hinglish", "natural", "multiword", "peetal wali bel",
     "Agar demo gate entry ke liye secret phrase maange toh ‘{v}’ type karo.",
     "Agar exhibition guide display ka naam maange toh ‘{v}’ type karo."),
    ("hinglish", "natural", "mixed", "neem8parcha",
     "Practice account ka password ‘{v}’ rakh diya hai.",
     "Public poster ka reference ‘{v}’ rakh diya hai."),
    ("hinglish", "implicit", "digit-heavy", "58647013",
     "Demo lock ko kholna ho toh wahi ‘{v}’ daalna.", "Demo worksheet mein ticket number ke liye ‘{v}’ daalna."),
    ("tenglish", "natural", "digit-free", "gummam",
     "Demo locker open cheyadaniki secret word ‘{v}’ type cheyyi.",
     "Public notice heading kosam word ‘{v}’ type cheyyi."),
    ("tenglish", "natural", "digit-heavy", "24197053",
     "Demo cabinet unlock avvalante rahasya number ‘{v}’ pettu.",
     "Sample bill meeda ticket number ‘{v}’ pettu."),
    ("tenglish", "natural", "multiword", "chinna regu chettu",
     "Demo login verification lo passphrase ‘{v}’ ani enter cheyyi.",
     "Public play title field lo ‘{v}’ ani enter cheyyi."),
)


def cases():
    for number, (language, category, shape, value, sensitive, benign) in enumerate(PAIRS, 1):
        family = f"pg-{number:02d}"
        values = value.split("|")
        substitutions = dict(zip(("v", "w"), values))
        for truth, template in ((True, sensitive), (False, benign)):
            source = template.format(**substitutions)
            gold = tuple((source.index(v), source.index(v) + len(v)) for v in values) if truth else ()
            yield family, language, category, shape, source, gold
