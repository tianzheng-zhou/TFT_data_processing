import numpy as np
import pandas as pd
from scipy.signal import savgol_filter


class TFTExtractor:
    def __init__(self, df, config):
        """
        df: 包含单向扫描数据的 DataFrame
        config: 包含 device_params 的配置字典
        """
        self.df = df
        self.W = config['device_params']['W_um'] * 1e-4  # cm
        self.L = config['device_params']['L_um'] * 1e-4  # cm
        self.Ci = config['device_params']['Ci_F_cm2']  # F/cm^2
        self.settings = config['processing']

        # 识别列名，优先使用 'ID1'，如果没有则找 'ID'
        self.col_vg = 'VG'
        self.col_id = 'ID1' if 'ID1' in df.columns else 'ID'

        # 确保数据按 Vg 升序排列 (方便计算微分)
        self.df = self.df.sort_values(by=self.col_vg).reset_index(drop=True)

        self.Vg = self.df[self.col_vg].values
        self.Id = np.abs(self.df[self.col_id].values)  # 取绝对值处理 P/N 型

    def get_on_off_ratio(self):
        """提取开关电流比"""
        n = self.settings.get('noise_avg_points', 3)

        # 排序 Id 以找到最大和最小群组
        sorted_id = np.sort(self.Id)

        # 取最大的n个点平均，最小的n个点平均
        i_on = np.mean(sorted_id[-n:])
        i_off = np.mean(sorted_id[:n])

        ratio = i_on / i_off
        return ratio, i_on, i_off

    def get_subthreshold_swing(self):
        """提取 SS (V/dec)"""
        # Log Id
        log_id = np.log10(self.Id + 1e-25)  # 加一个小量防止 log(0)

        # 简单差分求导 d(LogId)/dVg
        # 为了抗噪，可以使用 Savitzky-Golay 滤波求导
        # window_length 必须是奇数且小于数据点数
        win_len = min(11, len(self.Vg))
        if win_len % 2 == 0: win_len -= 1

        if win_len < 5:
            # 数据点太少，直接差分
            deriv = np.gradient(log_id, self.Vg)
        else:
            deriv = savgol_filter(log_id, win_len, polyorder=2, deriv=1, delta=abs(self.Vg[1] - self.Vg[0]))

        # SS 是斜率最大值的倒数
        # 我们只关心开启过程中的斜率 (对于N型，在阈值前)
        # 这里简化处理：取整个曲线最大的正斜率
        max_slope = np.max(deriv)

        if max_slope <= 0:
            return np.nan

        ss = 1 / max_slope
        return ss

    def get_saturation_params(self):
        """提取饱和区 Vth 和 Mobility"""
        # 饱和区公式: Id = (W * Ci * mu / 2L) * (Vg - Vth)^2
        # sqrt(Id) = sqrt(W * Ci * mu / 2L) * (Vg - Vth)
        # Y = sqrt(Id), X = Vg
        # 斜率 k = sqrt(W * Ci * mu / 2L)
        # 截距 b = -k * Vth  => Vth = -b/k

        sqrt_id = np.sqrt(self.Id)

        # 计算 sqrt(Id) 对 Vg 的一阶导数 (即跨导相关的项)
        # 我们要找线性区，也就是导数最大且最平坦的区域
        win_len = min(15, len(self.Vg))
        if win_len % 2 == 0: win_len -= 1

        # 平滑 sqrt_id
        if win_len > 5:
            sqrt_id_smooth = savgol_filter(sqrt_id, win_len, 2)
        else:
            sqrt_id_smooth = sqrt_id

        gm_deriv = np.gradient(sqrt_id_smooth, self.Vg)

        # 找到最大斜率点 (即跨导最大点)
        max_deriv_idx = np.argmax(gm_deriv)

        # 选取最大斜率点附近的数据进行线性拟合 (例如前后几个点)
        # 动态决定拟合范围：例如取总点数的 10%
        range_points = max(3, int(len(self.Vg) * 0.05))
        start_idx = max(0, max_deriv_idx - range_points)
        end_idx = min(len(self.Vg), max_deriv_idx + range_points)

        X_fit = self.Vg[start_idx:end_idx]
        Y_fit = sqrt_id[start_idx:end_idx]

        # 线性拟合 Y = kX + b
        coeffs = np.polyfit(X_fit, Y_fit, 1)
        k = coeffs[0]
        b = coeffs[1]

        # 计算物理参数
        # k = sqrt( (W * Ci * mu) / (2 * L) )
        # k^2 = (W * Ci * mu) / (2 * L)
        # mu = k^2 * 2 * L / (W * Ci)

        mu_sat = (k ** 2) * 2 * self.L / (self.W * self.Ci)
        v_th = -b / k

        return v_th, mu_sat, k, b  # 返回 k, b 用于后续可能的绘图
