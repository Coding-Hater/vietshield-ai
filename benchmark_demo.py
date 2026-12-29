"""Đo HTTP qua loopback trên demo cục bộ, không lưu nội dung vào lịch sử."""
import json
import math
import platform
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from time import perf_counter


def request(path, body=None):
    connection = HTTPConnection("127.0.0.1", 18080, timeout=15)
    try:
        connection.request("POST" if body else "GET", "/api/v1/" + path,
                           body, {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        return json.loads(response.read())
    finally:
        connection.close()


def probe(_):
    start = perf_counter()
    result = request("messages/analyze", json.dumps({"text": "Phân tích tin nhắn"}))
    if result["history"] != "off" or result["model_version"] != "vs-public-sms-v2-baseline":
        raise RuntimeError("Cần demo v2 và tắt lịch sử.")
    return (perf_counter() - start) * 1000


def measure(workers, count=100):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        start = perf_counter()
        samples = sorted(pool.map(probe, range(count)))
        duration = perf_counter() - start
    return {"clients": workers, "requests": count, "requests_per_second": round(count / duration, 2),
            "p50_ms": round(samples[math.ceil(count * .50) - 1], 2),
            "p95_ms": round(samples[math.ceil(count * .95) - 1], 2)}


if __name__ == "__main__":
    status = request("ready/sms")
    if status["source"] != "refit":
        raise RuntimeError("Chạy python demo.py trước.")
    for i in range(5):
        probe(i)
    print(json.dumps({"system": platform.system(), "python": platform.python_version(),
                      "model": status, "runs": [measure(1), measure(8)]}, indent=2))
