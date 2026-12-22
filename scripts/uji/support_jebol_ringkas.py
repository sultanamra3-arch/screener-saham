# Uji mundur "support jebol" pada posisi Momentum saham AS (22 Des 2026). Jalankan berurutan dari folder kerja kosong:
#   python3 support_jebol_ambil.py ../../data/constituents.json close.parquet   -> harga harian 2016..sekarang (yfinance)
#   python3 support_jebol_uji.py close.parquet hasil.json                        -> kejadian jebol + pembanding
#   python3 support_jebol_ringkas.py hasil.json                                  -> tabel tahan vs jual
# Hasil 2016-01..2026-12-21 (511 saham, 1.983 kejadian): tahan s/d aturan Momentum median +3,2%, untung 59%
# vs hari biasa median +1,4%, untung 54%; selisih tidak bermakna (bootstrap per bulan -1,5..+5,1 poin).
import sys, json, random
import numpy as np

D = json.load(open(sys.argv[1]))
EV, BASE = D["events"], D["base"]
print(f"{D['from']}..{D['to']}  saham {D['n_stocks']}  posisi Momentum {D['n_trades']}  kejadian jebol {len(EV)}  pembanding {len(BASE)}")


def st(rows, key="hold", closed_only=True):
    rows = [r for r in rows if not (closed_only and r["open"])]
    v = np.array([r[key] for r in rows], dtype=float)
    if not len(v): return None
    return {"n": len(v), "avg": v.mean(), "med": float(np.median(v)), "win": (v > 0).mean() * 100,
            "p10": float(np.percentile(v, 10)), "p90": float(np.percentile(v, 90))}


def fw(rows, h):
    v = np.array([r["fw"][str(h)] for r in rows if r["fw"][str(h)] is not None], dtype=float)
    return (len(v), v.mean(), float(np.median(v)), (v > 0).mean() * 100) if len(v) else None


def boot_diff(a_rows, b_rows, key="hold", n=2000, seed=1):
    """Selisih rata-rata (kejadian − pembanding), bootstrap per bulan agar kejadian yang menumpuk di satu krisis tidak dihitung terpisah."""
    def by_month(rows):
        g = {}
        for r in rows:
            if r["open"]: continue
            g.setdefault(r["d"][:7], []).append(r[key])
        return g
    A, B = by_month(a_rows), by_month(b_rows)
    months = sorted(set(A) | set(B)); rnd = random.Random(seed); out = []
    for _ in range(n):
        ms = [rnd.choice(months) for _ in months]
        a = [x for m in ms for x in A.get(m, [])]; b = [x for m in ms for x in B.get(m, [])]
        if a and b: out.append(np.mean(a) - np.mean(b))
    return np.percentile(out, [5, 50, 95])


def line(name, rows):
    s = st(rows); dd = st(rows, "dd")
    if not s: print(f"{name:34s} –"); return
    print(f"{name:34s} n={s['n']:5d}  tahan s/d aturan: rata {s['avg']:+6.2f}%  median {s['med']:+6.2f}%  untung {s['win']:4.1f}%  "
          f"10% terburuk ≤ {s['p10']:+6.1f}%  | turun terdalam selama ditahan: median {dd['med']:+5.1f}%")


print("\n== Tahan sampai aturan Momentum (peringkat < 80, cek awal bulan) — angka = hasil dari harga hari itu; jual = 0% ==")
line("Kejadian support jebol", EV)
line("Pembanding: hari biasa", BASE)
for k in ("naik", "campuran", "tertekan"):
    line(f"  jebol · pasar {k}", [r for r in EV if r["reg"] == k])
    line(f"  biasa · pasar {k}", [r for r in BASE if r["reg"] == k])
line("  jebol · di atas SMA200", [r for r in EV if r["a200"]])
line("  jebol · di bawah SMA200", [r for r in EV if not r["a200"]])
for z in ("kuat", "sedang", "lemah"):
    line(f"  jebol · zona {z}", [r for r in EV if r["z"] == z])
like = [r for r in EV if r["reg"] == "campuran" and r["a200"] and r["z"] in ("sedang", "kuat")]
line("  mirip TGT (campuran, >SMA200, zona sedang/kuat)", like)
line("  biasa · campuran, >SMA200", [r for r in BASE if r["reg"] == "campuran" and r["a200"]])

print("\n== Hasil N hari bursa ke depan (hanya selama posisi masih dipegang) ==")
for h in (5, 10, 20, 60):
    a, b = fw(EV, h), fw(BASE, h)
    print(f"  {h:2d} hari  jebol n={a[0]:5d} rata {a[1]:+5.2f}% median {a[2]:+5.2f}% naik {a[3]:4.1f}%   |   biasa n={b[0]:5d} rata {b[1]:+5.2f}% median {b[2]:+5.2f}% naik {b[3]:4.1f}%")

print("\n== Per tahun (kejadian jebol, posisi tertutup) ==")
for y in sorted({r["d"][:4] for r in EV}):
    s = st([r for r in EV if r["d"][:4] == y]); sb = st([r for r in BASE if r["d"][:4] == y])
    if s: print(f"  {y}  n={s['n']:4d}  rata {s['avg']:+6.2f}%  median {s['med']:+6.2f}%  untung {s['win']:4.1f}%   | biasa median {sb['med'] if sb else float('nan'):+6.2f}%")

lo, mid, hi = boot_diff(EV, BASE)
print(f"\nSelisih rata-rata 'tahan' (jebol − biasa), bootstrap per bulan: {mid:+.2f} poin (90%: {lo:+.2f} s/d {hi:+.2f})")
months = len({r['d'][:7] for r in EV}); dates = len({r['d'] for r in EV})
print(f"Kejadian tersebar di {dates} tanggal, {months} bulan.  Posisi terbuka (belum ada sinyal keluar) dikecualikan: {sum(r['open'] for r in EV)} kejadian.")
