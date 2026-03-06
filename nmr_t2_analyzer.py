"""
核磁共振 T2 谱分析工具
功能：
  1. 批量导入多个 Excel 文件，每个文件独立分析
  2. 对 Time(ms) 取对数后绘制平滑 T2 谱曲线（PCHIP 插值）
  3. 在对数坐标下计算各驱替介质的驱油效率（EOR）
  4. 以表格形式展示 EOR 结果

依赖安装：
  pip install streamlit pandas numpy matplotlib scipy openpyxl
运行方式：
  streamlit run nmr_t2_analyzer.py
"""

import io
import warnings
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.font_manager import FontProperties
from scipy.interpolate import PchipInterpolator
from scipy.integrate import trapezoid
import streamlit as st

warnings.filterwarnings("ignore")
matplotlib.use("Agg")

# ─────────────────────────────────────────────
# 全局绘图样式配置（学术规范）
# ─────────────────────────────────────────────
TIMES_NR = FontProperties(family="Times New Roman", size=11)
TIMES_NR_TITLE = FontProperties(family="Times New Roman", size=12, weight="bold")
TIMES_NR_LABEL = FontProperties(family="Times New Roman", size=11)
TIMES_NR_TICK = FontProperties(family="Times New Roman", size=10)

# 低饱和度科研配色（区分度强）
COLORS = [
    "#2166AC",  # 蓝
    "#D6604D",  # 红
    "#4DAC26",  # 绿
    "#8073AC",  # 紫
    "#E08214",  # 橙
    "#35978F",  # 青
    "#BF812D",  # 棕
]

INTERP_POINTS = 800  # 插值点数


# ─────────────────────────────────────────────
# 核心数据处理函数
# ─────────────────────────────────────────────

def load_excel(file) -> pd.DataFrame:
    """读取 Excel，自动选择第一个 Sheet，返回清洗后的 DataFrame。"""
    df = pd.read_excel(file, sheet_name=0)
    df.columns = [str(c).strip() for c in df.columns]
    # 删除 Time(ms) 或全行为 NaN 的行
    df = df.dropna(subset=["Time(ms)"])
    df = df[df["Time(ms)"] > 0].reset_index(drop=True)
    return df


def get_drive_columns(df: pd.DataFrame) -> list:
    """返回除 Time(ms) 之外的所有数据列名。"""
    return [c for c in df.columns if c != "Time(ms)"]


def pchip_smooth(log_t: np.ndarray, y: np.ndarray, n_points: int = INTERP_POINTS):
    """
    在对数时间轴上做 PCHIP 平滑插值。
    返回：(log_t_smooth, y_smooth)
    """
    # 去除 y 为 NaN 的点
    mask = ~np.isnan(y)
    lt, yv = log_t[mask], y[mask]
    if len(lt) < 2:
        # 点数太少，无法插值，直接返回原始点
        return lt, yv
    interp = PchipInterpolator(lt, yv)
    lt_smooth = np.linspace(lt.min(), lt.max(), n_points)
    ys = interp(lt_smooth)
    ys = np.clip(ys, 0, None)  # 保证非负（物理约束）
    return lt_smooth, ys


def integrate_log(log_t: np.ndarray, y: np.ndarray) -> float:
    """
    对数坐标积分：S = ∫ y d(log₁₀T)
    梯形法则，作用于 (log₁₀T, y)。
    """
    return float(trapezoid(y, log_t))


def integrate_linear(log_t: np.ndarray, y: np.ndarray) -> float:
    """
    线性坐标积分：S = ∫ y dT
    将 log₁₀T 还原为 T 后再做梯形积分，与 Origin 默认行为一致。
    """
    t_linear = 10.0 ** log_t
    return float(trapezoid(y, t_linear))


def compute_eor(df: pd.DataFrame) -> dict:
    """
    计算各驱替介质的驱油效率（EOR），同时用两种积分方法。
    返回 dict：
      {列名: {
          "S_log_orig": float,   # 原始曲线对数积分
          "S_lin_orig": float,   # 原始曲线线性积分
          "S_log_drv":  float,   # 驱替曲线对数积分
          "S_lin_drv":  float,   # 驱替曲线线性积分
          "EOR_log":    float,   # 对数积分 EOR (%)
          "EOR_lin":    float,   # 线性积分 EOR (%)
      }, ...}
    """
    log_t = np.log10(df["Time(ms)"].values.astype(float))
    drive_cols = get_drive_columns(df)

    if "Proportion" not in drive_cols:
        return {}

    lt_s, ys = pchip_smooth(log_t, df["Proportion"].values.astype(float))

    result = {}
    for col in drive_cols:
        if col == "Proportion":
            continue
        lt_s2, ys2 = pchip_smooth(log_t, df[col].values.astype(float))

        # 检查公共区间是否存在
        common_min = max(lt_s.min(), lt_s2.min())
        common_max = min(lt_s.max(), lt_s2.max())
        if common_min >= common_max:
            # 无重叠区间，无法计算 EOR
            result[col] = {
                "S_log_orig": float("nan"),
                "S_lin_orig": float("nan"),
                "S_log_drv":  float("nan"),
                "S_lin_drv":  float("nan"),
                "EOR_log":    float("nan"),
                "EOR_lin":    float("nan"),
            }
            continue

        # 对齐到公共插值区间
        lt_common = np.linspace(common_min, common_max, INTERP_POINTS)
        interp_orig = PchipInterpolator(lt_s, ys)
        interp_drv  = PchipInterpolator(lt_s2, ys2)
        y_orig_c = np.clip(interp_orig(lt_common), 0, None)
        y_drv_c  = np.clip(interp_drv(lt_common),  0, None)

        s_log_orig = integrate_log(lt_common, y_orig_c)
        s_log_drv  = integrate_log(lt_common, y_drv_c)
        s_lin_orig = integrate_linear(lt_common, y_orig_c)
        s_lin_drv  = integrate_linear(lt_common, y_drv_c)

        eor_log = (s_log_orig - s_log_drv) / s_log_orig * 100.0 if s_log_orig > 0 else float("nan")
        eor_lin = (s_lin_orig - s_lin_drv) / s_lin_orig * 100.0 if s_lin_orig > 0 else float("nan")

        result[col] = {
            "S_log_orig": round(s_log_orig, 6),
            "S_lin_orig": round(s_lin_orig, 4),
            "S_log_drv":  round(s_log_drv,  6),
            "S_lin_drv":  round(s_lin_drv,  4),
            "EOR_log":    round(eor_log, 2),
            "EOR_lin":    round(eor_lin, 2),
        }
    return result


# ─────────────────────────────────────────────
# 绘图函数
# ─────────────────────────────────────────────

def plot_t2(df: pd.DataFrame, sample_name: str) -> plt.Figure:
    """
    绘制 T2 谱图：
      - X 轴：log₁₀(Time/ms)，显示为 10^x 刻度
      - Y 轴：Proportion / Signal Amplitude
      - 所有列均绘出平滑曲线
    """
    log_t = np.log10(df["Time(ms)"].values.astype(float))
    drive_cols = get_drive_columns(df)

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    for i, col in enumerate(drive_cols):
        y = df[col].values.astype(float)
        lt_s, ys = pchip_smooth(log_t, y)
        label = col
        lw = 1.8 if col == "Proportion" else 1.5
        ls = "-" if col == "Proportion" else "--"
        ax.plot(
            lt_s, ys,
            color=COLORS[i % len(COLORS)],
            linewidth=lw,
            linestyle=ls,
            label=label,
        )

    # X 轴刻度：以 10 的幂次显示
    x_min, x_max = log_t.min(), log_t.max()
    ax.set_xlim(x_min - 0.05 * (x_max - x_min), x_max + 0.05 * (x_max - x_min))

    def log_formatter(val, pos):
        exp = int(round(val))
        return r"$10^{" + str(exp) + r"}$"

    ax.xaxis.set_major_formatter(ticker.FuncFormatter(log_formatter))
    major_ticks = np.arange(np.floor(x_min), np.ceil(x_max) + 1, 1)
    ax.set_xticks(major_ticks)

    # 轴标签
    ax.set_xlabel(r"$T_2$ / ms", fontproperties=TIMES_NR_LABEL)
    ax.set_ylabel("Proportion / –", fontproperties=TIMES_NR_LABEL)
    # 标题仅使用英文/LaTeX，避免中文文件名在 matplotlib 中乱码
    ax.set_title(r"NMR $T_2$ Relaxation Spectrum", fontproperties=TIMES_NR_TITLE)

    # 刻度字体
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontproperties(TIMES_NR_TICK)

    # 图例（无边框）
    leg = ax.legend(
        prop=TIMES_NR,
        frameon=False,
        loc="upper right",
    )

    # 坐标轴四边框
    for spine in ax.spines.values():
        spine.set_linewidth(0.8)
        spine.set_color("black")

    ax.tick_params(axis="both", direction="in", length=4, width=0.8)
    ax.yaxis.set_minor_locator(ticker.AutoMinorLocator())
    ax.xaxis.set_minor_locator(ticker.AutoMinorLocator(5))
    ax.tick_params(which="minor", direction="in", length=2, width=0.6)

    # Y 轴下限为 0
    ymin, ymax = ax.get_ylim()
    ax.set_ylim(0, ymax * 1.1)

    plt.tight_layout()
    return fig


def fig_to_bytes(fig: plt.Figure) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    buf.seek(0)
    return buf.getvalue()


# ─────────────────────────────────────────────
# Streamlit 界面
# ─────────────────────────────────────────────

def main():
    st.set_page_config(
        page_title="NMR T₂ 谱分析工具",
        page_icon="🧪",
        layout="wide",
    )

    # ── 标题 ──
    st.title("🧪 核磁共振 T₂ 谱分析工具")
    st.caption(
        "支持批量导入 Excel 文件 | PCHIP 平滑插值 | 对数坐标积分计算驱油效率（EOR）"
    )
    st.divider()

    # ── 侧边栏：文件上传 ──
    with st.sidebar:
        st.header("📂 数据导入")
        uploaded_files = st.file_uploader(
            "选择 Excel 文件（可多选）",
            type=["xlsx", "xls"],
            accept_multiple_files=True,
            help="每个文件须包含 Time(ms) 列与至少一列信号数据（如 Proportion、水驱、气驱等）",
        )
        st.markdown("---")
        st.markdown(
            "**列命名规则**\n"
            "- `Time(ms)`：弛豫时间（必须）\n"
            "- `Proportion`：原始饱和曲线（必须）\n"
            "- 其余列：各驱替介质曲线（可选）"
        )

    if not uploaded_files:
        st.info("👈 请在左侧上传一个或多个 Excel 文件以开始分析。")
        return

    # ── 驱油效率汇总表（跨文件） ──
    all_eor_rows = []

    # ── 逐文件处理 ──
    for file in uploaded_files:
        sample_name = file.name.replace(".xlsx", "").replace(".xls", "")

        try:
            df = load_excel(file)
        except Exception as e:
            st.error(f"❌ 文件 **{file.name}** 读取失败：{e}")
            continue

        drive_cols = get_drive_columns(df)

        if "Time(ms)" not in df.columns:
            st.error(f"❌ 文件 **{file.name}** 缺少 `Time(ms)` 列，已跳过。")
            continue

        if "Proportion" not in drive_cols:
            st.warning(f"⚠️ 文件 **{file.name}** 缺少 `Proportion` 列，无法计算 EOR，仅绘图。")

        # ── 折叠卡片 ──
        with st.expander(f"📊 样品：{sample_name}", expanded=True):
            col_info, col_fig = st.columns([1, 3])

            # ── 积分与 EOR 结果计算 ──
            log_t_arr = np.log10(df["Time(ms)"].values.astype(float))

            # 原始曲线积分（两种方法）
            if "Proportion" in drive_cols:
                lt_s0, ys0 = pchip_smooth(log_t_arr, df["Proportion"].values.astype(float))
                s_orig_log = integrate_log(lt_s0, ys0)
                s_orig_lin = integrate_linear(lt_s0, ys0)
            else:
                s_orig_log = s_orig_lin = None

            eor_dict = compute_eor(df)

            # ── 构建展示表格 ──
            rows_list = []

            # 原始曲线行
            orig_row = {
                "曲线":                 "Proportion（原始）",
                "S_log ∫y d(log T)":   round(s_orig_log, 6) if s_orig_log is not None else "–",
                "S_lin ∫y dT":         round(s_orig_lin, 4) if s_orig_lin is not None else "–",
                "EOR_log (%)":         "–",
                "EOR_lin (%)":         "–",
            }
            rows_list.append(orig_row)

            # 各驱替曲线行
            for col, vals in eor_dict.items():
                rows_list.append({
                    "曲线":                col,
                    "S_log ∫y d(log T)":  vals["S_log_drv"],
                    "S_lin ∫y dT":        vals["S_lin_drv"],
                    "EOR_log (%)":        vals["EOR_log"],
                    "EOR_lin (%)":        vals["EOR_lin"],
                })

            with col_info:
                st.markdown("**数据概览**")
                st.dataframe(
                    df.describe().round(4),
                    use_container_width=True,
                    height=280,
                )
                st.markdown(f"**数据点数：** {len(df)}")
                st.markdown(f"**数据列：** {', '.join(drive_cols)}")

                # ── 积分与 EOR 结果展示 ──
                st.markdown("**积分与驱油效率结果**")
                if len(rows_list) > 0:
                    result_df = pd.DataFrame(rows_list)
                    st.dataframe(result_df, use_container_width=True, hide_index=True)

            with col_fig:
                fig = plot_t2(df, sample_name)
                st.pyplot(fig, use_container_width=True)

                # 下载按钮
                png_bytes = fig_to_bytes(fig)
                st.download_button(
                    label="⬇️ 下载图像 (PNG)",
                    data=png_bytes,
                    file_name=f"{sample_name}_T2spectrum.png",
                    mime="image/png",
                )
                plt.close(fig)

            # 加入跨文件汇总
            if eor_dict and s_orig_log is not None:
                summary_row = {
                    "样品": sample_name,
                    "S₀_log": round(s_orig_log, 6),
                    "S₀_lin": round(s_orig_lin, 4),
                }
                for col, vals in eor_dict.items():
                    summary_row[f"{col}_EOR_log(%)"] = vals["EOR_log"]
                    summary_row[f"{col}_EOR_lin(%)"] = vals["EOR_lin"]
                all_eor_rows.append(summary_row)
            elif s_orig_log is not None:
                all_eor_rows.append({
                    "样品": sample_name,
                    "S₀_log": round(s_orig_log, 6),
                    "S₀_lin": round(s_orig_lin, 4),
                    "备注": "无驱替列",
                })

    # ── 跨文件 EOR 汇总表 ──
    if len(all_eor_rows) > 0:
        st.divider()
        st.subheader("📋 所有样品驱油效率汇总")
        summary_df = pd.DataFrame(all_eor_rows).set_index("样品")

        # 格式化显示（保留 2 位小数，添加 % 单位）
        # 只对数值列应用格式化，避免字符串列报错
        formatter = {}
        for col in summary_df.columns:
            if summary_df[col].dtype in [np.float64, np.float32, int]:
                formatter[col] = "{:.2f} %"
        
        styled = summary_df.style.format(formatter).set_table_styles(
            [
                {
                    "selector": "th",
                    "props": [
                        ("font-family", "Times New Roman"),
                        ("font-size", "13px"),
                        ("background-color", "#f0f4f8"),
                    ],
                }
            ]
        )
        st.dataframe(styled, use_container_width=True)

        # 下载汇总 CSV
        csv_bytes = summary_df.reset_index().to_csv(index=False, encoding="utf-8-sig").encode()
        st.download_button(
            label="⬇️ 下载汇总表 (CSV)",
            data=csv_bytes,
            file_name="EOR_summary.csv",
            mime="text/csv",
        )

    # ── 方法说明 ──
    with st.expander("📖 方法说明", expanded=False):
        st.markdown(
            r"""
**T₂ 谱平滑方法：PCHIP（保形分段三次 Hermite 插值）**

在等对数间隔的 $\log_{10}(T_2)$ 轴上进行 PCHIP 插值，插值点数为 800，
保证曲线单调性在局部保持、无过冲、无负值，物理意义明确。

**驱油效率计算公式：**

$$
\text{EOR}_i = \frac{S_{\text{original}} - S_i}{S_{\text{original}}} \times 100\%
$$

**两种积分方法对比：**

| 方法 | 公式 | 特点 |
|---|---|---|
| 对数坐标积分（推荐） | $S = \int y \, \mathrm{d}(\log_{10} T)$ | 各孔径区间等权，符合 NMR 物理意义 |
| 线性坐标积分（Origin默认） | $S = \int y \, \mathrm{d}T$ | 大 $T$ 端（大孔）权重被放大，数值远大于对数积分 |

两者关系：$\int y\,\mathrm{d}T = \int y \cdot T\ln(10)\,\mathrm{d}(\log_{10}T)$，即线性积分在大 $T$ 处放大了 $T\ln(10)$ 倍。

**适用假设：**
- 各 T₂ 谱已完成归一化或按统一基准采集；
- 驱替前后岩样孔隙结构不发生不可逆变化（适用于常规弱敏感岩心）；
- EOR > 0 表示流体被驱出（剩余油减少）；EOR < 0 需检查数据质量。
            """
        )


if __name__ == "__main__":
    main()
