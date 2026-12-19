# -*- coding: utf-8 -*-
"""
X API v2 (GET /2/tweets/counts/all) で、指定語を含む投稿数を月別に集計し、
data/monthly.json と data/monthly.csv に書き出します。

GitHub Actions から実行される想定です。設定は環境変数で受け取ります。
  X_BEARER_TOKEN : X API の Bearer Token(リポジトリの Secret に登録)
  QUERY          : 検索語 (既定: 少子化)
  START_DATE     : 集計開始日 YYYY-MM-DD (既定: 2020-01-01)
"""

import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

URL = "https://api.x.com/2/tweets/counts/all"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def fetch(params, token):
    url = URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    retries = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                return json.loads(res.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", None)
            # X側の一時的な障害(5xx)や通信エラーは、待って最大5回まで再試行
            if (code is None or code >= 500) and retries < 5:
                retries += 1
                wait = 30 * retries
                print(f"一時的なエラー({code or e})のため {wait} 秒後に再試行します ({retries}/5)")
                time.sleep(wait)
                continue
            if code is None:
                raise
            if code == 429:
                reset = e.headers.get("x-rate-limit-reset")
                wait = max(int(reset) - int(time.time()), 5) if reset else 60
                print(f"レート制限のため {wait} 秒待機します...")
                time.sleep(wait)
                continue
            print(f"APIエラー {e.code}: {e.read().decode('utf-8', 'replace')}")
            sys.exit(1)


def main():
    token = os.environ.get("X_BEARER_TOKEN")
    if not token:
        print("X_BEARER_TOKEN が設定されていません(リポジトリの Secrets を確認してください)。")
        sys.exit(1)

    query = os.environ.get("QUERY") or "少子化"
    start_date = os.environ.get("START_DATE") or "2020-01-01"

    # 途中の月が混ざらないよう、今月1日(UTC)までの完了した月だけを集計
    now = datetime.now(timezone.utc)
    end_time = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    params = {
        "query": query,
        "start_time": f"{start_date}T00:00:00Z",
        "end_time": end_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "granularity": "day",
    }

    monthly = {}
    requests = 0
    while True:
        data = fetch(params, token)
        requests += 1
        for row in data.get("data", []):
            month = row["start"][:7]
            monthly[month] = monthly.get(month, 0) + row["tweet_count"]
        next_token = data.get("meta", {}).get("next_token")
        if not next_token:
            break
        params["next_token"] = next_token
        time.sleep(1)

    rows = sorted(monthly.items())
    os.makedirs(OUT_DIR, exist_ok=True)

    result = {
        "query": query,
        "start_date": start_date,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "note": "月の区切りはUTC基準です",
        "months": [{"month": m, "count": c} for m, c in rows],
    }
    with open(os.path.join(OUT_DIR, "monthly.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    with open(os.path.join(OUT_DIR, "monthly.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["月", "投稿数"])
        w.writerows(rows)

    print(f"「{query}」: {len(rows)} か月分 / 合計 {sum(monthly.values()):,} 件 / リクエスト {requests} 回")


if __name__ == "__main__":
    main()
