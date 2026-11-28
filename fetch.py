"""
株価データ取得スクリプト

Yahoo Finance から日足データを取ってきて、data フォルダに JSON で保存します。
GitHub Actions が毎日自動でこれを実行します(PCで `python fetch.py` と打っても動きます)。

銘柄を増やしたいときは、下の SYMBOLS に1行足すだけです。
  code   : Yahoo Finance での銘柄コード(日本株は末尾に .T を付ける)
  id     : 画面に出す短いコード
  name   : 画面に出す名前
  ex     : 取引所
  cur    : 通貨
"""

import json
import os
from datetime import datetime, timezone, timedelta

import yfinance as yf

SYMBOLS = [
    {"code": "APH",    "id": "APH",  "name": "アンフェノール",           "ex": "NYSE",   "cur": "USD"},
    {"code": "FTNT",   "id": "FTNT", "name": "フォーティネット",         "ex": "NASDAQ", "cur": "USD"},
    {"code": "IONQ",   "id": "IONQ", "name": "IonQ",                     "ex": "NYSE",   "cur": "USD"},
    {"code": "ANT",    "id": "ANT",  "name": "アンソロピック",           "ex": "NASDAQ", "cur": "USD"},
    {"code": "PLTR",   "id": "PLTR", "name": "パランティア",             "ex": "NASDAQ", "cur": "USD"},
    {"code": "SPCX",   "id": "SPCX", "name": "スペースX",                "ex": "NASDAQ", "cur": "USD"},
    {"code": "SERV",   "id": "SERV", "name": "サーブ・ロボティクス",     "ex": "NASDAQ", "cur": "USD"},
    {"code": "RDDT",   "id": "RDDT", "name": "レディット",               "ex": "NYSE",   "cur": "USD"},
    {"code": "PANW",   "id": "PANW", "name": "パロアルトネットワークス", "ex": "NASDAQ", "cur": "USD"},
    {"code": "9007.T", "id": "9007", "name": "小田急電鉄",               "ex": "東証",   "cur": "JPY"},
    {"code": "8001.T", "id": "8001", "name": "伊藤忠商事",               "ex": "東証",   "cur": "JPY"},
    {"code": "1329.T", "id": "1329", "name": "iシェアーズ・コア 日経225", "ex": "東証",   "cur": "JPY"},
]

PERIOD = "5y"          # 取得する期間(最大5年分。上場が新しい銘柄はある分だけ)
DATA_DIR = "data"
JST = timezone(timedelta(hours=9))


def fetch_one(sym):
    """1銘柄の日足を取ってきて、チャートが読める形のリストにする"""
    df = yf.Ticker(sym["code"]).history(period=PERIOD, interval="1d", auto_adjust=False)
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    decimals = 1 if sym["cur"] == "JPY" else 2
    bars = []
    for ts, row in df.iterrows():
        bars.append({
            "time": ts.strftime("%Y-%m-%d"),          # 取引所の現地日付
            "open": round(float(row["Open"]), decimals),
            "high": round(float(row["High"]), decimals),
            "low": round(float(row["Low"]), decimals),
            "close": round(float(row["Close"]), decimals),
            "volume": int(row["Volume"]) if row["Volume"] == row["Volume"] else 0,
        })
    return bars


# 通常取引の時間(取引所の現地時間)。これ以外の時間の足は「時間外」として印を付ける
SESSIONS = {"USD": ((9, 30), (16, 0)), "JPY": ((9, 0), (15, 30))}
INTRA_PERIOD = "60d"   # 15分足はYahoo Financeの仕様で直近60日まで
EPOCH = datetime(1970, 1, 1)


def fetch_intraday(sym):
    """15分足を時間外(プレ・アフターマーケット)込みで取ってくる

    time は「日本時間の時計の数字」を秒にしたもの。チャート部品は時刻をUTCとして
    表示するので、こうしておくと画面には日本時間がそのまま出る。
    """
    df = yf.Ticker(sym["code"]).history(period=INTRA_PERIOD, interval="15m",
                                        prepost=True, auto_adjust=False)
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    decimals = 1 if sym["cur"] == "JPY" else 2
    (sh, sm), (eh, em) = SESSIONS[sym["cur"]]
    bars = []
    for ts, row in df.iterrows():
        local = ts.hour * 60 + ts.minute                        # 取引所の現地時刻(分)
        # 日本株は Yahoo に時間外の取引がない(15:30の足は大引けの値)ので印を付けない
        ext = sym["cur"] != "JPY" and not (sh * 60 + sm <= local < eh * 60 + em)
        jst = ts.tz_convert("Asia/Tokyo").tz_localize(None)
        bar = {
            "time": int((jst - EPOCH).total_seconds()),
            "open": round(float(row["Open"]), decimals),
            "high": round(float(row["High"]), decimals),
            "low": round(float(row["Low"]), decimals),
            "close": round(float(row["Close"]), decimals),
            "volume": int(row["Volume"]) if row["Volume"] == row["Volume"] else 0,
        }
        if ext:
            bar["x"] = 1                                        # x=1 が時間外の印
        bars.append(bar)
    return bars


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def summarize(sym, day_path, intra_path):
    """一覧画面用の要約(最新値・前日比・時間外・直近30日の推移)を作る"""
    day = load(day_path)
    intra = load(intra_path)
    info = {k: sym[k] for k in ("id", "name", "ex", "cur")}
    if len(day) >= 2:
        info.update({
            "date": day[-1]["time"],
            "close": day[-1]["close"],
            "prev": day[-2]["close"],
            "spark": [b["close"] for b in day[-30:]],
        })
    # 15分足の最後の足が時間外なら、その値を時間外価格として載せる
    if intra and intra[-1].get("x"):
        info["ext"] = {"price": intra[-1]["close"], "time": intra[-1]["time"]}
    return info


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    index = []
    for sym in SYMBOLS:
        path = os.path.join(DATA_DIR, f"{sym['id']}.json")
        try:
            bars = fetch_one(sym)
            if not bars:
                raise ValueError("データが空でした")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(bars, f, separators=(",", ":"))
            print(f"OK   {sym['code']:8} {len(bars)}本  最新 {bars[-1]['time']}  終値 {bars[-1]['close']}")
        except Exception as e:
            # 失敗しても前回のファイルが残っていればそれを使い続ける
            print(f"失敗 {sym['code']:8} {e}")
            if not os.path.exists(path):
                continue
        intra_path = os.path.join(DATA_DIR, f"{sym['id']}_15m.json")
        try:
            intra = fetch_intraday(sym)
            if intra:
                with open(intra_path, "w", encoding="utf-8") as f:
                    json.dump(intra, f, separators=(",", ":"))
                print(f"     15分足 {len(intra)}本(うち時間外 {sum(1 for b in intra if b.get('x'))}本)")
        except Exception as e:
            print(f"     15分足は取得失敗 {e}")
        index.append(summarize(sym, path, intra_path))

    meta = {"updated": datetime.now(JST).strftime("%Y-%m-%d %H:%M"), "symbols": index}
    with open(os.path.join(DATA_DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(f"完了 {len(index)}銘柄  {meta['updated']} (日本時間)")


if __name__ == "__main__":
    main()
