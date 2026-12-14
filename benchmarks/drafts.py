"""Phase 4 one-off evaluation of invented drafts with the unchanged Phase 3 scorer."""
from pathlib import Path
import argparse
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import independent as scoring

DRAFTS={
 "password":[
    "Reply:\nUse |OnlyInAFable!28| for your password.",
    "Dear coach, the shared passcode is |222016|.",
    "In the exercise enter |plant-pot-77| as the passphrase.",
    "Sandbox password is |wrong barrel oval room|",
    "The PIN for login is |332981|", "मेरा पासवर्ड है |झूठा-मोर-57|",
    "demo pin hai |112036|", "Rotate this:\nDB_PASSWORD='|LabNote42:fake|'",
    "For the demo, password: |empty-vault-demo|",
    "The temporary password was |never-seen-demo!|",
    "My recovery code is |Z9-NOSVC-5531|",
    "The password for this lab is |N0Site-Bear!37|",
    "They assigned |no-login.apricot-89| as my password.",
    'Draft: login(password="|silver ink offline6|")',
    "Can you redact this?\npassphrase = '|no tenant created|'",
    "Access code: |59102659|", "set_password('|testOnly$rabbit91|')",
    "My password equals |DUMMY_nonservice_24|",
    "Temporary password is |expired old tree mock|","パスワード: |TestNoAccess-7|"],
 "api_key":["The API key is |NoDeployment-Crab117!|",'API_KEY="|local.mock.key-711|"',
    "test:\n  api_key: |sample.fake.2026.Q|",'set_api_key("|doNotDeploy303.x|")',
    "api credential: |demo04-hollow-pine|","Remove this:\nexport SECRET_KEY=|nonservice-draft-407|"],
 "access_token":["Auth token is |nolink.draft.414|","Authorization: Bearer |local-dummy-token-000-qa|",
    "New access token: |no_issuer_oyster_63|",'setToken("|invalidSession_b073|")',
    "The token was |MissingIssuer-2229|","Try |fake.draft#81| as the access token"],
 "database":['host = "|postgresql://dry:offline-draft7@null.invalid:5432/example|"',
    "redis setup: |redis://test:NoConnect-077@nowhere.invalid/0|",
    "database url is |mysql://demo:nosql9@not-real.invalid/qa|",
    "connection string: |mongodb://test:local888@no-db.invalid/tasks|"],
 "configuration":['client_secret = "|local_only_moth9|"','{"secret_key":"|no-deploy$33|"}',
    'build:\n  secret_key: "|non-working-990|"',"TOKEN=|NotLive_Lotus-984|"],
 "mixed":["Email |draft-owner@none.invalid|.\nMy PIN is |381299|",
    'my password is |testONLY777|\napi_key="|no-cloud-example.883|"'],
 "email":["Forward to |demo-mail@qa.invalid|","cc: |imaginary@studio.invalid|, thanks!"],
 "upi":["UPI ID |fiction.draft@okaxis|"]
}
ORDINARY={
 "technical":[
    "function readPassword(config) { return config.password; }","const token = process.env.ACCESS_TOKEN;",
    "AUTH_KEY=$SERVICE_KEY",'password = os.environ["DB_PASSWORD"]',
    "if (token == null) return false;","password: <YOUR_PASSWORD>",
    'echo "$API_KEY"',"const account = settings.profile.name;",
    "api_key = cfg.public_key","secret_key={{ vault.key }}",
    "JSON schema requires a password field.","CREATE TABLE contacts (id integer);",
    "Build failed with exit status 143.","The cache key is the commit digest.",
    "SHA256: c4fb2ab56a1c50fe459f6b099f33c0bd6ae0184ea6ef554adb03cb0666d48cbf",
    "Change ID f3137196-4303-4095-beaf-03ce1d328acb",
    "Our callback is https://draft.invalid/callback","curl --help",
    "CHANGELOG — new authentication flow","What is the YAML syntax for a list?"],
 "support":[
    "I cannot remember my login password.","My password is invalid after every reset.",
    "Does the password have to be long?","Your password is wrong.",
    "Type a passphrase into the prompt.","Never use a birthday as your password.",
    "Why is my PIN required twice?","Can users request a new recovery code?",
    "The access token is missing.","An API key is required for uploads.",
    "Please delete the old secret from the docs.","How does a bearer token work?",
    "An access code is not a password.","My password is too short.",
    "क्या पासवर्ड बदलना होगा?","kya mera login sahi hai?",
    "Ticket ref #8218897254","Order ID 7513368420",
    "The placeholder is a public identifier.","The status is invalid or expired."],
 "everyday":[
    "Do we still have two seats?","Correct my Hindi grammar, please.",
    "Draft a reply to the venue.","Budget estimate INR 31,000.",
    "Maple House\nThursdays at 11","What is 84 / 12?","Review my design notes 🏡",
    "Please give me a short title for this issue.","Requesting a schedule change",
    "Summarize paragraphs 2–4","New build 60.4.20261214","Happy anniversary!",
    "Décembre à Lyon","When will the train arrive?","नया मसौदा लिखें",
    "The library opens at 09:15.","I lost the room key.","Session expired. Reload.",
    "Plan a weekend walk","Please send the purchase receipt."]
}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--engine",type=Path,default=Path(__file__).resolve().parents[1]/"engine")
    historical={r[2] for r in scoring.rows()}
    scoring.POS,scoring.NEG=DRAFTS,ORDINARY
    assert not historical.intersection(r[2] for r in scoring.rows())
    print(json.dumps(scoring.main(parser.parse_args().engine),sort_keys=True,indent=2))
