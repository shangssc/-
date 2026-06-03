#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第一步：事件与 SEED 文件时间匹配
注：SEED文件直接使用
"""

import os
import re
import json
from datetime import datetime

# ======================== 配置 ========================
EVENT_DAT_PATH = './event.dat'
SEED_ROOT = './20263.SEED'
MATCH_WINDOW_SEC = 60
OUTPUT_JSON = 'evid_matched.json'
# =====================================================

def parse_event_time_flexible(time_str):
    """智能解析时间，返回 (hh, mm, ss) 或 None"""
    ts = time_str.strip()
    if not ts.isdigit():
        return None
    # 补齐到至少6位（HHMMSS）
    if len(ts) < 6:
        ts = ts.zfill(6)
    elif len(ts) > 6:
        # 超过6位的，只取前6位作为时分秒，后面的视为百分秒
        ts = ts[:6]
    try:
        hh = int(ts[0:2])
        mm = int(ts[2:4])
        ss = int(ts[4:6])
        if hh > 23 or mm > 59 or ss > 59:
            return None
        return hh, mm, ss
    except:
        return None

def parse_event_dat(filepath):
    evid_dict = {}
    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) < 10:
                continue
            date_str = parts[0]
            time_str = parts[1]
            try:
                evid = int(parts[-2])
            except ValueError:
                continue

            # 解析时间
            time_parsed = parse_event_time_flexible(time_str)
            if time_parsed is None:
                print(f"[警告] 时间格式异常: {time_str} (行: {line})")
                continue
            hh, mm, ss = time_parsed

            # 解析日期
            if len(date_str) != 8:
                continue
            try:
                year = int(date_str[0:4])
                month = int(date_str[4:6])
                day = int(date_str[6:8])
                otime = datetime(year, month, day, hh, mm, ss)
            except ValueError:
                print(f"[警告] 日期无效: {date_str}")
                continue

            evid_dict[evid] = [otime]
    return evid_dict

def extract_seed_info(filename):
    """从 201404271747000.IGP.SEED 提取信息"""
    m = re.match(r'^(\d{8})(\d{2})(\d{2})(\d{2})(\d*)\.([^.]+)\.SEED$', filename, re.IGNORECASE)
    if not m:
        return None, None, None
    date_str, hh, mm, ss, extra, network = m.groups()
    # 构造时间
    try:
        year = int(date_str[0:4])
        month = int(date_str[4:6])
        day = int(date_str[6:8])
        hour = int(hh)
        minute = int(mm)
        second = int(ss)
        ftime = datetime(year, month, day, hour, minute, second)
    except:
        return None, None, None
    # 文件夹名
    subsec_part = (ss + extra)[:4].ljust(4, '0')
    folder_name = f"{date_str}{hh}{mm}.{subsec_part}"
    return ftime, folder_name, network

def find_all_seed_files(root_dir):
    seed_files = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        for fname in filenames:
            if fname.lower().endswith('.seed'):
                ftime, folder, net = extract_seed_info(fname)
                if ftime:
                    rel = os.path.relpath(os.path.join(dirpath, fname), root_dir)
                    seed_files.append((rel, ftime, folder, net))
                else:
                    print(f"[跳过] 无法解析: {fname}")
    return seed_files

def match_and_report(evid_dict, seed_files):
    """进行匹配并打印每个 seed 文件的匹配情况"""
    for rel, ftime, folder, net in seed_files:
        matched = []
        for evid, data in evid_dict.items():
            otime = data[0]
            diff = abs((ftime - otime).total_seconds())
            if diff < MATCH_WINDOW_SEC:
                matched.append((evid, otime, diff))
        if matched:
            print(f"\n[匹配] Seed: {folder} ({net}) 时间: {ftime}")
            for evid, otime, diff in matched:
                print(f"     -> evid={evid}, 发震时刻={otime}, 时间差={diff:.1f}s")
                evid_dict[evid].append((folder, rel, net))
        else:
            print(f"[未匹配] Seed: {folder} ({net}) 时间: {ftime}")

    # 报告
    perfect, multi, none = [], [], []
    for evid, data in evid_dict.items():
        cnt = len(data)
        if cnt == 2:
            perfect.append(evid)
        elif cnt > 2:
            multi.append(evid)
        else:
            none.append(evid)

    print("\n==================== 最终统计 ====================")
    print(f"总事件数: {len(evid_dict)}")
    print(f"完美匹配: {len(perfect)}")
    print(f"多匹配(需人工): {len(multi)}")
    print(f"未匹配: {len(none)}")
    if multi:
        print("⚠️ 人工核对项:")
        for evid in multi:
            print(f"  evid={evid}: {evid_dict[evid]}")
    return perfect, multi, none

def save_json(evid_dict, output_path):
    matched = {k:v for k,v in evid_dict.items() if len(v) >= 2}
    out = {}
    for evid, data in matched.items():
        otime_str = data[0].strftime('%Y-%m-%d %H:%M:%S')
        matches = [{'folder': item[0], 'rel_path': item[1], 'network': item[2]} for item in data[1:]]
        out[str(evid)] = {'otime': otime_str, 'matches': matches}
    with open(output_path, 'w') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"匹配结果已保存至: {output_path}，共 {len(out)} 个事件。")

def main():
    if not os.path.exists(EVENT_DAT_PATH):
        print("event.dat 不存在"); return
    if not os.path.exists(SEED_ROOT):
        print("seed 目录不存在"); return

    evid_dict = parse_event_dat(EVENT_DAT_PATH)
    print(f"解析 event.dat 完成，共 {len(evid_dict)} 个事件。")

    seed_files = find_all_seed_files(SEED_ROOT)
    print(f"找到 {len(seed_files)} 个 seed 文件。")

    match_and_report(evid_dict, seed_files)
    save_json(evid_dict, OUTPUT_JSON)

if __name__ == '__main__':
    main()
