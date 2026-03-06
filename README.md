# 核磁共振 T₂ 谱分析工具 - 部署指南

## 环境要求

- Python 3.9 或更高版本
- Windows/Mac/Linux 操作系统

## 快速开始

### 1. 安装 Python

确保已安装 Python 3.9+，可以通过以下命令检查版本：
```bash
python --version
```

如果未安装，请从 [Python官网](https://www.python.org/downloads/) 下载并安装。

### 2. 克隆或复制项目

将整个项目文件夹复制到目标电脑的任意位置。

### 3. 创建虚拟环境（推荐）

在项目目录下创建虚拟环境：

**Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**Mac/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. 安装依赖

激活虚拟环境后，运行：
```bash
pip install -r requirements.txt
```

如果下载速度慢，可以使用国内镜像源：
```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 5. 运行程序

```bash
streamlit run nmr_t2_analyzer.py
```

程序会自动在浏览器中打开，默认地址为：http://localhost:8501

## 使用说明

### 数据文件格式

Excel 文件必须包含以下列：

1. **Time(ms)** - 弛豫时间（毫秒），必须列
2. **Proportion** - 原始饱和曲线，用于计算驱油效率
3. **其他列** - 各驱替介质曲线（如：水驱、气驱、聚合物驱等）

### 功能特性

- 批量导入多个 Excel 文件
- PCHIP 平滑插值处理 T₂ 谱
- 对数坐标和线性坐标两种积分方法
- 自动计算驱油效率（EOR）
- 生成高质量 T₂ 谱图
- 导出图像和汇总表格

### 积分方法说明

程序提供两种积分方法：

1. **对数坐标积分**：S_log = ∫y d(log₁₀T)
   - 适用于宽时间范围的 T₂ 谱分析
   - 数值较小，便于比较

2. **线性坐标积分**：S_lin = ∫y dT
   - 直接在原始时间轴上积分
   - 数值较大，符合传统计算习惯

### 驱油效率计算公式

EOR (%) = (S_original - S_i) / S_original × 100%

其中：
- S_original：原始曲线的积分面积
- S_i：驱替后曲线的积分面积

## 常见问题

### Q1: 安装依赖时出现 SSL 错误

**解决方案：** 使用国内镜像源
```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### Q2: Streamlit 启动失败

**解决方案：** 确保已激活虚拟环境
```bash
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux
```

### Q3: 中文显示乱码

**解决方案：** 确保系统已安装中文字体，或使用英文界面

### Q4: 内存不足

**解决方案：** 减少同时处理的文件数量，或增加系统内存

## 系统要求

- **最低配置：**
  - 4GB RAM
  - 1GB 可用磁盘空间
  - 双核处理器

- **推荐配置：**
  - 8GB+ RAM
  - 2GB+ 可用磁盘空间
  - 四核处理器

## 文件说明

- `nmr_t2_analyzer.py` - 主程序文件
- `requirements.txt` - Python 依赖包列表
- `README.md` - 本说明文件

## 技术支持

如遇到问题，请检查：
1. Python 版本是否正确
2. 虚拟环境是否正确激活
3. 依赖包是否完整安装
4. Excel 文件格式是否正确

## 更新日志

- v1.0.0 - 初始版本
  - 支持 T₂ 谱分析
  - 驱油效率计算
  - 批量文件处理
  - 图像和表格导出