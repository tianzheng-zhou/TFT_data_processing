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

将 B1500A 导出的 **转移特性曲线（Transfer Curve）CSV 文件** 放入一个文件夹。
确保文件包含列：`VG`, `ID` 或 `ID1`（其他如 `VD`, `IG` 可选）。

> 💡 提示：输出特性曲线（Output Curve）会被自动跳过。

### 3. 配置参数

编辑 `config.json`（可从 `default_config.json` 复制作为起点）。本工具支持两种工作模式：

#### 3.1 直接模式（direct_mode）

直接指定输入文件夹和输出文件路径，适合简单的单次数据分析：

```json
{
  "mode": "direct",
  
  "direct_mode": {
    "input_folder": "./data_input",      // 输入 CSV 文件夹路径
    "output_file": "./tft_extraction_results.csv"  // 输出结果文件路径
  },
  
  "device_params": {
    "W_um": 1000,         // 沟道宽度（微米）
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

#### 3.2 工作空间模式（workspace_mode）

基于工作空间的管理模式，自动创建和管理子目录结构，适合复杂的项目管理：

```json
{
  "mode": "workspace",
  
  "workspace_mode": {
    "workspace_dir": "D:\\实验数据\\2026-1-14",  // 工作空间根目录
    "input_subdir": "raw",                     // 原始数据子目录
    "processed_subdir": "processed_data",      // 处理后数据子目录（自动创建）
    "output_subdir": "results",                // 结果输出子目录（自动创建）
    "output_filename": "tft_extraction_results.csv"  // 结果文件名
  },
  
  "device_params": {
    "W_um": 1000,
    "L_um": 20,
    "Ci_F_cm2": 1.5e-8
  },
  "processing": {
    "sweep_direction": "forward",
    "noise_avg_points": 5,
    "V_cutoff_for_fit": 0.1
  }
}
```

**工作空间模式特点**：
- 自动在 `workspace_dir` 下创建 `processed_subdir` 和 `output_subdir` 子目录
- 将原始数据放在 `input_subdir` 中
- 处理过程中会生成中间文件保存到 `processed_subdir`
- 最终结果保存到 `output_subdir` 中
- 保持原始数据的完整性，便于后续回溯和重新处理

### 3.3 配置项说明

| 配置项 | 类型 | 说明 |
|--------|------|------|
| `mode` | string | 工作模式："direct" 或 "workspace" |
| `direct_mode.input_folder` | string | 直接模式下的输入文件夹路径 |
| `direct_mode.output_file` | string | 直接模式下的输出文件路径 |
| `workspace_mode.workspace_dir` | string | 工作空间模式下的根目录 |
| `workspace_mode.input_subdir` | string | 工作空间模式下的原始数据子目录 |
| `workspace_mode.processed_subdir` | string | 工作空间模式下的处理后数据子目录 |
| `workspace_mode.output_subdir` | string | 工作空间模式下的结果输出子目录 |
| `workspace_mode.output_filename` | string | 工作空间模式下的结果文件名 |
| `device_params.W_um` | float | 器件沟道宽度（单位：微米） |
| `device_params.L_um` | float | 器件沟道长度（单位：微米） |
| `device_params.Ci_F_cm2` | float | 单位面积栅介质电容（单位：F/cm²） |
| `processing.sweep_direction` | string | 扫描方向："forward"（正向）或 "reverse"（反向） |
| `processing.noise_avg_points` | int | 计算开态/关态电流时的平均点数（用于降噪） |
| `processing.V_cutoff_for_fit` | float | 拟合截止电压（当前未使用，预留） |

### 4. 运行程序

```bash
python main.py
```

程序将根据配置文件执行相应的工作模式：

**直接模式下**：
- 扫描 `direct_mode.input_folder` 中所有 `.csv` 文件
- 解析、分割、提取参数
- 生成结果文件到 `direct_mode.output_file` 指定路径

**工作空间模式下**：
- 扫描 `workspace_mode.workspace_dir/workspace_mode.input_subdir` 中所有 `.csv` 文件
- 对原始文件进行初步处理并保存到 `workspace_mode.processed_subdir`
- 解析、分割、提取参数
- 生成结果文件到 `workspace_mode.workspace_dir/workspace_mode.output_subdir` 目录下

---

## 📊 输出结果说明

生成的结果文件包含以下列：

| 列名 | 含义 |
|------|------|
| `Filename` | 原始 CSV 文件名 |
| `Type` | 器件类型（默认：n-type） |
| `Mobility_Sat (cm2/Vs)` | 饱和区迁移率 |
| `Vth (V)` | 阈值电压 |
| `SS (V/dec)` | 亚阈值摆幅（越小越好） |
| `On_Off_Ratio` | 开关电流比（科学计数法） |
| `I_on (A)` | 开态电流（取最大 n 点平均） |
| `I_off (A)` | 关态电流（取最小 n 点平均） |
| `Fit_Slope_k` | 线性拟合斜率 |
| `Fit_Intercept_b` | 线性拟合截距 |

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
