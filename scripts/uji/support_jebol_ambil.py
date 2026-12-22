# Uji mundur "support jebol" pada posisi Momentum saham AS (22 Des 2026). Jalankan berurutan dari folder kerja kosong:
#   python3 support_jebol_ambil.py ../../data/constituents.json close.parquet   -> harga harian 2016..sekarang (yfinance)
#   python3 support_jebol_uji.py close.parquet hasil.json                        -> kejadian jebol + pembanding
#   python3 support_jebol_ringkas.py hasil.json                                  -> tabel tahan vs jual
# Hasil 2016-01..2026-12-21 (511 saham, 1.983 kejadian): tahan s/d aturan Momentum median +3,2%, untung 59%
# vs hari biasa median +1,4%, untung 54%; selisih tidak bermakna (bootstrap per bulan -1,5..+5,1 poin).
# Ambil harga penutupan harian (disesuaikan) saham AS ChartFlow + SPY, 2016-01 s/d sekarang.
import json, sys, time
import pandas as pd, yfinance as yf
cons = json.load(open(sys.argv[1]))["stocks"]
tick = sorted({c["ticker"] for c in cons}) + ["SPY"]
yt = {t: t.replace(".", "-") for t in tick}
out = []
for i in range(0, len(tick), 50):
    ch = tick[i:i+50]
    for a in range(3):
        try:
            df = yf.download([yt[t] for t in ch], start="2016-01-01", auto_adjust=True, progress=False, threads=False)["Close"]
            break
        except Exception as e:
            print("ulang", e); time.sleep(10)
    df = df.rename(columns={v: k for k, v in yt.items()})
    out.append(df); print(i, df.shape, flush=True); time.sleep(2)
C = pd.concat(out, axis=1)
C = C.loc[:, ~C.columns.duplicated()]
C.to_parquet(sys.argv[2]); print("simpan", C.shape, C.index.min(), C.index.max())
