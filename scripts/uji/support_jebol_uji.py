# Uji mundur "support jebol" pada posisi Momentum saham AS (22 Des 2026). Jalankan berurutan dari folder kerja kosong:
#   python3 support_jebol_ambil.py ../../data/constituents.json close.parquet   -> harga harian 2016..sekarang (yfinance)
#   python3 support_jebol_uji.py close.parquet hasil.json                        -> kejadian jebol + pembanding
#   python3 support_jebol_ringkas.py hasil.json                                  -> tabel tahan vs jual
# Hasil 2016-01..2026-12-21 (511 saham, 1.983 kejadian): tahan s/d aturan Momentum median +3,2%, untung 59%
# vs hari biasa median +1,4%, untung 54%; selisih tidak bermakna (bootstrap per bulan -1,5..+5,1 poin).
# Uji: posisi Momentum (AS) yang support-nya jebol — jual saat itu atau tahan?
# Aturan Momentum = strategies.bt_momentum: tiap hari bursa pertama di bulan baru, beli bila peringkat 12-1 >= 90,
# jual bila < 80. Zona & status support = cycles.analyse() + support_status(), dihitung hanya dengan data s/d hari itu.
# "Jebol" = kemarin status 'in' di sebuah zona, hari ini tidak 'in' lagi dan harga < batas bawah zona x (1 - 1%).
import sys, os, json, math
from multiprocessing import Pool
import numpy as np, pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cycles

MOM_BUY, MOM_KEEP = 90, 80
HZ = (5, 10, 20, 60)
WIN = 600   # cukup untuk zz_threshold (253 hari), SMA200, dan pivot terakhir

C = pd.read_parquet(sys.argv[1])
C = C.iloc[:-1]          # buang baris terakhir (bisa jadi hari ini, belum ditutup)
STOCKS = [t for t in C.columns if t != "SPY" and C[t].notna().sum() > 400]
cs = C[STOCKS]
mom = cs.shift(21) / cs.shift(252) - 1
RANK = mom.rank(axis=1, pct=True) * 100
IDX = C.index
RB = sorted({i for i in range(len(IDX)) if i == 0 or IDX[i].month != IDX[i - 1].month})
# kondisi pasar: lebar pasar (% saham di atas SMA200) + SPY (di atas SMA50 & SMA50 di atas SMA200; tanpa hari distribusi)
m200 = cs.rolling(200).mean()
nv = m200.notna().sum(axis=1)
BREADTH = ((cs > m200) & m200.notna()).sum(axis=1).div(nv.where(nv > 50)) * 100
spy = C["SPY"]; s50, s200 = spy.rolling(50).mean(), spy.rolling(200).mean()
OK = (spy > s50) & (s50 > s200)


def regime(i):
    b, ok = BREADTH.iloc[i], bool(OK.iloc[i])
    if not math.isfinite(b):
        return None
    if b >= 60 and ok: return "naik"
    if b < 40 or (not ok and b < 50): return "tertekan"
    return "campuran"


def status(s_full, i):
    s = s_full.iloc[max(0, i - WIN + 1): i + 1].dropna()
    if len(s) < 260:
        return None, None
    a, _ = cycles.analyse(s, {}, None)
    k, z = cycles.support_status(a)
    return k, z


def one(t):
    c = C[t]; cv = c.to_numpy(dtype=float); rk = RANK[t].to_numpy(dtype=float)
    sma200 = c.rolling(200).mean().to_numpy(dtype=float)
    pos, trades = None, []
    for i in RB:
        if not (math.isfinite(cv[i]) and math.isfinite(rk[i])):
            continue
        if pos is None and rk[i] >= MOM_BUY: pos = i
        elif pos is not None and rk[i] < MOM_KEEP: trades.append((pos, i)); pos = None
    if pos is not None: trades.append((pos, None))
    ev, base = [], []
    for a, b in trades:
        end = b if b is not None else len(cv) - 1
        exit_p = cv[end]
        prev = status(c, a)
        for d in range(a + 1, end + 1):
            cur = status(c, d)
            p = cv[d]
            fw = {h: (cv[d + h] / p - 1) * 100 if d + h <= end and d + h < len(cv) and math.isfinite(cv[d + h]) else None for h in HZ}
            # hasil bila ditahan sampai aturan Momentum menyuruh keluar (posisi yang masih terbuka: harga terakhir)
            rec = {"t": t, "d": IDX[d].strftime("%Y-%m-%d"), "hold": (exit_p / p - 1) * 100, "open": b is None,
                   "days": end - d, "fw": fw, "reg": regime(d), "a200": bool(math.isfinite(sma200[d]) and p > sma200[d]),
                   "dd": (np.nanmin(cv[d:end + 1]) / p - 1) * 100}
            k0, z0 = prev
            if k0 == "in" and cur[0] != "in" and p < z0["lo"] * (1 - cycles.BREAK_BELOW):
                rec.update({"z": z0["strength"], "drop": (p / z0["lo"] - 1) * 100})
                ev.append(rec)
            elif d % 5 == 0:     # pembanding: hari biasa selama posisi Momentum dipegang (contoh tiap 5 hari)
                base.append(rec)
            prev = cur
    return ev, base, len(trades)


if __name__ == "__main__":
    with Pool(2) as P:
        R = P.map(one, STOCKS, chunksize=4)
    EV = [e for r in R for e in r[0]]; BASE = [e for r in R for e in r[1]]
    json.dump({"n_stocks": len(STOCKS), "n_trades": sum(r[2] for r in R), "from": IDX[0].strftime("%Y-%m-%d"),
               "to": IDX[-1].strftime("%Y-%m-%d"), "events": EV, "base": BASE}, open(sys.argv[2], "w"))
    print("kejadian", len(EV), "pembanding", len(BASE))
