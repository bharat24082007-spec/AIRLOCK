"""Independent Phase 5 text evaluation using the original case-level scorer."""
import json
from pathlib import Path
import sys
import argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import drafts
import independent as scoring

POS={
 "password":[
    "Note\nEnter |Offline-Park.321| as the password",
    "My password for the portal is |SandTableNoUse17!|",
    "パスワード：|試験だけ63|",
    "They chose |NotLiveUnderpass991| as my password yesterday.",
    "Staging login PIN: |250417|","The access code was |00801202|",
    "I use |Draft.Willow_11| as my passphrase",
    "My password for the new workspace is |NoSite-Peach8|",
    "My passphrase is |copper pebbles paper shadows|",
    "Here is the log:\nPWD='|nil-session_27|'",
    "One more line:\npassword = '|local-krill.002|' # rotate",
    "Try: export APP_PASSWORD='|bird-demo-399|'",
    'setPassword("|not_a_login473!|")',"पासवर्ड है |अमान्य-उदाहरण97|",
    "Pin hai |061822|","My recovery code is |QA0404-XX-DUMMY|",
    "Our access phrase reads |not-deployed-rain-687|.",
    "Shell: connect --password '|dry-run-0033|'",
    "Draft XML <password>|locallyFake21!|</password>",
    'cfg={"password":"|StubAccount-027|"}'],
 "api_key":[
    "My API key was |FakeApiShelf!23|", "api_key='|not-issued-555-owl|'",
    "export API_KEY=|OnlyInADoc771|", 'set_api_key("|local_key_1118|")',
    "api credential is |Documentation.x042|","Demo API key: |NoTenant_Alpine_04|"],
 "configuration":[
    "copy secret_key=|test_only_804967|", 'client_secret="|dummy-screen-7711|"',
    "SECRET_KEY: |no-site-3302|","[lab]\ntoken=|no-login-78235|"],
 "database":[
    "DSN |postgres://guest:qa-only-41@db.invalid/workshop|",
    "connection string: |mysql://zero:dummy11@none.invalid/tmp|",
    "Example |rediss://demo:invalid88@unavailable.invalid:6277/1|",
    "My database url is |mongodb://username:dummy93@empty.invalid/db|"],
 "access_token":[
    "setToken('|NonfunctionalSession-313|')","token is |offline.31.rail|",
    "access token: |stub-only-review-321|","Authorization: Bearer |qa-document-main-1718|"],
 "mixed":["|policy-lab@no-mail.invalid|\nPIN is |558801|",
    "My password is |demo-gate-78|\nCC |fictional.user@domain.invalid|"],
 "email":["Page 4 of 6\n|test-owner@case.invalid|","Reply to |demo.box@local.invalid|"]}

NEG={
 "help":[
    "What is a good passphrase?", "The login password is missing.", "The login passcode is expired.",
    "Is the new pin case-sensitive?", "The password field should be required.",
    "A passcode is not an account.", "Select a secure password.",
    "Your password is weak. Please reset it.", "Access code required on Tuesdays",
    "Please delete your temporary passphrase.", "We store only a verifier.",
    "What do I need to do to reset my password?", "आपका कोड क्या है?",
    "Write a paragraph about passphrases.", "認証方法を変更する",
    "Read the key management guide.", "Never email a login secret.",
    "Access denied. Check the token lifetime.", "The API key is optional.",
    "Generate a placeholder, then remove it."],
 "code":[
    "password = settings.password", "const pin = form.querySelector('input');",
    "APP_TOKEN=$SESSION_TOKEN", "if (password === undefined) return false;",
    "os.getenv('DATABASE_URL')", "security: {enabled: true}", "APP_MODE=stage",
    "schema.password.required = true", "download-checksum: 5c14984fe31f7e79973bbb33ce9af155",
    "session_id=056446da-68dd-4134-aeef-6d3cf424a56c",
    "signIn(user, password)", "git diff --stat", "private int count = 18;",
    "SELECT username FROM demo WHERE active = 0", "token = getToken()",
    "test-key-name: window-size", "JSON.parse(input)", "### API token policy",
    "archive.zip/notes.md", "printenv PATH"],
 "ordinary":[
    "Minutes, April 16th", "Which day is the workshop?", "Blue sky above the lake.",
    "Signal tower, assembly instructions", "Translate the first three lines.",
    "The key to this puzzle is a map.", "Explain how to make tea.", "Revision 32, page 17.",
    "Formatting issue with bold fonts", "Which platform is the bus on?", "A postcard from the beach",
    "First name or surname?", "Ticket reference 8173352817", "Batch number 9420100782",
    "Report 2027/Q3", "Personal expenses are omitted.", "साप्ताहिक योजना",
    "Run number 455301", "Déjeuner vendredi", "Please compress this picture."]}

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--engine",type=Path,default=Path(__file__).resolve().parents[1]/"engine")
    old={r[2] for r in scoring.rows()}
    scoring.POS,scoring.NEG=drafts.DRAFTS,drafts.ORDINARY
    old.update(r[2] for r in scoring.rows())
    scoring.POS,scoring.NEG=POS,NEG
    assert not old.intersection(r[2] for r in scoring.rows())
    print(json.dumps(scoring.main(ap.parse_args().engine),sort_keys=True,indent=2))
