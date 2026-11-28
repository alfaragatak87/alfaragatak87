"""Perbarui bagian otomatis README dari data GitHub (dijalankan oleh GitHub Actions).

Mengisi blok di antara penanda <!--START:aktivitas--> dan <!--END:aktivitas-->
dengan repo publik yang terakhir diperbarui beserta pesan commit terakhirnya.
"""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "alfaragatak87")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README = os.path.join(os.path.dirname(__file__), "..", "README.md")
JUMLAH = 5
LEWATI = {USER}  # repo profil ini sendiri tidak ditampilkan


def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}")
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def kapan(iso):
    t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    detik = (datetime.now(timezone.utc) - t).total_seconds()
    if detik < 3600:
        return f"{max(1, int(detik // 60))} menit lalu"
    if detik < 86400:
        return f"{int(detik // 3600)} jam lalu"
    if detik < 86400 * 30:
        return f"{int(detik // 86400)} hari lalu"
    bulan = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()
    return f"{t.day} {bulan[t.month - 1]} {t.year}"


def commit_terakhir(repo):
    try:
        c = api(f"/repos/{USER}/{repo}/commits?per_page=1")
        if not c:
            return ""
        pesan = c[0]["commit"]["message"].splitlines()[0]
        # Buang deretan angka panjang (NIM, NIK, nomor HP) agar tidak tampil publik
        pesan = re.sub(r"\s*\d{7,}", "", pesan).strip(" -_")
        return pesan.replace("_", "\\_")[:80]
    except Exception:
        return ""


def buat_blok():
    repos = api(f"/users/{USER}/repos?sort=pushed&per_page=30&type=owner")
    repos = [r for r in repos if not r["archived"] and not r["fork"] and not r["private"] and r["name"] not in LEWATI]
    baris = []
    for r in repos[:JUMLAH]:
        bahasa = f" · {r['language']}" if r["language"] else ""
        pesan = commit_terakhir(r["name"])
        pesan = f": _{pesan}_" if pesan else ""
        baris.append(f"- **[{r['name']}]({r['html_url']})**{bahasa} · {kapan(r['pushed_at'])}{pesan}")
    return "\n".join(baris)


def main():
    path = os.path.abspath(README)
    teks = open(path, encoding="utf-8").read()
    pola = re.compile(r"<!--START:aktivitas-->.*?<!--END:aktivitas-->", re.S)
    if not pola.search(teks):
        raise SystemExit("Penanda aktivitas tidak ditemukan di README.md")
    blok = "<!--START:aktivitas-->\n" + buat_blok() + "\n<!--END:aktivitas-->"
    baru = pola.sub(lambda m: blok, teks)
    if baru != teks:
        open(path, "w", encoding="utf-8", newline="\n").write(baru)
        print("README diperbarui")
    else:
        print("Tidak ada perubahan")


if __name__ == "__main__":
    main()
