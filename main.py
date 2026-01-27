import json
import os
import glob
import pandas as pd
import numpy as np
from data_loader import load_b1500_csv, split_hysteresis, extract_clean_csv_from_raw
from extractor import TFTExtractor


def interpolate_to_100mv_step(vg_data, id_data, vg_range=(-5, 5)):
    """
    将VG和ID数据插值到100mV步长

    参数:
        vg_data: 原始VG数据
        id_data: 原始ID数据
        vg_range: VG范围，默认(-5, 5)

    返回:
        插值后的VG和ID数据
    """
    try:
        # 确保数据是numpy数组
        vg_data = np.array(vg_data)
        id_data = np.array(id_data)

        # 检查数据范围
        vg_min, vg_max = vg_range
        target_vg = np.arange(vg_min, vg_max + 0.1, 0.1)  # 100mV步长

        # 使用线性插值
        interpolated_id = np.interp(target_vg, vg_data, id_data)

        return target_vg, interpolated_id
    except Exception as e:
        print(f"插值失败: {e}")
        return vg_data, id_data  # 如果插值失败，返回原始数据


def resolve_paths(config):
    """
    根据 config['mode'] 解析出 input_dir 和 output_file 路径。
    返回 (input_dir, output_file)
    """
    mode = config.get('mode', 'direct')

    if mode == 'direct':
        input_dir = config['direct_mode']['input_folder']
        output_file = config['direct_mode']['output_file']
    elif mode == 'workspace':
        ws = config['workspace_mode']
        workspace_dir = ws['workspace_dir']
        input_dir = os.path.join(workspace_dir, ws['input_subdir'])
        output_file = os.path.join(workspace_dir, ws['output_subdir'], ws['output_filename'])
    else:
        raise ValueError(f"不支持的模式: {mode}。请使用 'direct' 或 'workspace'。")

    return input_dir, output_file


def main():
    # 1. 加载配置
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
    except FileNotFoundError:
        print("错误: 找不到 config.json 文件")
        return
    except json.JSONDecodeError as e:
        print(f"配置文件格式错误: {e}")
        return

    # 2. 解析输入/输出路径
    try:
        input_dir, output_file = resolve_paths(config)
    except KeyError as e:
        print(f"配置缺失必要字段: {e}")
        return
    except ValueError as e:
        print(str(e))
        return

    # 3. 确保输出目录存在（尤其对 workspace 模式）
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    # 4. 获取所有 CSV 文件
    csv_files = glob.glob(os.path.join(input_dir, "*.csv"))
    print(f"在 {input_dir} 中找到 {len(csv_files)} 个 CSV 文件。")

    if not csv_files:
        print("警告: 未找到任何 CSV 文件，请检查路径是否正确。")

    results = []

    # 新增：工作区模式下用于合并转移特性曲线的数据
    merged_transfer_data = None
    if config.get('mode') == 'workspace':
        merged_transfer_data = {}

    for file_path in csv_files:

        # ===== 新增：工作区模式下保存初步处理文件 =====
        if config.get('mode') == 'workspace':
            ws = config['workspace_mode']
            processed_subdir = ws.get('processed_subdir', 'processed_data')
            workspace_dir = ws['workspace_dir']
            rel_path = os.path.relpath(file_path, os.path.join(workspace_dir, ws['input_subdir']))
            processed_file = os.path.join(workspace_dir, processed_subdir, rel_path)
            try:
                extract_clean_csv_from_raw(file_path, processed_file)
            except Exception as e:
                print(f"  -> 初步处理失败: {e}")
        # ==============================================

        filename = os.path.basename(file_path)
        print(f"正在处理: {filename} ...")

        try:
            # 5. 加载数据
            raw_df = load_b1500_csv(file_path)

            # 检查是否为转移曲线
            if 'VG' not in raw_df.columns or ('ID1' not in raw_df.columns and 'ID' not in raw_df.columns):
                print(f"  -> 跳过: 列名不匹配 (可能是输出曲线?)")
                continue

            # 6. 预处理：提取单向扫描
            sweep_dir = config['processing'].get('sweep_direction', 'forward')
            clean_df = split_hysteresis(raw_df, vg_col='VG', direction=sweep_dir)

            if len(clean_df) < 5:
                print("  -> 警告: 有效数据点过少，跳过")
                continue

            # 7. 参数提取
            extractor = TFTExtractor(clean_df, config)
            ratio, i_on, i_off = extractor.get_on_off_ratio()
            ss = extractor.get_subthreshold_swing()
            vth, mu_sat, slope_k, intercept_b = extractor.get_saturation_params()

            # 8. 记录结果
            results.append({
                "Filename": filename,
                "Type": config['device_params'].get('type', 'n-type'),
                "Mobility_Sat (cm2/Vs)": round(mu_sat, 4),
                "Vth (V)": round(vth, 4),
                "SS (V/dec)": round(ss, 4),
                "On_Off_Ratio": f"{ratio:.2e}",
                "I_on (A)": f"{i_on:.2e}",
                "I_off (A)": f"{i_off:.2e}",
                "Fit_Slope_k": slope_k,
                "Fit_Intercept_b": intercept_b
            })

            # 新增：在工作区模式下收集转移特性曲线数据
            if config.get('mode') == 'workspace':
                # 获取ID列名（可能是'ID'或'ID1'）
                id_column = 'ID1' if 'ID1' in clean_df.columns else 'ID'

                # 使用文件名（不含扩展名）作为列名
                file_key = os.path.splitext(filename)[0]

                # 获取VG和ID数据
                vg_data = clean_df['VG'].values
                id_data = clean_df[id_column].values

                # 插值到100mV步长
                interpolated_vg, interpolated_id = interpolate_to_100mv_step(vg_data, id_data)

                # 收集插值后的数据
                if 'VG' not in merged_transfer_data:
                    merged_transfer_data['VG'] = interpolated_vg

                merged_transfer_data[f'ID_{file_key}'] = interpolated_id

            print(f"  -> 成功: Mu={mu_sat:.2f}, Vth={vth:.2f}")

        except Exception as e:
            print(f"  -> 处理失败: {str(e)}")
            import traceback
            traceback.print_exc()

    # 9. 保存结果
    if results:
        res_df = pd.DataFrame(results)
        cols = ["Filename", "Mobility_Sat (cm2/Vs)", "Vth (V)", "SS (V/dec)", "On_Off_Ratio", "I_on (A)", "I_off (A)"]
        res_df = res_df[cols]
        res_df.to_csv(output_file, index=False)
        print(f"\n✅ 处理完成！结果已保存至: {output_file}")

        # 新增：在工作区模式下保存合并的转移特性曲线数据
        if config.get('mode') == 'workspace' and merged_transfer_data and len(merged_transfer_data) > 1:
            try:
                merged_df = pd.DataFrame(merged_transfer_data)
                merged_output_file = os.path.join(os.path.dirname(output_file), 'merged_transfer_curves_100mv.csv')
                merged_df.to_csv(merged_output_file, index=False)
                print(f"✅ 合并的转移特性曲线(100mV步长)已保存至: {merged_output_file}")
                print(f"   数据范围: {merged_transfer_data['VG'][0]:.1f}V 到 {merged_transfer_data['VG'][-1]:.1f}V")
                print(f"   数据点数: {len(merged_transfer_data['VG'])}")
            except Exception as e:
                print(f"⚠️  保存合并数据失败: {e}")
    else:
        print("\n❌ 没有生成任何有效结果。")


if __name__ == "__main__":
    main()