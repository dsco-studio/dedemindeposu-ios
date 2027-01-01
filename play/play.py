#!/usr/bin/env python3
"""Google Play yayin araci (anahtarsiz: GitHub kimligi -> robot hesap -> Play Developer API).
play_istek.json ile calisir: {"islem": "durum|yukle|fiyat|...", ...}"""
import json, os, sys, urllib.request, urllib.parse, urllib.error, time
HAVUZ = "projects/463026299413/locations/global/workloadIdentityPools/github/providers/depo"
ROBOT = "play-yayin@dsco-yayin-robotu.iam.gserviceaccount.com"
PAKET = {"cay": "com.dsco.cayocagi", "hali": "com.dsco.dedemindeposu", "lokum": "com.dsco.lokumustasi", "ucteuc": "com.dsco.ucteuc", "vizir": "com.dsco.vizir", "pati": "com.dsco.pativapuru", "misafir": "com.dsco.misafir", "tikir": "com.dsco.tikirtikir"}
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
        print("   varsayilan dil", P.al(p, f"/edits/{e}/details").get("defaultLanguage"))
        L = P.al(p, f"/edits/{e}/listings").get("listings", [])
        for l in L: print("   sayfa", l["language"], "|", l.get("title"), "|", l.get("shortDescription", "")[:60], "| video", l.get("video", "") or "yok")
        try: http(API + p + f"/edits/{e}", bas=P.b, yontem="DELETE", ham=True)
        except SystemExit as x: print(x)

def firebase(oyunlar):
    """Dort oyunun Firebase ayar dosyalarini okur (yalniz goruntuleme yetkisi); dosyalar uygulamanin icinde acik gider, gizli degildir."""
    t = belirtec(["https://www.googleapis.com/auth/firebase.readonly", "https://www.googleapis.com/auth/cloud-platform.read-only"]); b = {"Authorization": "Bearer " + t}
    F = "https://firebase.googleapis.com/v1beta1/"; pr = {"lokum": "dsco-lokum-ustasi", "ucteuc": "dsco-ucte-uc", "vizir": "dsco-vizir", "pati": "dsco-yayin-robotu", "misafir": "dsco-yayin-robotu", "tikir": "dsco-yayin-robotu"}
    for o in oyunlar:
        for tur in ("iosApps", "androidApps"):
            for a in http(F + f"projects/{pr[o]}/{tur}", bas=b).get("apps", []):
                c = http(F + a["name"] + "/config", bas=b)
                print(f"DOSYA {o} {c['configFilename']} {a['appId']} {c['configFileContents']}")

def dene(url, data=None, bas=None):
    try: return http(url, data, bas)
    except SystemExit as x: return {"HATA": str(x)[:700]}

def olcum(I):
    """Reklam ve yukleme sayilari (yalniz okuma): GA4 (Google Ads baglantili) + Play yukleme raporlari."""
    t = belirtec(["https://www.googleapis.com/auth/analytics.readonly"]); b = {"Authorization": "Bearer " + t}; M = {"hali": "571093633", "pati": "571327750", "cay": "571069778"}
    print("HESAP", json.dumps(dene("https://analyticsadmin.googleapis.com/v1beta/accountSummaries", bas=b), ensure_ascii=False)[:1500])
    for o in I.get("oyunlar", list(M)):
        u = f"https://analyticsdata.googleapis.com/v1beta/properties/{M[o]}:runReport"; g = [{"startDate": I.get("bas", "2026-12-20"), "endDate": "today"}]
        for ad, d, m, f in (("reklam", ["date", "sessionCampaignName"], ["advertiserAdCost", "advertiserAdClicks", "advertiserAdImpressions"], None), ("ilk", ["date", "platform", "firstUserCampaignName", "country"], ["newUsers"], None)):
            r = dene(u, {"dateRanges": g, "dimensions": [{"name": x} for x in d], "metrics": [{"name": x} for x in m], "limit": 500, "orderBys": [{"dimension": {"dimensionName": "date"}}]}, b)
            print("==", o, ad, r.get("HATA", ""))
            for q in r.get("rows", []): print("  ", " | ".join(x["value"] for x in q["dimensionValues"]), "||", " | ".join(x["value"] for x in q["metricValues"]))
    t = belirtec(["https://www.googleapis.com/auth/devstorage.read_only"]); b = {"Authorization": "Bearer " + t}
    for k in ("pubsite_prod_5274085646006560264", "pubsite_prod_rev_5274085646006560264"): print("KOVA", k, json.dumps(dene(f"https://storage.googleapis.com/storage/v1/b/{k}/o?prefix=stats/installs/&maxResults=50", bas=b), ensure_ascii=False)[:900])

def ga(I):
    """GA4 raporlari (yalniz okur). Kayit herkese acik: rakamlar yalniz sifreli basilir (acik_anahtar = benim acik anahtarim). {"sorgu":[{"ad","mulk","d":[..],"m":[..],"bas","son","suz"?,"sinir"?}]}"""
    import zlib
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey as OZ, X25519PublicKey as AC
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    t = belirtec(["https://www.googleapis.com/auth/analytics.readonly"]); b = {"Authorization": "Bearer " + t}; C = {}
    for q in I["sorgu"]:
        g = {"dateRanges": [{"startDate": q.get("bas", "30daysAgo"), "endDate": q.get("son", "today")}], "dimensions": [{"name": x} for x in q.get("d", [])], "metrics": [{"name": x} for x in q.get("m", [])], "limit": q.get("sinir", 5000)}
        if q.get("suz"): g["dimensionFilter"] = q["suz"]
        if q.get("ek"): g.update(q["ek"])
        if q.get("ek", {}).get("cohortSpec"): g.pop("dateRanges")
        if q.get("meta"):
            r = dene(f"https://analyticsdata.googleapis.com/v1beta/properties/{q['mulk']}/metadata", bas=b); C[q["ad"]] = {"hata": r["HATA"]} if "HATA" in r else {"satir": [[x["apiName"], x.get("uiName", ""), str(x.get("customDefinition", False))] for x in r.get("dimensions", [])]}; print("  meta", q["ad"], "HATA" if "HATA" in r else "tamam"); continue
        if q.get("canli"): g.pop("dateRanges", None)      # son 30 dakika (runRealtimeReport): boyutlar eventName, country, city, platform, streamName, appVersion, minutesAgo
        r = dene(f"https://analyticsdata.googleapis.com/v1beta/properties/{q['mulk']}:run{'Realtime' if q.get('canli') else ''}Report", g, b)
        C[q["ad"]] = {"hata": r["HATA"]} if "HATA" in r else {"d": q.get("d", []), "m": q.get("m", []), "satir": [[x["value"] for x in w.get("dimensionValues", [])] + [x["value"] for x in w.get("metricValues", [])] for w in r.get("rows", [])], "kota": r.get("rowCount")}
        print("  sorgu", q["ad"], "HATA " + r["HATA"][:160].replace("\n", " ") if "HATA" in r else "tamam")
    e = OZ.generate(); n = os.urandom(12); k = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"dsco-rapor").derive(e.exchange(AC.from_public_bytes(bytes.fromhex(I["acik_anahtar"]))))
    h = (e.public_key().public_bytes_raw() + n + AESGCM(k).encrypt(n, zlib.compress(json.dumps(C).encode(), 9), None)).hex()
    for i in range(0, len(h), 2000): print("SIFRELI " + h[i:i + 2000])

def vital(I):
    """Android vitals: cokme / yanit vermeme (Play Developer Reporting API, yalniz okur). Kayit herkese acik oldugu icin yanit sifreli basilir. {"sorgu":[{"ad","yol","govde"?}], "acik_anahtar"}"""
    import zlib
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey as OZ, X25519PublicKey as AC
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    t = belirtec(["https://www.googleapis.com/auth/playdeveloperreporting"]); b = {"Authorization": "Bearer " + t}; C = {}
    for q in I["sorgu"]:
        r = dene("https://playdeveloperreporting.googleapis.com/v1beta1/" + q["yol"], q.get("govde"), b); C[q["ad"]] = r; print("  sorgu", q["ad"], "HATA " + r["HATA"][:260].replace("\n", " ") if "HATA" in r else "tamam")
    e = OZ.generate(); n = os.urandom(12); k = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"dsco-rapor").derive(e.exchange(AC.from_public_bytes(bytes.fromhex(I["acik_anahtar"]))))
    h = (e.public_key().public_bytes_raw() + n + AESGCM(k).encrypt(n, zlib.compress(json.dumps(C).encode(), 9), None)).hex()
    for i in range(0, len(h), 2000): print("SIFRELI " + h[i:i + 2000])

def uretim_dene(P, I):
    """Uretim izni var mi (hicbir sey yayinlanmaz): duzenleme acilir, uretim kanalina surum yazilir, yalniz DOGRULANIR ve duzenleme silinir."""
    for o in I["oyunlar"]:
        p = PAKET[o]; e = P.duzenle(p); print("==", o); kod = str(I["kod"][o])
        for k in ("production", "alpha"):
            u = dene(API + p + f"/edits/{e}/countryAvailability/{k}", bas=P.b); print("  ulke", k, u.get("HATA") or (len(u.get("countries", [])), "digerleri", u.get("restOfWorld"), "eslitest", u.get("syncWithProduction"), " ".join(c["countryCode"] for c in u.get("countries", []))[:900]))
        try: r = P.gonder(p, f"/edits/{e}/tracks/production", {"track": "production", "releases": [{"versionCodes": [kod], "status": "completed"}]}, "PUT"); print("  kanal", json.dumps(r)[:300]); print("  dogrulama", json.dumps(P.gonder(p, f"/edits/{e}:validate"))[:300])
        except SystemExit as x: print("  ", str(x)[:900])
        try: http(API + p + f"/edits/{e}", bas=P.b, yontem="DELETE", ham=True); print("  duzenleme silindi")
        except SystemExit as x: print(x)

# paketin asil yeri (gizli depolar; gece/buyume/play_sira.sh buradan okuyup kasaya koyar)
KAYNAK = {"cay": ("cayocagi", "v3-android"), "hali": ("dedemindeposu", "v3-android"), "ucteuc": ("dedemindeposu", "imzali-ucteuc"), "vizir": ("dedemindeposu", "imzali-vizir"), "pati": ("dedemindeposu", "imzali-pati"), "misafir": ("dedemindeposu", "imzali-misafir"), "tikir": ("dedemindeposu", "imzali-tikir"), "lokum": ("lokumustasi", "lu3-android-imzali")}
YUK = "https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/"

def klon(depo, dal, yol):
    import subprocess, shutil
    shutil.rmtree(yol, ignore_errors=True); subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", dal, f"https://github.com/dsco-studio/{depo}.git", yol], check=True)

def yukle(P, I, e=None):
    """Yeni AAB'yi kapali test izine koyar (URETIME DOKUNMAZ). {"oyun","notlar":{dil:metin},"iz":"alpha"}"""
    import glob
    o = I["oyun"]; p = PAKET[o]; iz = I.get("iz", "alpha")
    if iz not in ("alpha", "internal"): raise SystemExit("yalniz test izleri: " + iz)
    if I.get("kaynak"): klon(*I["kaynak"], "aab")
    else:      # oyun depolari gizli: paket bu depodaki SIFRELI "kasa-<oyun>-aab" dalindan gelir (gece/kasa/kasa.sh koyar)
        klon("dedemindeposu-ios", f"kasa-{o}-aab", "aab"); from kasa_ac import ac; ac("aab")
    L = sorted(glob.glob("aab/*.aab.part-*")) or sorted(glob.glob("aab/*.aab")); ad = os.path.basename(L[0]).split(".part-")[0]; veri = b"".join(open(x, "rb").read() for x in L); print("  dosya", ad, len(veri) // 1024, "KB")
    tek = e is None; e = e or P.duzenle(p); N = I.get("notlar") or json.load(open(f"play/sayfa/{o}_not.json"))
    r = http(YUK + p + f"/edits/{e}/bundles?uploadType=media", veri, dict(P.b, **{"Content-Type": "application/octet-stream"}), sure=1200); v = r["versionCode"]; print("  yuklendi, surum kodu", v)
    P.gonder(p, f"/edits/{e}/tracks/{iz}", {"track": iz, "releases": [{"name": ad.split("-")[1], "versionCodes": [str(v)], "status": "completed", "releaseNotes": [{"language": d, "text": t[:500]} for d, t in N.items()]}]}, "PUT"); print("  iz", iz, ad)
    if tek: kaydet(P, p, e)
    return e

def kaydet(P, p, e):
    try: P.gonder(p, f"/edits/{e}:commit"); print("  KAYDEDILDI (Google incelemesine kendiliginden gider)")
    except SystemExit as x:
        if "changesNotSentForReview" not in str(x): raise
        P.gonder(p, f"/edits/{e}:commit?changesNotSentForReview=true"); print("  KAYDEDILDI ama incelemeye elle gonderilmeli")

def sayfa(P, I, e=None):
    """Magaza sayfasi: metin, video, gorseller. {"oyun","diller":{dil:{title,shortDescription,fullDescription,video,gorsel:[yol],kapak:yol}},"depo":[ad,dal]}"""
    o = I["oyun"]; p = PAKET[o]; D = I["diller"] if "diller" in I else json.load(open(I["dosya"])); D = D.get("diller", D)
    if I.get("depo"): klon(*I["depo"], "gorsel")
    tek = e is None; e = e or P.duzenle(p); eski = {l["language"]: l for l in P.al(p, f"/edits/{e}/listings").get("listings", [])}
    for d, x in D.items():
        l = {k: eski.get(d, {}).get(k, "") for k in ("title", "shortDescription", "fullDescription", "video")}; l.update({k: x[k] for k in l if k in x}); l["language"] = d
        for k, n in (("title", 30), ("shortDescription", 80), ("fullDescription", 4000)):
            if len(l[k]) > n: raise SystemExit(f"UZUN {d} {k} {len(l[k])}")
        P.gonder(p, f"/edits/{e}/listings/{d}", l, "PUT"); print("  metin", d, l["title"], "| video", l["video"] or "yok")
        for tur, L in (("phoneScreenshots", x.get("gorsel", [])), ("sevenInchScreenshots", x.get("tablet", [])), ("tenInchScreenshots", x.get("tablet", [])), ("featureGraphic", [x["kapak"]] if x.get("kapak") else []), ("icon", [x["ikon"]] if x.get("ikon") else [])):
            if not L: continue
            http(API + p + f"/edits/{e}/listings/{d}/{tur}", bas=P.b, yontem="DELETE", ham=True)
            for f in L: http(YUK + p + f"/edits/{e}/listings/{d}/{tur}?uploadType=media", open("gorsel/" + f, "rb").read(), dict(P.b, **{"Content-Type": "image/png" if f.endswith("png") else "image/jpeg"}))
            print("  gorsel", d, tur, len(L))
    if tek: kaydet(P, p, e)
    return e

def ikon_kopya(P, I):
    """Bir dildeki magaza simgesini baska dile aynen kopyalar. {"oyun","kaynak":"tr-TR","hedef":["en-US"]}"""
    import hashlib, struct
    o = I["oyun"]; p = PAKET[o]; e = P.duzenle(p); g = P.al(p, f"/edits/{e}/listings/{I['kaynak']}/icon").get("images", [])
    if len(g) != 1: raise SystemExit("DUR: kaynak dilde simge yok")
    veri = None
    for ek in ("=s0", "=s512", "=w512-h512", ""):
        try: v = http(g[0]["url"] + ek, bas={}, ham=True)
        except SystemExit as x: print("  indirilemedi", ek, str(x)[:120]); continue
        if v[:8] == b"\x89PNG\r\n\x1a\n":
            en, boy = struct.unpack(">II", v[16:24]); print("  indi", ek or "(eksiz)", en, "x", boy, len(v) // 1024, "KB", hashlib.sha256(v).hexdigest()[:16], "kaynak", g[0].get("sha256", "")[:16])
            if (en, boy) == (512, 512): veri = v; break
        else: print("  PNG degil", ek, v[:12])
    if not veri: raise SystemExit("DUR: 512x512 PNG bulunamadi")
    for d in I["hedef"]:
        http(API + p + f"/edits/{e}/listings/{d}/icon", bas=P.b, yontem="DELETE", ham=True)
        r = http(YUK + p + f"/edits/{e}/listings/{d}/icon?uploadType=media", veri, dict(P.b, **{"Content-Type": "image/png"})); print("  simge", d, (r.get("image") or {}).get("sha256", "")[:16])
    kaydet(P, p, e)

def gorsel_oku(P, I):
    """Magaza gorsellerinin ozetleri (yalniz okur): her dilde ikon ve one cikan gorselin sha256 degeri."""
    for o in I["oyunlar"]:
        p = PAKET[o]; e = P.duzenle(p); print("==", o)
        for l in P.al(p, f"/edits/{e}/listings").get("listings", []):
            d = l["language"]; print("  ", d, l["title"], "|", {t: [(x.get("sha256") or x.get("sha1") or "")[:16] for x in P.al(p, f"/edits/{e}/listings/{d}/{t}").get("images", [])] for t in ("icon", "featureGraphic")}, "| video", l.get("video", "yok"))
        http(API + p + f"/edits/{e}", bas=P.b, yontem="DELETE", ham=True)

EEA_UK = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IS IE IT LV LI LT LU MT NL NO PL PT RO SK SI ES SE GB".split()
def uretime_al(P, I):
    """Kapali testteki (alpha) surumu uretime tasir; yalniz Serkan'in o surum icin acik onayindan sonra. {"oyun","kod","ad","notlar"?:{dil:metin}}
    Ulke listesine DOKUNMAZ; once Avrupa Ekonomik Alani + Birlesik Krallik'in kapali oldugunu denetler (8 Ara karari)."""
    o = I["oyun"]; p = PAKET[o]; kod = str(I["kod"]); e = P.duzenle(p)
    T = {t["track"]: t.get("releases", []) for t in P.al(p, f"/edits/{e}/tracks").get("tracks", [])}
    for k in ("production", "alpha"): print("  ", k, [(r.get("name"), r.get("versionCodes"), r.get("status")) for r in T.get(k, [])])
    if not any(kod in r.get("versionCodes", []) for r in T.get("alpha", [])): raise SystemExit("DUR: bu kod kapali testte yok " + kod)
    if any(int(k) >= int(kod) for r in T.get("production", []) for k in r.get("versionCodes", [])): raise SystemExit("DUR: uretimde ayni ya da daha yeni kod var")
    u = P.al(p, f"/edits/{e}/countryAvailability/production"); U = {c["countryCode"] for c in u.get("countries", [])}; ac = sorted(U & set(EEA_UK)); print("   uretim ulkesi", len(U), "digerleri", u.get("restOfWorld"), "| acik AEA/BK:", ac or "yok")
    if ac or not U: raise SystemExit("DUR: ulke listesi beklenen gibi degil")
    N = I.get("notlar") or json.load(open(f"play/sayfa/{o}_not.json", encoding="utf-8"))
    P.gonder(p, f"/edits/{e}/tracks/production", {"track": "production", "releases": [{"name": I["ad"], "versionCodes": [kod], "status": "completed", "releaseNotes": [{"language": d, "text": t[:500]} for d, t in N.items()]}]}, "PUT")
    if I.get("dene"): print("  dogrulama", json.dumps(P.gonder(p, f"/edits/{e}:validate"))[:300]); http(API + p + f"/edits/{e}", bas=P.b, yontem="DELETE", ham=True); print("  yalniz denendi, kaydedilmedi"); return
    kaydet(P, p, e)

def sayfa_oku(P, oyunlar):
    """Magazadaki sayfa metinleri hazir dosyayla ayni mi (yalniz okur)."""
    for o in oyunlar:
        p = PAKET[o]; e = P.duzenle(p); D = json.load(open(f"play/sayfa/{o}.json", encoding="utf-8")); D = D.get("diller", D); L = {l["language"]: l for l in P.al(p, f"/edits/{e}/listings").get("listings", [])}; print("==", o)
        for d in sorted(set(D) | set(L)):
            n = {t: len(dene(API + p + f"/edits/{e}/listings/{d}/{t}", bas=P.b).get("images", [])) for t in ("phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots", "featureGraphic", "icon")} if d in L else {}
            print("  ", d, {k: ("ayni" if L.get(d, {}).get(k, "").strip() == D.get(d, {}).get(k, "").strip() else "FARKLI %d/%d" % (len(L.get(d, {}).get(k, "")), len(D.get(d, {}).get(k, "")))) for k in ("title", "shortDescription", "fullDescription")}, n)
        http(API + p + f"/edits/{e}", bas=P.b, yontem="DELETE", ham=True)

def fiyat(P, I):
    """{"degis":{"cay":{"com.dsco.cayocagi.noads":{"TR":"99.99"}}}}: yalniz yazilan ulkenin fiyati degisir, digerleri aynen kalir"""
    for o, U in I["degis"].items():
        p = PAKET[o]
        for u, B in U.items():
            x = P.al(p, f"/oneTimeProducts/{u}"); say = 0
            for s_ in x["purchaseOptions"]:
                for c in s_.get("regionalPricingAndAvailabilityConfigs", []):
                    if c["regionCode"] in B:
                        t, k = B[c["regionCode"]].split("."); eski = c["price"].get("units", "0") + "." + str(c["price"].get("nanos", 0) // 10**7).zfill(2)
                        c["price"] = {"currencyCode": c["price"]["currencyCode"], "units": t, "nanos": int(k.ljust(2, "0")) * 10**7}; print("  ", o, u, c["regionCode"], eski, "->", B[c["regionCode"]]); say += 1
            if say: P.gonder(p, f"/onetimeproducts/{u}?updateMask=purchaseOptions&regionsVersion.version={urllib.parse.quote(x['regionsVersion']['version'])}", x, "PATCH"); print("   yazildi")

def urunler(P, oyunlar):
    for o in oyunlar:
        p = PAKET[o]; print("==", o)
        try:
            for x in P.al(p, "/oneTimeProducts?pageSize=100").get("oneTimeProducts", []):
                for s_ in x.get("purchaseOptions", []):
                    tr = [c for c in s_.get("regionalPricingAndAvailabilityConfigs", []) if c["regionCode"] in ("TR", "US")]; print("  ", x["productId"], s_.get("purchaseOptionId"), s_.get("state"), [(c["regionCode"], c.get("price", {}).get("units"), c.get("price", {}).get("nanos", 0) // 10**7, c.get("price", {}).get("currencyCode")) for c in tr], "ulke", len(s_.get("regionalPricingAndAvailabilityConfigs", [])))
        except SystemExit as x: print("  ", str(x)[:300])

def urun_dil(P, I):
    """Uygulama ici urunlerin ad ve aciklamalari. Istekte "dosya" yoksa yalniz okur; varsa {oyun:{urun:{dil:[ad,aciklama]}}} dosyasindaki dilleri EKLER, var olan dile dokunmaz."""
    D = json.load(open(I["dosya"], encoding="utf-8")) if I.get("dosya") else {}
    for o in I["oyunlar"]:
        p = PAKET[o]; print("==", o)
        for x in P.al(p, "/oneTimeProducts?pageSize=100").get("oneTimeProducts", []):
            u = x["productId"]; L = x.get("listings", []); print("  ", u, json.dumps({l["languageCode"]: [l["title"], l["description"]] for l in L}, ensure_ascii=False))
            yeni = [{"languageCode": d, "title": t[0], "description": t[1]} for d, t in D.get(o, {}).get(u, {}).items() if d not in {l["languageCode"] for l in L}]
            for l in yeni:
                if len(l["title"]) > 55 or len(l["description"]) > 200: raise SystemExit("UZUN " + u)
            if yeni:
                x["listings"] = L + yeni; r = P.gonder(p, f"/onetimeproducts/{u}?updateMask=listings&regionsVersion.version={urllib.parse.quote(x['regionsVersion']['version'])}", x, "PATCH"); print("      eklendi ->", [l["languageCode"] for l in r.get("listings", [])])

def anadil(P, I):
    """Varsayilan dil: cevirisi olmayan dillerde gorseller bu dilden gosterilir. istek "anadil":"en-US" varsa degistirir (Serkan'in onayi sart), yoksa yalniz okur."""
    h = I.get("anadil")
    for o in I["oyunlar"]:
        p = PAKET[o]; e = P.duzenle(p); d = P.al(p, f"/edits/{e}/details"); H = h or "en-US"; L = [l["language"] for l in P.al(p, f"/edits/{e}/listings").get("listings", [])]
        G = {t: len(P.al(p, f"/edits/{e}/listings/{H}/{t}").get("images", [])) for t in ("icon", "featureGraphic", "phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots")} if H in L else {}
        print("==", o, "varsayilan dil", d.get("defaultLanguage"), "| istenen", h or "(yalniz okuma)", "|", H, "gorselleri", G)
        if h and h in L and G["icon"] and G["featureGraphic"] and G["phoneScreenshots"] >= 2 and d.get("defaultLanguage") != h:
            print("   yeni", P.gonder(p, f"/edits/{e}/details", {"defaultLanguage": h}, "PATCH").get("defaultLanguage")); kaydet(P, p, e)
        else: http(API + p + f"/edits/{e}", bas=P.b, yontem="DELETE", ham=True)

def yorum(P, oyunlar):
    """Magazadaki yazili yorumlar (son 7 gun, herkese acik bilgi; ad yazdirilmaz, yalniz okur)."""
    for o in oyunlar:
        r = dene(API + PAKET[o] + "/reviews?maxResults=50", bas=P.b); L = (r or {}).get("reviews", []) if isinstance(r, dict) else []
        print("==", o, "yorum", len(L) if isinstance(r, dict) else r)
        for x in L:
            for c in x.get("comments", []):
                u = c.get("userComment"); d = c.get("developerComment")
                if u: print("  ", u.get("starRating"), u.get("reviewerLanguage"), u.get("appVersionName"), u.get("androidOsVersion"), "|", (u.get("text") or "").strip().replace("\n", " ")[:400])
                if d: print("     yanitimiz:", (d.get("text") or "")[:200])

def urun_kopya(P, I):
    """Yeni oyunun uygulama ici urunlerini, fiyatlari AYNI olan kardes oyundan kopyalayarak acar ve etkinlestirir. Var olan urune dokunmaz.
    {"kaynak":"misafir","oyun":"tikir","dosya":"play/sayfa/tikir_urun.json"} dosya: {urun kimligi:{dil:[ad,aciklama]}}. "oku":true -> kaynagin ham kaydini yazar, hicbir sey degistirmez."""
    k = PAKET[I["kaynak"]]; L = P.al(k, "/oneTimeProducts?pageSize=100").get("oneTimeProducts", [])
    if I.get("oku"):
        for x in L[:1]:
            for s_ in x.get("purchaseOptions", []): s_["regionalPricingAndAvailabilityConfigs"] = s_.get("regionalPricingAndAvailabilityConfigs", [])[:2]
            print(json.dumps(x, ensure_ascii=False, indent=1))
        return
    p = PAKET[I["oyun"]]; D = json.load(open(I["dosya"], encoding="utf-8")); var = {x["productId"] for x in P.al(p, "/oneTimeProducts?pageSize=100").get("oneTimeProducts", [])}
    for x in L:
        u = p + x["productId"][len(k):]
        if u not in D: print("  metni yok, atlandi", u); continue
        if u in var: print("  zaten var", u); continue
        y = {"packageName": p, "productId": u, "listings": [{"languageCode": d, "title": t[0], "description": t[1]} for d, t in D[u].items()]}
        for l in y["listings"]:
            if len(l["title"]) > 55 or len(l["description"]) > 200: raise SystemExit("UZUN " + u + " " + l["languageCode"])
        maske = ["listings", "purchaseOptions"]
        if "taxAndComplianceSettings" in x: y["taxAndComplianceSettings"] = x["taxAndComplianceSettings"]; maske.append("taxAndComplianceSettings")
        y["purchaseOptions"] = [{a: o[a] for a in o if a != "state"} for o in x["purchaseOptions"]]
        r = P.gonder(p, f"/onetimeproducts/{u}?allowMissing=true&updateMask={','.join(maske)}&regionsVersion.version={urllib.parse.quote(x['regionsVersion']['version'])}", y, "PATCH"); print("  acildi", u, [l["languageCode"] for l in r.get("listings", [])])
        for o in r.get("purchaseOptions", []):
            if o.get("state") == "ACTIVE": continue
            P.gonder(p, f"/oneTimeProducts/{u}/purchaseOptions:batchUpdateStates", {"requests": [{"activatePurchaseOptionRequest": {"packageName": p, "productId": u, "purchaseOptionId": o["purchaseOptionId"]}}]}); print("   etkinlestirildi", o["purchaseOptionId"])
    urunler(P, [I["oyun"]])

if __name__ == "__main__":
    I = json.load(open("play_istek.json")); oy = I.get("oyunlar") or list(PAKET)
    if I["islem"] == "firebase": firebase(oy); sys.exit()
    if I["islem"] == "olcum": olcum(I); sys.exit()
    if I["islem"] == "ga": ga(I); sys.exit()
    if I["islem"] == "vital": vital(I); sys.exit()
    P = Play()
    if I["islem"] == "durum": durum(P, oy)
    if I["islem"] == "yorum": yorum(P, oy)
    if I["islem"] == "uretim_dene": uretim_dene(P, I)
    if I["islem"] == "yukle": yukle(P, I)
    if I["islem"] == "sayfa": sayfa(P, I)
    if I["islem"] == "uretime_al": uretime_al(P, I)
    if I["islem"] == "sayfa_oku": sayfa_oku(P, oy)
    if I["islem"] == "ikon_kopya": ikon_kopya(P, I)
    if I["islem"] == "gorsel_oku": gorsel_oku(P, dict(I, oyunlar=oy))
    if I["islem"] == "urun_dil": urun_dil(P, dict(I, oyunlar=oy))
    if I["islem"] == "anadil": anadil(P, dict(I, oyunlar=oy))
    if I["islem"] == "ikisi": e = P.duzenle(PAKET[I["oyun"]]); sayfa(P, I, e); yukle(P, I, e); kaydet(P, PAKET[I["oyun"]], e)
    if I["islem"] == "urunler": urunler(P, oy)
    if I["islem"] == "urun_kopya": urun_kopya(P, I)
    if I["islem"] == "fiyat": fiyat(P, I)
