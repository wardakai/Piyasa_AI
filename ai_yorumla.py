# -*- coding: utf-8 -*-
"""Mevcut Piyasa_botu deposuna DOKUNMADAN, onun ürettiği data.json verisini
okuyup Gemini API ile Türkçe değerlendirme ve özet üreten bağımsız araç.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

KOK = Path(__file__).resolve().parent
CIKTI_JSON = KOK / "docs" / "ai_rapor.json"

VERI_URL = os.getenv("VERI_URL", "https://wardakai.github.io/Piyasa_botu/data.json").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
AI_MAKS_SEMBOL = int(os.getenv("AI_MAKS_SEMBOL", "8"))
NTFY_TOPIC = os.getenv("NTFY_TOPIC", "").strip()


def sinyal_cek() -> dict[str, Any]:
    resp = requests.get(f"{VERI_URL}?t={int(datetime.now(timezone.utc).timestamp())}", timeout=20)
    resp.raise_for_status()
    return resp.json()


def gemini_degerlendir(veri: dict[str, Any]) -> dict[str, Any]:
    if not GEMINI_API_KEY:
        raise SystemExit("HATA: GEMINI_API_KEY tanımlı değil.")

    sinyaller = (veri.get("sinyaller") or [])[:AI_MAKS_SEMBOL]
    if not sinyaller:
        return {"genel_ozet": "Değerlendirilecek sinyal bulunamadı.", "yorumlar": []}

    satirlar = []
    for s in sinyaller:
        satirlar.append(
            f"- {s['piyasa']} | {s['sembol']} | {s['vade']} | {s['etiket']} ({s['skor']}/10) | "
            f"Fiyat={s['fiyat']} {s['para_birimi']} | RSI={s['rsi']} | Hacim={s['hacim_orani']}x | "
            f"Stop={s['stop_loss']} | Hedef={s['hedef']} | Gerekçe={s['gerekce']}"
        )

    prompt = (
        "Aşağıdaki teknik analiz sinyallerini Türkçe, kısa ve nesnel olarak yorumla. "
        "Yatırım tavsiyesi veya kesin getiri vaadi verme; her sinyal için güçlü yönü ve temel riski yaz.\n\n"
        + "\n".join(satirlar)
        + '\n\nSadece geçerli JSON döndür:\n'
        '{"genel_ozet": "2-3 cümle genel piyasa özeti", '
        '"yorumlar": [{"sembol": "...", "piyasa": "...", "vade": "...", "etiket": "...", "yorum": "..."}]}'
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"},
    }
    resp = requests.post(url, params={"key": GEMINI_API_KEY}, json=payload, timeout=35)
    resp.raise_for_status()
    metin = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    if metin.startswith("```"):
        metin = metin.strip("`").replace("json", "", 1).strip()
    return json.loads(metin)


def ntfy_gonder(ozet: str, yorumlar: list[dict[str, Any]]) -> None:
    if not NTFY_TOPIC:
        return
    satirlar = [f"Özet: {ozet}"]
    for y in yorumlar[:5]:
        satirlar.append(f"- {y.get('sembol')} ({y.get('piyasa')} / {y.get('vade')}): {y.get('yorum')}")
    try:
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data="\n".join(satirlar).encode("utf-8"),
            headers={"Title": "AI Piyasa Değerlendirmesi".encode("utf-8")},
            timeout=10,
        )
    except Exception as e:
        print(f"[NTFY] Hata: {e}")


def main() -> None:
    veri = sinyal_cek()
    ai = gemini_degerlendir(veri)
    if isinstance(ai, list):
        ai = {"genel_ozet": "Öne çıkan sinyallerin yapay zeka değerlendirmesi aşağıdadır.", "yorumlar": ai}
    cikti = {
        "guncellenme_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "kaynak_guncellenme": veri.get("guncellenme_utc", "-"),
        "model": GEMINI_MODEL,
        "genel_ozet": ai.get("genel_ozet", ""),
        "yorumlar": ai.get("yorumlar", []),
    }
    CIKTI_JSON.parent.mkdir(parents=True, exist_ok=True)
    CIKTI_JSON.write_text(json.dumps(cikti, ensure_ascii=False, indent=2), encoding="utf-8")
    ntfy_gonder(cikti["genel_ozet"], cikti["yorumlar"])
    print(f"[TAMAM] {len(cikti['yorumlar'])} yorum docs/ai_rapor.json dosyasına yazıldı.")


if __name__ == "__main__":
    main()
