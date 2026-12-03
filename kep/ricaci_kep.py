#!/usr/bin/env python3
"""
Ricaci KEP gönderici (kişisel kullanım).

Bir klasördeki dilekçe PDF'lerini e-imza kartıyla tek PIN girişiyle imzalar,
her biri için imzalı (S/MIME) bir KEP iletisi hazırlar ve KEP sağlayıcısının
SMTP sunucusu üzerinden gönderir. Varsayılan "deneme modu"dur: hiçbir şey
göndermez, hazırlanan iletileri out/ klasörüne .eml olarak yazar.

Kullanım:
  python ricaci_kep.py jobs.json                 # deneme: imzala + .eml yaz
  python ricaci_kep.py jobs.json --send          # gerçekten gönder
  python ricaci_kep.py jobs.json --p12 test.p12  # kart yerine test sertifikası

jobs.json örneği (jobs.example.json'a bakın):
  [{"pdf": "dilekce1.pdf", "to": "cankayabelediyesi@hs01.kep.tr",
    "subject": "Atatürk Bulvarı ... Hakkında"}]
"""
from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import smtplib
import ssl
import sys
from email import policy
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate, make_msgid
from pathlib import Path

from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign import signers
from pyhanko.sign.fields import SigSeedSubFilter

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "config.json"

COVER_TEXT = (
    "Sayın Yetkili,\n\n"
    "Ekte e-imzalı dilekçem yer almaktadır. Gereğinin yapılmasını ve "
    "sonucun bu KEP adresine bildirilmesini arz ederim.\n\n"
    "{name}\n"
)


# ---------------------------------------------------------------- config
def load_config() -> dict:
    if not CONFIG_PATH.exists():
        sys.exit(f"config.json bulunamadı. config.example.json dosyasını {CONFIG_PATH} olarak kopyalayıp doldurun.")
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def load_jobs(path: Path) -> list[dict]:
    jobs = json.loads(path.read_text(encoding="utf-8"))
    base = path.parent
    for i, j in enumerate(jobs, 1):
        for k in ("pdf", "to", "subject"):
            if not j.get(k):
                sys.exit(f"{path.name}: {i}. işte '{k}' eksik.")
        j["pdf"] = (base / j["pdf"]).resolve()
        if not j["pdf"].exists():
            sys.exit(f"PDF bulunamadı: {j['pdf']}")
        if not j["to"].strip().lower().endswith(".kep.tr"):
            print(f"Uyarı: {j['to']} bir KEP adresi gibi görünmüyor (.kep.tr ile bitmiyor).")
    return jobs


# ---------------------------------------------------------------- signer
def make_signer(cfg: dict, p12: Path | None):
    """Returns (signer, closer). PIN is asked once and kept only in memory."""
    if p12:
        pw = getpass.getpass("Test sertifikası parolası (boşsa Enter): ").encode() or None
        signer = signers.SimpleSigner.load_pkcs12(str(p12), passphrase=pw)
        if signer is None:
            sys.exit("Test sertifikası açılamadı.")
        return signer, lambda: None

    from pyhanko.sign import pkcs11 as p11  # imported here so --p12 works without a card driver

    card = cfg["card"]
    pin = getpass.getpass("E-imza PIN: ")
    try:
        session = p11.open_pkcs11_session(card["pkcs11_lib"], slot_no=card.get("slot"), token_label=card.get("token_label"), user_pin=pin)
    except Exception as e:  # wrong PIN, no card, wrong driver path
        sys.exit(f"Karta bağlanılamadı: {e}\nKart takılı mı, sürücü yolu (pkcs11_lib) doğru mu, PIN doğru mu?")
    signer = p11.PKCS11Signer(session, cert_label=card.get("cert_label"), key_label=card.get("key_label"), key_id=bytes.fromhex(card["key_id"]) if card.get("key_id") else None)
    return signer, session.close


def sign_pdf(signer, src: Path, dst: Path) -> None:
    meta = signers.PdfSignatureMetadata(field_name="Imza", subfilter=SigSeedSubFilter.PADES, md_algorithm="sha256", reason="Dilekçe", location="Türkiye")
    with src.open("rb") as inf, dst.open("wb") as outf:
        w = IncrementalPdfFileWriter(inf, strict=False)
        signers.sign_pdf(w, meta, signer=signer, output=outf)


# ---------------------------------------------------------------- message
def build_message(cfg: dict, job: dict, signed_pdf: Path, signer) -> bytes:
    """Builds a multipart/signed (S/MIME, detached CMS) message, signed with the same card."""
    sender = cfg["kep"]["address"]
    inner = MIMEMultipart("mixed")
    inner.attach(MIMEText(job.get("body") or COVER_TEXT.format(name=cfg.get("name", "")), "plain", "utf-8"))
    att = MIMEApplication(signed_pdf.read_bytes(), _subtype="pdf")
    att.add_header("Content-Disposition", "attachment", filename=signed_pdf.name)
    inner.attach(att)

    # Canonical bytes of the signed part (CRLF line endings, as S/MIME requires).
    inner_bytes = inner.as_bytes(policy=policy.SMTP)
    cms = asyncio.run(signer.async_sign_general_data(inner_bytes, "sha256", detached=True))

    sig = MIMEApplication(cms.dump(), _subtype="pkcs7-signature", name="smime.p7s")
    sig.add_header("Content-Disposition", "attachment", filename="smime.p7s")

    outer = MIMEMultipart("signed", protocol="application/pkcs7-signature", micalg="sha-256")
    outer.attach(inner)
    outer.attach(sig)
    outer["From"] = sender
    outer["To"] = job["to"]
    outer["Subject"] = job["subject"]
    outer["Date"] = formatdate(localtime=True)
    outer["Message-ID"] = make_msgid(domain=sender.split("@")[-1])
    # Re-serialize with the exact inner bytes so the signature stays valid.
    raw = outer.as_bytes(policy=policy.SMTP)
    if inner_bytes not in raw:
        raise RuntimeError("İmzalı bölüm serileştirmede değişti; ileti gönderilmedi.")
    return raw


# ---------------------------------------------------------------- send
def smtp_connect(cfg: dict):
    k = cfg["kep"]
    pw = getpass.getpass(f"KEP şifresi ({k['address']}): ")
    ctx = ssl.create_default_context()
    if k.get("smtp_ssl", True):
        s = smtplib.SMTP_SSL(k["smtp_host"], k.get("smtp_port", 465), context=ctx, timeout=60)
    else:
        s = smtplib.SMTP(k["smtp_host"], k.get("smtp_port", 587), timeout=60)
        s.starttls(context=ctx)
    s.login(k.get("username", k["address"]), pw)
    return s


def main() -> None:
    ap = argparse.ArgumentParser(description="Dilekçeleri imzala ve KEP ile gönder.")
    ap.add_argument("jobs", type=Path, help="jobs.json yolu")
    ap.add_argument("--send", action="store_true", help="Gerçekten gönder (yoksa sadece .eml üretir)")
    ap.add_argument("--p12", type=Path, help="Kart yerine .p12 test sertifikası kullan")
    ap.add_argument("--out", type=Path, default=Path("out"), help="Çıktı klasörü (varsayılan: out)")
    a = ap.parse_args()

    if CONFIG_PATH.exists() or a.send or not a.p12:
        cfg = load_config()
    else:  # dry run with a test certificate needs no config
        cfg = {"kep": {"address": "test@deneme.kep.tr"}, "name": "Test"}
    jobs = load_jobs(a.jobs)
    a.out.mkdir(parents=True, exist_ok=True)

    print(f"{len(jobs)} dilekçe. Mod: {'GÖNDERİM' if a.send else 'deneme (gönderilmez)'}")
    if a.send:
        print("Gönderilecekler:")
        for j in jobs:
            print(f"  → {j['to']}: {j['subject']}")
        if input("Hepsini göndermek için 'evet' yazın: ").strip().lower() != "evet":
            sys.exit("İptal edildi.")

    signer, close = make_signer(cfg, a.p12)
    smtp = smtp_connect(cfg) if a.send else None
    ok = 0
    try:
        for i, j in enumerate(jobs, 1):
            stem = j["pdf"].stem
            signed = a.out / f"{stem}_imzali.pdf"
            try:
                sign_pdf(signer, j["pdf"], signed)
                raw = build_message(cfg, j, signed, signer)
                (a.out / f"{stem}.eml").write_bytes(raw)
                if smtp:
                    smtp.sendmail(cfg["kep"]["address"], [j["to"]], raw)
                ok += 1
                print(f"[{i}/{len(jobs)}] ✓ {stem} {'gönderildi' if smtp else 'hazırlandı'}")
            except Exception as e:
                print(f"[{i}/{len(jobs)}] ✗ {stem}: {e}")
    finally:
        if smtp:
            smtp.quit()
        close()
    print(f"Bitti: {ok}/{len(jobs)}. Çıktılar: {a.out.resolve()}")


if __name__ == "__main__":
    main()
