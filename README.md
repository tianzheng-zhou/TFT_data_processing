当然！以下是更新后的 **README.md**，在其中新增了对 TFT 关键参数（迁移率、阈值电压、亚阈值摆幅、开关比）**计算方法的详细说明**：

---

# TFT 参数自动提取工具

本项目用于从 **Keysight B1500A 半导体参数分析仪** 导出的 CSV 数据文件中，自动提取薄膜晶体管（TFT）的关键电学性能参数，包括迁移率、阈值电压、亚阈值摆幅、开关比等，并将结果汇总到 Excel 表格中。

---

## ✨ 功能亮点

- **兼容 B1500A 标准 CSV 输出格式**：自动识别 `DataName` / `DataValue` 结构。
- **支持迟滞扫描数据处理**：可选择正向（forward）或反向（reverse）扫描段进行分析。
- **自动参数提取**：
  - 饱和区场效应迁移率（μ_sat）
  - 阈值电压（Vth）
  - 亚阈值摆幅（SS, Subthreshold Swing）
  - 开关电流比（Ion/Ioff）
  - 开态/关态电流（Ion, Ioff）
- **灵活配置**：通过 `config.json` 自定义器件尺寸、介电常数、处理策略等。
- **批量处理**：自动遍历指定文件夹内所有 `.csv` 文件并生成汇总报告。

---

## 📁 项目结构

```
tft-extractor/
├── config.json             # 主配置文件（覆盖默认设置）
├── default_config.json     # 默认配置模板
├── main.py                 # 主程序入口
├── data_loader.py          # B1500A CSV 文件解析与数据分割
├── extractor.py            # TFT 参数提取核心逻辑
├── requirements.txt        # Python 依赖库
└── README.md
```

---

## ⚙️ 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

> 所需库：`pandas`, `numpy`, `openpyxl`, `scipy`, `matplotlib`

### 2. 准备数据

将 B1500A 导出的 **转移特性曲线（Transfer Curve）CSV 文件** 放入一个文件夹（例如 `./data_input`）。
确保文件包含列：`VG`, `ID` 或 `ID1`（其他如 `VD`, `IG` 可选）。

> 💡 提示：输出特性曲线（Output Curve）会被自动跳过。

### 3. 配置参数

编辑 `config.json`：

```json
{
  "paths": {
    "input_folder": "D:\\your\\data\\path",   // 输入 CSV 文件夹路径
    "output_file": "./results.xlsx"           // 输出 Excel 路径
  },
  "device_params": {
    "W_um": 200,         // 沟道宽度（微米）
    "L_um": 20,          // 沟道长度（微米）
    "Ci_F_cm2": 1.5e-8   // 单位面积栅介质电容（F/cm²）
  },
  "processing": {
    "sweep_direction": "forward",   // 扫描方向："forward" 或 "reverse"
    "noise_avg_points": 5,          // 计算 Ion/Ioff 时取平均的点数
    "V_cutoff_for_fit": 0.1         // （当前未使用，预留）
  }
}
```

> 若 `config.json` 不存在，程序会提示错误。可复制 `default_config.json` 作为起点。

### 4. 运行程序

```bash
python main.py
```

程序将：
- 扫描 `input_folder` 中所有 `.csv` 文件
- 解析、分割、提取参数
- 生成 `tft_extraction_results.xlsx`（或你在配置中指定的文件）

---

## 📊 输出结果说明

生成的 Excel 文件包含以下列：

| 列名 | 含义 |
|------|------|
| `Filename` | 原始 CSV 文件名 |
| `Mobility_Sat (cm²/Vs)` | 饱和区迁移率 |
| `Vth (V)` | 阈值电压 |
| `SS (V/dec)` | 亚阈值摆幅（越小越好） |
| `On_Off_Ratio` | 开关电流比（科学计数法） |
| `I_on (A)` | 开态电流（取最大 n 点平均） |
| `I_off (A)` | 关态电流（取最小 n 点平均） |

> ⚠️ 注意：当前假设器件为 **N 型**（对 `ID` 取绝对值处理）。若处理 P 型器件，结果仍有效，但 Vth 为负值。

---

## 🔬 参数提取方法详解

本工具基于 **饱和区转移特性曲线**（即固定漏极电压 $V_D$，扫描栅极电压 $V_G$，测量漏极电流 $I_D$）提取以下关键参数：

### 1. **饱和区场效应迁移率（$\mu_{\text{sat}}$）与阈值电压（$V_{\text{th}}$）**

在强反型饱和区，理想 TFT 的电流-电压关系为：

$$
I_D = \frac{W C_i \mu}{2L} (V_G - V_{\text{th}})^2
$$

其中：
- $W$：沟道宽度（cm）
- $L$：沟道长度（cm）
- $C_i$：单位面积栅介质电容（F/cm²）
- $\mu$：场效应迁移率（cm²/V·s）

对两边开平方得：

$$
\sqrt{I_D} = \sqrt{\frac{W C_i \mu}{2L}} \cdot (V_G - V_{\text{th}})
$$

即 $\sqrt{I_D}$ 与 $V_G$ 呈线性关系。
本工具执行以下步骤：
1. 对原始 $I_D$ 取绝对值并开平方得到 $\sqrt{|I_D|}$；
2. 使用 Savitzky-Golay 滤波器平滑 $\sqrt{I_D}$ 曲线；
3. 计算其对 $V_G$ 的一阶导数，找到**斜率最大处**（对应跨导峰值，通常位于开启区域）；
4. 在该点附近选取一段数据（约总点数的 5%），进行线性拟合：$\sqrt{I_D} = k V_G + b$；
5. 由拟合斜率 $k$ 和截距 $b$ 反推：
   - $\mu_{\text{sat}} = \dfrac{2 L k^2}{W C_i}$
   - $V_{\text{th}} = -\dfrac{b}{k}$

> ✅ 该方法避免了人为选择线性区，提升自动化程度。

---

### 2. **亚阈值摆幅（Subthreshold Swing, SS）**

亚阈值摆幅定义为使漏极电流变化一个数量级所需的栅压增量，单位为 V/dec。理想值受热力学限制（室温下 ≈ 60 mV/dec）。

计算公式为：

$$
\text{SS} = \left( \frac{d \log_{10} I_D}{d V_G} \right)_{\text{max}}^{-1}
$$

即 SS 是 $\log_{10}(I_D)$ 对 $V_G$ 曲线**最大斜率的倒数**。

本工具实现方式：
1. 对 $I_D$ 加小量（1e⁻²⁵）防止 $\log(0)$；
2. 计算 $\log_{10}(I_D + 10^{-25})$；
3. 使用 Savitzky-Golay 滤波器求导（抗噪）；
4. 取导数的最大正值（对应最陡峭的开启斜率）；
5. SS = 1 / max_slope。

> ⚠️ 若最大斜率 ≤ 0（如器件未开启或噪声过大），返回 `NaN`。

---

### 3. **开关电流比（$I_{\text{on}}/I_{\text{off}}$）**

定义为开态电流与关态电流的比值，反映器件的开关能力。

本工具采用稳健估计：
- 将所有 $|I_D|$ 值排序；
- 取**最大的 `noise_avg_points` 个点**的平均值作为 $I_{\text{on}}$；
- 取**最小的 `noise_avg_points` 个点**的平均值作为 $I_{\text{off}}$；
- 比值：$\text{On/Off Ratio} = I_{\text{on}} / I_{\text{off}}$

> 默认 `noise_avg_points = 5`，可在 `config.json` 中调整以抑制测量噪声影响。

