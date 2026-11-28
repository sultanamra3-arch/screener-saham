"""Pullback Tren UJI COBA untuk saham AS dan kripto: hanya riwayat transaksi selesai untuk grafik.

Tanpa sinyal baru, posisi berjalan, atau notifikasi. Aturan sama dengan scripts/pbt.py di repo
screener-saham-indonesia (disalin di bawah); aturan itu belum disetel untuk kedua pasar ini.
Acuan pasar: S&P 500 (AS) dan BTC (kripto). Biaya per sisi hanya asumsi.
Pemakaian: python scripts/pbt_uji.py <us|kripto>
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

EMA_LEN, RSI_LEN, RSI_BUY, EXIT_LEN, MAX_BARS, STOP, IDX_LEN = 50, 3, 15.0, 5, 15, 0.20, 50
BUY_FEE = SELL_FEE = 0.001
WARMUP = 200
MARKETS = {  # folder data, file acuan, nama acuan, biaya per sisi, file yang bukan saham/koin
    "us": ("data", "S_P_500", "S&P 500", 0.001, {"S_P_500", "Nasdaq_100", "Dow_Jones"}),
    "kripto": ("kripto/data", "BTC", "BTC", 0.004, {"BTC"}),
}


def ema(x: list[float], n: int) -> list[float]:
    a, out = 2 / (n + 1), [x[0]]
    for v in x[1:]:
        out.append(out[-1] + a * (v - out[-1]))
    return out


def sma(x: list[float], n: int) -> list[float | None]:
    out, s = [], 0.0
    for i, v in enumerate(x):
        s += v
        if i >= n:
            s -= x[i - n]
        out.append(s / n if i >= n - 1 else None)
    return out


def rsi(c: list[float], n: int) -> list[float | None]:
    out: list[float | None] = [None] * len(c)
    ag = al = 0.0
    for i in range(1, len(c)):
        d = c[i] - c[i - 1]
        g, l = max(d, 0.0), max(-d, 0.0)
        if i <= n:
            ag += g / n
            al += l / n
            if i < n:
                continue
        else:
            ag += (g - ag) / n
            al += (l - al) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def trades_of(bars: list, idx_ok: dict) -> tuple[list, dict | None, bool]:
    """Simulasi satu saham. Mengembalikan transaksi selesai, posisi berjalan, dan sinyal beli di bar terakhir."""
    d = [b[0] for b in bars]
    o = [float(b[1]) for b in bars]
    lo = [float(b[3]) for b in bars]
    c = [float(b[4]) for b in bars]
    e50, e200, r, s5 = ema(c, EMA_LEN), ema(c, 200), rsi(c, RSI_LEN), sma(c, EXIT_LEN)
    done, pos, pend_in, pend_out = [], None, False, False
    n = len(c)

    def close_pos(i, px, why):
        done.append([pos["d"], pos["p"], d[i], px, round((px * (1 - SELL_FEE) / (pos["p"] * (1 + BUY_FEE)) - 1) * 100, 2), why, i - pos["i"]])

    def sig(i):
        return (i >= WARMUP and r[i] is not None and c[i] > e50[i] and c[i] > e200[i] and r[i] < RSI_BUY and idx_ok.get(d[i], False))

    for i in range(n):
        if pend_in:
            pos = {"d": d[i], "p": o[i], "i": i, "bars": 0, "stop": o[i] * (1 - STOP), "exit": False}
            pend_in = False
        if pend_out and pos:
            close_pos(i, o[i], pos["why"])
            pos, pend_out = None, False
        if pos:
            if lo[i] <= pos["stop"]:
                close_pos(i, min(o[i], pos["stop"]), "stop")
                pos = None
                continue
            pos["bars"] += 1
            why = "sma5" if s5[i] is not None and c[i] > s5[i] else "15hari" if pos["bars"] >= MAX_BARS else None
            if why:
                pos["why"] = why
                if i + 1 < n:
                    pend_out = True
                else:
                    pos["exit"] = why  # dijual di pembukaan besok
        elif sig(i) and i + 1 < n:
            pend_in = True
    buy_now = pos is None and n > 0 and sig(n - 1)
    if pos:
        pos = {"d": pos["d"], "p": pos["p"], "stop": round(pos["stop"], 2), "bars": pos["bars"], "last": c[-1],
               "cur": round((c[-1] * (1 - SELL_FEE) / (pos["p"] * (1 + BUY_FEE)) - 1) * 100, 2), "exit": pos.get("exit") or None}
    return done, pos, buy_now


def run(market: str, root: Path) -> dict:
    global BUY_FEE, SELL_FEE
    folder, ix_file, ix_name, fee, skip = MARKETS[market]
    BUY_FEE = SELL_FEE = fee
    data = root / folder
    load = lambda f: json.loads(f.read_text())
    ix = load(data / "ohlc" / f"{ix_file}.json")["b"]
    m = sma([float(b[4]) for b in ix], IDX_LEN)
    idx_ok = {b[0]: (v is not None and b[4] > v) for b, v in zip(ix, m)}
    trades, done_all = {}, []
    for f in sorted((data / "ohlc").glob("*.json")):
        if f.stem in skip:
            continue
        j = load(f)
        bars = [b for b in j.get("b", []) if all(v is not None for v in b[1:5]) and b[1] > 0]
        if len(bars) < WARMUP + 10:
            continue
        done, _, _ = trades_of(bars, idx_ok)
        if done:
            trades[j.get("t") or f.stem] = [x[:5] for x in done]
            done_all += done
    r = [x[4] for x in done_all]
    out = {"index": ix_name, "cost": round(fee * 200, 2), "n": len(r),
           "from": min((x[0] for x in done_all), default=None), "to": max((x[2] for x in done_all), default=None),
           "win": round(100 * sum(v > 0 for v in r) / len(r), 1) if r else None,
           "avg": round(statistics.mean(r), 2) if r else None, "trades": trades}
    (data / "pbt_uji.json").write_text(json.dumps(out, separators=(",", ":")))
    print(f"Pullback Tren uji coba ({market}): {len(trades)} instrumen, {len(r)} transaksi, rata-rata {out['avg']}%")
    return out


if __name__ == "__main__":
    run(sys.argv[1], Path(__file__).resolve().parent.parent)
