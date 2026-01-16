import pandas as pd
import numpy as np
import os
import csv


def load_b1500_csv(filepath):
    """
    读取 B1500A 风格的 CSV 文件。
    策略：寻找 'DataName' 行作为表头，读取后续以 'DataValue' 开头的行。
    """
    header_row_index = -1

    # 1. 预读取文件以定位 Header
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()
        for i, line in enumerate(lines):
            if line.startswith("DataName"):
                header_row_index = i
                break

    if header_row_index == -1:
        raise ValueError(f"在文件 {filepath} 中未找到 'DataName' 标识行。")

    # 2. 使用 pandas 读取
    # 我们跳过 header 之前的所有行
    df = pd.read_csv(filepath, skiprows=header_row_index)

    # 3. 清洗数据
    # B1500A 格式通常第一列是标识符 "DataName"/"DataValue"，我们需要去掉它
    # 列名目前应该是 ['DataName', 'VG', 'VD', 'IG', 'ID', 'ID1', ...]
    # 我们只保留数值列，且去掉第一列

    # 获取有效列名 (从第1列开始，第0列是 'DataName' 字符串)
    valid_columns = df.columns[1:]

    # 筛选只包含 'DataValue' 的行（通常全是，但为了保险）
    df = df[df.iloc[:, 0] == 'DataValue']

    # 截取有效数据区域，并转换为数字
    data_df = df.iloc[:, 1:].copy()
    data_df.columns = valid_columns

    # 清洗列名：去除首尾空格
    cleaned_columns = [col.strip() for col in valid_columns]
    data_df.columns = cleaned_columns


    # 强制转换为浮点数
    data_df = data_df.apply(pd.to_numeric, errors='coerce')
    # ===== 新增调试代码 =====
    print(f"  -> 解析到的列名: {list(data_df.columns)}")
    # ========================
    return data_df


def split_hysteresis(df, vg_col='VG', direction='forward'):
    """
    将双向扫描数据分割，并返回指定方向的数据。
    direction: 'forward' (Vg 增加) 或 'reverse' (Vg 减小)
    """
    vg = df[vg_col].values

    # 找到 Vg 的转折点（最大值或最小值索引）
    # 假设通常是从 负 -> 正 -> 负，或者 0 -> 正 -> 0
    # 我们找最大值的索引作为分割点
    max_idx = np.argmax(vg)
    min_idx = np.argmin(vg)

    # 简单的分割逻辑：假设数据只有一段去程和一段回程
    # 如果起始点小于结束点，或者最大值在中间

    # 拆分成两段
    seg1 = df.iloc[:max_idx + 1]
    seg2 = df.iloc[max_idx:]

    # 判断 seg1 是 forward 还是 reverse
    is_seg1_forward = seg1[vg_col].iloc[-1] > seg1[vg_col].iloc[0]

    target_df = None

    if direction == 'forward':
        target_df = seg1 if is_seg1_forward else seg2
    else:  # reverse
        target_df = seg1 if not is_seg1_forward else seg2

    # 重置索引
    return target_df.reset_index(drop=True)


def extract_clean_csv_from_raw(raw_filepath, output_filepath):
    """
    从原始 B1500A CSV 中提取仅包含 DataName/DataValue 的干净表格，
    并保存为新 CSV（不含第一列标识符）。

    输入：原始 CSV 路径
    输出：干净 CSV 路径
    """
    header_line = None
    data_lines = []

    # 读取原始文件
    with open(raw_filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            parts = stripped.split(',')
            if parts[0] == 'DataName':
                header_line = parts[1:]  # 跳过第一列
            elif parts[0] == 'DataValue':
                data_lines.append(parts[1:])  # 跳过第一列

    if header_line is None:
        raise ValueError(f"未在 {raw_filepath} 中找到 DataName 行")

    # 写入新文件
    os.makedirs(os.path.dirname(output_filepath), exist_ok=True)
    with open(output_filepath, 'w', encoding='utf-8', newline='') as f_out:
        writer = csv.writer(f_out)
        writer.writerow(header_line)
        writer.writerows(data_lines)

    print(f"  -> 已保存初步处理文件: {os.path.basename(output_filepath)}")

