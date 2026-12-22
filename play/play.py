#!/usr/bin/env python3
"""Google Play yayin araci (anahtarsiz: GitHub kimligi -> robot hesap -> Play Developer API).
play_istek.json ile calisir: {"islem": "durum|yukle|fiyat|...", ...}"""
import json, os, sys, urllib.request, urllib.parse, urllib.error, time
HAVUZ = "projects/463026299413/locations/global/workloadIdentityPools/github/providers/depo"
ROBOT = "play-yayin@dsco-yayin-robotu.iam.gserviceaccount.com"
PAKET = {"cay": "com.dsco.cayocagi", "hali": "com.dsco.dedemindeposu", "lokum": "com.dsco.lokumustasi", "ucteuc": "com.dsco.ucteuc", "vizir": "com.dsco.vizir", "pati": "com.dsco.pativapuru"}
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"

def http(url, data=None, bas=None, yontem=None, ham=False, sure=600):
    b = dict(bas or {})
    if data is not None and not isinstance(data, (bytes, bytearray)):
        data = json.dumps(data).encode(); b.setdefault("Content-Type", "application/json")
    r = urllib.request.Request(url, data=data, headers=b, method=yontem or ("POST" if data is not None else "GET"))
    for i in range(4):
        try:
            with urllib.request.urlopen(r, timeout=sure) as f:
                t = f.read(); return t if ham else (json.loads(t) if t else {})
        except urllib.error.HTTPError as e:
            g = e.read().decode(errors="replace")
            if e.code in (500, 502, 503) and i < 3: time.sleep(5 * (i + 1)); continue
            raise SystemExit(f"HTTP {e.code} {yontem or ''} {url.split('?')[0][-90:]}\n{g[:900]}")

def belirtec(kapsam):
    u = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=" + urllib.parse.quote("https://iam.googleapis.com/" + HAVUZ, safe="")
    jwt = http(u, bas={"Authorization": "bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})["value"]
    s = http("https://sts.googleapis.com/v1/token", {"grantType": "urn:ietf:params:oauth:grant-type:token-exchange", "audience": "//iam.googleapis.com/" + HAVUZ, "scope": "https://www.googleapis.com/auth/cloud-platform", "requestedTokenType": "urn:ietf:params:oauth:token-type:access_token", "subjectTokenType": "urn:ietf:params:oauth:token-type:jwt", "subjectToken": jwt})
    r = http(f"https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/{ROBOT}:generateAccessToken", {"scope": kapsam, "lifetime": "3600s"}, {"Authorization": "Bearer " + s["access_token"]})
    print("::add-mask::" + r["accessToken"]); return r["accessToken"]

class Play:
    def __init__(s): s.t = belirtec(["https://www.googleapis.com/auth/androidpublisher"]); s.b = {"Authorization": "Bearer " + s.t}
    def al(s, p, yol): return http(API + p + yol, bas=s.b)
    def gonder(s, p, yol, veri=None, yontem="POST"): return http(API + p + yol, veri if veri is not None else {}, s.b, yontem)
    def duzenle(s, p): return s.gonder(p, "/edits")["id"]

def durum(P, oyunlar):
    for o in oyunlar:
        p = PAKET[o]; e = P.duzenle(p)
        print("==", o, p)
        for t in P.al(p, f"/edits/{e}/tracks").get("tracks", []):
            for r in t.get("releases", []): print("  ", t["track"], r.get("status"), r.get("name"), r.get("versionCodes"), [n["language"] for n in r.get("releaseNotes", [])])
        L = P.al(p, f"/edits/{e}/listings").get("listings", [])
        for l in L: print("   sayfa", l["language"], "|", l.get("title"), "|", l.get("shortDescription", "")[:60], "| video", l.get("video", "") or "yok")
        try: http(API + p + f"/edits/{e}", bas=P.b, yontem="DELETE", ham=True)
        except SystemExit as x: print(x)

def firebase(oyunlar):
    """Dort oyunun Firebase ayar dosyalarini okur (yalniz goruntuleme yetkisi); dosyalar uygulamanin icinde acik gider, gizli degildir."""
    t = belirtec(["https://www.googleapis.com/auth/firebase.readonly", "https://www.googleapis.com/auth/cloud-platform.read-only"]); b = {"Authorization": "Bearer " + t}
    F = "https://firebase.googleapis.com/v1beta1/"; pr = {"lokum": "dsco-lokum-ustasi", "ucteuc": "dsco-ucte-uc", "vizir": "dsco-vizir", "pati": "dsco-yayin-robotu"}
    for o in oyunlar:
        for tur in ("iosApps", "androidApps"):
            for a in http(F + f"projects/{pr[o]}/{tur}", bas=b).get("apps", []):
                c = http(F + a["name"] + "/config", bas=b)
                print(f"DOSYA {o} {c['configFilename']} {a['appId']} {c['configFileContents']}")

if __name__ == "__main__":
    I = json.load(open("play_istek.json")); oy = I.get("oyunlar") or list(PAKET)
    if I["islem"] == "firebase": firebase(oy); sys.exit()
    P = Play()
    if I["islem"] == "durum": durum(P, oy)
