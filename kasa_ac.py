"""Sifreli kopyayi (kasa) acar: python3 kasa_ac.py <klasor>. Klasorde kasa.json + *.kasa vardir; ozgun dosyalar yerine yazilir, sifreliler silinir.
Kasa, herkese acik depoda gizli depodaki paketi tasimak icindir: yalniz bu deponun gizli anahtari (ASC_KEY_P8 / P8) acabilir. Ekrana icerik basilmaz."""
import hashlib, json, os, sys


def ac(k, p8=None):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    p8 = p8 or os.environ.get("ASC_KEY_P8") or os.environ["P8"]
    m = json.load(open(os.path.join(k, "kasa.json")))
    oz = X25519PrivateKey.from_private_bytes(hashlib.sha256(b"dsco-istek" + p8.encode()).digest())
    s = oz.exchange(X25519PublicKey.from_public_bytes(bytes.fromhex(m["e"])))
    anahtar = AESGCM(HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"dsco-kasa").derive(s)).decrypt(bytes.fromhex(m["n"]), bytes.fromhex(m["k"]), b"kasa")
    a = AESGCM(anahtar); top = 0
    for d in m["dosyalar"]:
        y = os.path.join(k, d["kasa"]); v = a.decrypt(bytes.fromhex(d["n"]), open(y, "rb").read(), d["ad"].encode())
        if hashlib.sha256(v).hexdigest() != d["sha256"]: raise SystemExit("kasa: dosya bozuk")
        h = os.path.normpath(os.path.join(k, d["ad"]))
        if not h.startswith(os.path.normpath(k) + os.sep): raise SystemExit("kasa: yol disarida")
        os.makedirs(os.path.dirname(h), exist_ok=True); open(h, "wb").write(v); os.remove(y); top += len(v)
    os.remove(os.path.join(k, "kasa.json")); print("kasa acildi:", len(m["dosyalar"]), "dosya,", top // 1048576, "MB")


if __name__ == "__main__":
    ac(sys.argv[1])
