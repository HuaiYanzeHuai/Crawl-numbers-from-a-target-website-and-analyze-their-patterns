import subprocess
import sys

# 自动安装 requests 库（如果未安装）
try:
    import requests
except ImportError:
    print("[get.py] 检测到未安装 requests，正在自动安装...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
    import requests

import json
import time
import os
import re
import multiprocessing

SAVE_PATH = os.path.join(os.path.dirname(__file__), "save_c.json")

# 初始状态模板
INITIAL_STATE = {
    "range": 0,
    "path": {},
    "number": {},
    "cheek": 1,
    "clear": 0,
    "trigger": 0
}

# ── 读写锁（防止 multiprocessing 并发写冲突） ──
json_lock = multiprocessing.Lock()


def read_json() -> dict:
    """安全读取 JSON 文件。"""
    if not os.path.exists(SAVE_PATH):
        return INITIAL_STATE.copy()
    with json_lock:
        try:
            with open(SAVE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return INITIAL_STATE.copy()


def write_json(data: dict):
    """安全写入 JSON 文件。"""
    with json_lock:
        with open(SAVE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)


# ── 辅助函数 ──

def get_max_valid(range_val: int) -> int:
    """
    根据 range 的位数返回最大有效数字：
      - range 为个位数（0-9）  → 最大 9
      - range 为十位数（10-99）→ 最大 99
      - range 为百位数（100+）→ 最大 999（不做千位）
    """
    if range_val < 10:
        return 9
    elif range_val < 100:
        return 99
    else:
        return 999


def add_number(data: dict, numbers: list) -> list:
    """
    对数字列表进行计数，返回长度为 range+1 的数组。
    同时按 range 的位数过滤超出范围的数字。
    """
    r = data.get("range", 0)
    arr = [0] * (r + 1)
    max_valid = get_max_valid(r)

    for n in numbers:
        if 0 <= n <= max_valid and n <= r:
            arr[n] += 1

    return arr


def crawl_url(url: str, timeout: int = 10):
    """爬取 URL，返回响应文本，失败返回空字符串。"""
    try:
        resp = requests.get(url, timeout=timeout, headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        })
        return resp.text if resp.status_code == 200 else ""
    except requests.RequestException:
        return ""


def extract_numbers(text: str) -> list:
    """从文本中提取所有整数。"""
    return [int(m) for m in re.findall(r'\d+', text)]


def array_to_number_dict(arr: list) -> dict:
    """将计数数组转换为 {number0: count, number1: count, ...} 格式。"""
    d = {}
    for i, count in enumerate(arr):
        if count > 0:
            d[f"number{i}"] = count
    return d


# ── 进程函数 ──

def crawler_process():
    """爬取 + 数字统计进程：等待 trigger==1 → 爬取一次 → 重置 trigger"""
    print("[crawler] 爬取进程已启动，等待触发...")
    while True:
        try:
            data = read_json()
            trigger = data.get("trigger", 0)

            # 只有 trigger==1 时才执行一次爬取
            if trigger != 1:
                time.sleep(1)
                continue

            print("[crawler] 检测到 trigger=1，开始爬取...")

            path = data.get("path", {})
            cheek = data.get("cheek", 0)

            if cheek == 0 or cheek is False:
                print("[crawler] cheek 无效，跳过本次爬取")
                data["trigger"] = 0
                write_json(data)
                continue

            if not path or not isinstance(path, dict) or len(path) == 0:
                print("[crawler] path 为空，跳过本次爬取")
                data["trigger"] = 0
                write_json(data)
                continue

            all_numbers = []
            for key, val in path.items():
                url = val if isinstance(val, str) and (
                    val.startswith("http://") or val.startswith("https://")
                ) else None
                if url is None:
                    continue

                text = crawl_url(url)
                if text:
                    nums = extract_numbers(text)
                    all_numbers.extend(nums)
                    print(f"[crawler] {key}: 提取到 {len(nums)} 个数字")
                else:
                    print(f"[crawler] {key}: 爬取失败")

            if all_numbers:
                arr = add_number(data, all_numbers)
                data["number"] = array_to_number_dict(arr)
                total = sum(arr)
                print(f"[crawler] 已更新 number 数据，共 {total} 个有效数字")

            # 重置 trigger
            data["trigger"] = 0
            write_json(data)
            print("[crawler] trigger 已重置为 0，等待下次触发")

        except Exception as e:
            print(f"[crawler] 错误: {e}")

        time.sleep(2)


def monitor_process():
    """监测 clear 字段进程：检测到 clear==1 时重置 JSON 为初始状态"""
    print("[monitor] 监测进程已启动")
    while True:
        try:
            data = read_json()
            clear = data.get("clear", 0)

            if clear == 1:
                print("[monitor] 检测到 clear=1，执行重置...")
                write_json(INITIAL_STATE.copy())
                print("[monitor] 重置完成")

        except Exception as e:
            print(f"[monitor] 错误: {e}")

        time.sleep(2)


def main():
    print("[get.py] 启动 multiprocessing ...")
    print(f"[get.py] 监测文件: {SAVE_PATH}")

    p1 = multiprocessing.Process(target=crawler_process, daemon=True)
    p2 = multiprocessing.Process(target=monitor_process, daemon=True)

    p1.start()
    p2.start()

    try:
        p1.join()
        p2.join()
    except KeyboardInterrupt:
        print("[get.py] 收到退出信号")


if __name__ == "__main__":
    main()
