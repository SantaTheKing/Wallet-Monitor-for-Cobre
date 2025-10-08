#!/usr/bin/env python3
"""
tron_json_monitor.py
- Lee archivos JSON locales de transacciones Tron.
- Fusiona y normaliza transacciones de varias fuentes.
- Guarda todo en SQLite (simula Snowflake).
- Aplica reglas de monitoreo y detección de anomalías.
- Exporta resultados a alerts.json y anomalies.json.
"""

import sqlite3
import json
import time
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import List, Dict, Any
import statistics
import uuid
from pathlib import Path

# ----------------------------
# Configuración editable
# ----------------------------
DATA_PATH = Path("C:/Users/alejo/OneDrive/Documentos/WalletMonitor/Jsons")  # carpeta con los JSON
WALLETS_TO_MONITOR = [
    "TU4vEruvZwLLkSfV9bNw12EJTPvNr7Pvaa",
    "TWpqsYjAw7rFPmWeZcwKQanCS6Kk8f5dhT"
]
SQLITE_DB = "trongrid_monitor.db"
ALERTS_JSON = "C:/Users/alejo/OneDrive/Documentos/WalletMonitor/alerts.json"
ANOMALIES_JSON = "C:/Users/alejo/OneDrive/Documentos/WalletMonitor/anomalies.json"

DEFAULT_THRESHOLDS = {
    "transaction_count": {"7d": 20, "30d": 80},
    "transaction_volume": {"7d": Decimal('10000'), "30d": Decimal('40000')}
}
ANOMALY_PARAMS = {"large_tx_multiplier": 10, "spike_factor": 3}

# ----------------------------
# Utilidades
# ----------------------------
def utc_now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def to_decimal(x) -> Decimal:
    try:
        return Decimal(str(x))
    except Exception:
        return Decimal("0")

def to_iso_utc(ts):
    try:
        ts_int = int(ts)
        if ts_int > 1e12:
            dt = datetime.fromtimestamp(ts_int / 1000, tz=timezone.utc)
        else:
            dt = datetime.fromtimestamp(ts_int, tz=timezone.utc)
        return dt.isoformat().replace("+00:00", "Z")
    except Exception:
        return utc_now_iso()

# ----------------------------
# SQLite (simula Snowflake)
# ----------------------------
def init_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id TEXT PRIMARY KEY,
        tx_id TEXT,
        timestamp_utc TEXT,
        from_address TEXT,
        to_address TEXT,
        token TEXT,
        amount DECIMAL,
        raw_json TEXT
    )
    """)
    conn.commit()

def insert_transaction(conn: sqlite3.Connection, tx: Dict[str, Any]):
    cur = conn.cursor()
    cur.execute("""
    INSERT OR IGNORE INTO transactions (id, tx_id, timestamp_utc, from_address, to_address, token, amount, raw_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        tx.get('id') or str(uuid.uuid4()),
        tx['tx_id'],
        tx['timestamp_utc'],
        tx['from_address'],
        tx['to_address'],
        tx['token'],
        str(tx['amount']),
        json.dumps(tx.get('raw', {}))
    ))
    conn.commit()

# ----------------------------
# Carga local de JSON (auto detección y merge)
# ----------------------------
def find_json_files_for_wallet(wallet: str) -> List[Path]:
    files = []
    files.extend(DATA_PATH.glob(f"transactions_{wallet}*.json"))
    files.extend(DATA_PATH.glob(f"*{wallet}*.json"))
    general = DATA_PATH / "transactions.json"
    if general.exists():
        files.append(general)
    unique = []
    seen = set()
    for p in files:
        pstr = str(p.resolve())
        if pstr not in seen:
            seen.add(pstr)
            unique.append(p)
    return unique

def extract_txlist(obj):
    if obj is None:
        return []
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for k in ("data", "transactions", "result", "txs"):
            v = obj.get(k)
            if isinstance(v, list):
                return v
        if any(k in obj for k in ("txID", "hash", "block_timestamp")):
            return [obj]
        for v in obj.values():
            if isinstance(v, list):
                return v
    return []

def safe_get_nested(d, *keys):
    cur = d
    try:
        for k in keys:
            if cur is None:
                return None
            if isinstance(cur, list) and isinstance(k, (str, int)) and str(k).isdigit():
                idx = int(k)
                cur = cur[idx] if idx < len(cur) else None
            else:
                cur = cur.get(k) if isinstance(cur, dict) else None
        return cur
    except Exception:
        return None

def normalize_amount_raw(amount_raw):
    if amount_raw is None:
        return Decimal("0")
    try:
        if isinstance(amount_raw, str):
            s = amount_raw.strip()
            if '.' in s:
                return to_decimal(s)
            if s.isdigit():
                n = int(s)
                if n > 1_000_000:
                    return to_decimal(n) / Decimal("1000000")
                else:
                    return to_decimal(n)
            return to_decimal(float(s))
        elif isinstance(amount_raw, (int, float, Decimal)):
            n = Decimal(str(amount_raw))
            if isinstance(amount_raw, int) and amount_raw > 1_000_000:
                return n / Decimal("1000000")
            return n
    except Exception:
        pass
    return Decimal("0")

def fetch_transactions_from_json(wallet: str) -> List[Dict[str, Any]]:
    files = find_json_files_for_wallet(wallet)
    if not files:
        print(f"[!] No se encontraron archivos JSON para {wallet}")
        return []

    txs = []
    seen_ids = set()
    for p in files:
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[!] Error leyendo {p}: {e}")
            continue

        raw_list = extract_txlist(data)
        for it in raw_list:
            tx_id = (it.get("txID") or it.get("hash") or it.get("transactionHash") or
                    it.get("tx_id") or safe_get_nested(it, "raw_data", "txID"))
            if not tx_id:
                tx_id = f"{safe_get_nested(it,'ownerAddress')}_{safe_get_nested(it,'toAddress')}_{safe_get_nested(it,'timestamp') or safe_get_nested(it,'block_timestamp')}"
            if tx_id in seen_ids:
                continue
            seen_ids.add(tx_id)

            ts_raw = (it.get("block_timestamp") or it.get("timestamp") or
                    it.get("time") or safe_get_nested(it, "raw_data", "timestamp"))
            timestamp_iso = to_iso_utc(ts_raw)

            from_addr = (it.get("ownerAddress") or it.get("from_address") or it.get("from") or
                        safe_get_nested(it, "raw_data", "contract", 0, "parameter", "value", "owner_address"))
            to_addr = (it.get("toAddress") or it.get("to_address") or it.get("to") or
                    safe_get_nested(it, "raw_data", "contract", 0, "parameter", "value", "to_address"))

            amount_raw = (it.get("amount") or it.get("value") or
                        safe_get_nested(it, "raw_data", "contract", 0, "parameter", "value", "amount"))
            amount = normalize_amount_raw(amount_raw)

            token = "TRX"
            tinfo = it.get("tokenInfo") or it.get("token") or None
            if isinstance(tinfo, dict):
                token = tinfo.get("symbol") or tinfo.get("name") or token

            txs.append({
                "tx_id": tx_id,
                "timestamp_utc": timestamp_iso,
                "from_address": from_addr or "unknown_from",
                "to_address": to_addr or "unknown_to",
                "token": token,
                "amount": amount,
                "raw": it
            })
    print(f"✅ {wallet}: {len(txs)} transacciones cargadas desde {len(files)} archivos")
    return txs

# ----------------------------
# Monitoreo y análisis
# ----------------------------
def query_transactions(conn, wallet: str, since_dt: datetime) -> List[Dict[str, Any]]:
    cur = conn.cursor()
    cur.execute("""
    SELECT tx_id, timestamp_utc, from_address, to_address, token, amount, raw_json 
    FROM transactions
    WHERE (from_address = ? OR to_address = ?) AND timestamp_utc >= ?
    """, (wallet, wallet, since_dt.isoformat().replace("+00:00", "Z")))
    rows = cur.fetchall()
    return [{
        "tx_id": r[0],
        "timestamp_utc": r[1],
        "from_address": r[2],
        "to_address": r[3],
        "token": r[4],
        "amount": to_decimal(r[5]),
        "raw": json.loads(r[6]) if r[6] else {}
    } for r in rows]

def evaluate_rules_and_detect_anomalies(conn, wallets, thresholds, anomaly_params):
    alerts = []
    anomalies = []
    now = datetime.now(timezone.utc)

    for w in wallets:
        since_7d = now - timedelta(days=7)
        since_30d = now - timedelta(days=30)

        txs_7d = query_transactions(conn, w, since_7d)
        txs_30d = query_transactions(conn, w, since_30d)

        count_7d = len(txs_7d)
        vol_7d = sum([t["amount"] for t in txs_7d], Decimal("0"))

        if count_7d > thresholds["transaction_count"]["7d"]:
                alerts.append(  {
                    "wallet": w,
                    "rule": "transaction_count_7d",
                    "value": str(count_7d),
                    "threshold": float(thresholds["transaction_count"]["7d"]),
                    "timestamp": now.isoformat().replace("+00:00", "Z")
                })
                #alerts.append({"wallet": w, "rule": "transaction_count_7d", "value": count_7d})
        if vol_7d > thresholds["transaction_volume"]["7d"]:
                alerts.append(  {
                    "wallet": w,
                    "rule": "transaction_volume_7d",
                    "value": str(vol_7d),
                    "threshold": float(thresholds['transaction_volume']["7d"]),
                    "timestamp": now.isoformat().replace("+00:00", "Z")
                })
            #alerts.append({"wallet": w, "rule": "transaction_volume_7d", "value": float(vol_7d)})

        amounts_all = [t["amount"] for t in txs_30d] or [Decimal("0")]
        median_amt = statistics.median([float(a) for a in amounts_all])
        for t in txs_30d:
            if float(t["amount"]) > anomaly_params["large_tx_multiplier"] * median_amt:
                anomalies.append({
                    "wallet": w,
                    "anomaly_type": "large_transaction",
                    "transaction_id": t["tx_id"],
                    "amount": float(t["amount"]),
                    "reason": f"Amount is  {float(t['amount'])} larger than historical median",
                })

    return alerts, anomalies

# ----------------------------
# Guardar JSON
# ----------------------------
def save_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    print(f"✅ Guardado {path} ({len(obj)} items)")

# ----------------------------
# Main
# ----------------------------
def run_pipeline(db_path=SQLITE_DB, thresholds=DEFAULT_THRESHOLDS, wallets=WALLETS_TO_MONITOR):
    conn = sqlite3.connect(db_path)
    init_db(conn)
    print("Cargando transacciones desde JSON local...")

    for w in wallets:
        txs = fetch_transactions_from_json(w)
        for tx in txs:
            insert_transaction(conn, tx)

    print("Evaluando reglas y anomalías...")
    alerts, anomalies = evaluate_rules_and_detect_anomalies(conn, wallets, thresholds, ANOMALY_PARAMS)
    save_json(ALERTS_JSON, alerts)
    save_json(ANOMALIES_JSON, anomalies)
    conn.close()
    print("✅ Pipeline completado (modo offline).")

if __name__ == "__main__":
    run_pipeline()

