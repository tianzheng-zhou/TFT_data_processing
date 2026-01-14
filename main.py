import json
import os
import glob
import pandas as pd
from data_loader import load_b1500_csv, split_hysteresis
from extractor import TFTExtractor


def main():
    # 1. 加载配置
    try:
        # 修改点：添加 encoding='utf-8' 参数
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
    except FileNotFoundError:
        print("错误: 找不到 config.json 文件")
        return
    except json.JSONDecodeError as e:
        print(f"配置文件格式错误: {e}")
        return

    input_dir = config['paths']['input_folder']
    output_file = config['paths']['output_file']

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    # 获取所有csv文件
    csv_files = glob.glob(os.path.join(input_dir, "*.csv"))
    print(f"在 {input_dir} 中找到 {len(csv_files)} 个 CSV 文件。")

    results = []

    for file_path in csv_files:
        filename = os.path.basename(file_path)
        print(f"正在处理: {filename} ...")

        try:
            # 2. 加载数据
            raw_df = load_b1500_csv(file_path)

            # 简单的检查：这是转移曲线吗？(必须包含 VG 和 ID1)
            if 'VG' not in raw_df.columns or ('ID1' not in raw_df.columns and 'ID' not in raw_df.columns):
                print(f"  -> 跳过: 列名不匹配 (可能是输出曲线?)")
                continue

            # 3. 预处理：提取单向扫描
            sweep_dir = config['processing'].get('sweep_direction', 'forward')
            clean_df = split_hysteresis(raw_df, vg_col='VG', direction=sweep_dir)

            if len(clean_df) < 5:
                print("  -> 警告: 有效数据点过少，跳过")
                continue

            # 4. 参数提取
            extractor = TFTExtractor(clean_df, config)

            # 计算各项参数
            ratio, i_on, i_off = extractor.get_on_off_ratio()
            ss = extractor.get_subthreshold_swing()
            vth, mu_sat, slope_k, intercept_b = extractor.get_saturation_params()

            # 5. 记录结果
            results.append({
                "Filename": filename,
                "Type": config['device_params'].get('type', 'n-type'),
                "Mobility_Sat (cm2/Vs)": round(mu_sat, 4),
                "Vth (V)": round(vth, 4),
                "SS (V/dec)": round(ss, 4),
                "On_Off_Ratio": f"{ratio:.2e}",
                "I_on (A)": f"{i_on:.2e}",
                "I_off (A)": f"{i_off:.2e}",
                "Fit_Slope_k": slope_k,  # 调试用
                "Fit_Intercept_b": intercept_b  # 调试用
            })

            print(f"  -> 成功: Mu={mu_sat:.2f}, Vth={vth:.2f}")

        except Exception as e:
            print(f"  -> 处理失败: {str(e)}")
            import traceback
            traceback.print_exc()

    # 6. 保存到 Excel
    if results:
        res_df = pd.DataFrame(results)
        # 调整列顺序
        cols = ["Filename", "Mobility_Sat (cm2/Vs)", "Vth (V)", "SS (V/dec)", "On_Off_Ratio", "I_on (A)", "I_off (A)"]
        res_df = res_df[cols]

        res_df.to_excel(output_file, index=False)
        print(f"\n处理完成！结果已保存至: {output_file}")
    else:
        print("\n没有生成任何结果。")


if __name__ == "__main__":
    main()
