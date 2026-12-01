# 图像精确近邻检索的批处理与多核协同优化

本项目为《系统优化》课程项目，对应课程案例“检索 / 数据处理 + PC”方向。围绕 Fashion-MNIST 784 维像素空间的精确 Top-10 近邻检索，在保持距离定义、返回条目数与同距排序规则完全一致的前提下，从计算组织与并行执行两个层次实施优化，并配套完整的消融实验、数值等价性校验与 Z3 形式化验证。

## 核心结果

- **实验负载**：Fashion-MNIST 官方 60,000 张训练图像作为图库（另测 10,000 / 30,000 规模），测试集前 128 张作为查询，784 维原始 `uint8` 像素，精确平方欧氏距离 Top-10（同距按编号升序）。
- **驻留索引查询（60k）**：单线程直接计算基线中位耗时 **2.399 秒**，双层优化后降至 **0.076 秒（加速 31.42 倍）**。
- **全新进程端到端（60k）**：涵盖解释器启动、模块导入、读盘解压、索引构建与查询输出（未清空系统文件缓存），中位耗时由 **3.213 秒**降至 **0.863 秒（加速 3.72 倍）**。
- **严格一致性**：105 次正式配对计时、45 次含索引构建运行及 6 次全新进程测量均返回逐项一致的图像编号与距离。
- **形式化与边界校验**：65,536 组像素对穷举、90 组整数参考配置、960,000 项真实距离矩阵零误差核验；Z3 SMT 验证完成 **26 项正确性质（UNSAT）、5 组错误对照（SAT）、31 项前提可满足性检查**，全部 **62 份** SMT-LIB 公式通过独立 `z3` 命令行进程重放，并辅以 6,015 组 `stable_topk` 穷举比对。

## 优化思路

1. **计算组织层（范数缓存 + 分批 GEMM）**：提前缓存图库平方范数，将平方欧氏距离改写为分批矩阵乘法（`D = ||q||² + ||x||² - 2QXᵀ`），把逐查询扫描图库转换为对缓存友好的批量 GEMM。
2. **执行资源层（共享只读并行 + 禁用嵌套线程）**：采用 `ThreadPoolExecutor`（调参选定 `batch=16, workers=8`）并行处理查询块，各工作线程共享只读图库并按输入顺序合并结果；同时通过 `threadpoolctl` 将底层 BLAS 限制为单线程，消除外层工作线程与内层 BLAS 之间的过度订阅。

## 快速开始与复现

### 环境要求

- Python 3.12，建议 4 GB 以上可用内存
- 依赖列表见 [requirements.txt](requirements.txt)

安装依赖：

```bash
pip install -r requirements.txt
```

### 一键复现

在项目根目录执行：

```bash
python -X utf8 reproduce.py
```

脚本按顺序执行：Z3 形式化证明与 SMT-LIB 独立重放 → 数据完整性与算法核验 → 3 规模 × 5 变体 × 7 轮配对计时 → 6 次全新进程测量 → 原始记录审计。使用随仓库固化的 `batch=16, workers=8` 配置，所有输出写入带时间戳的新目录，不会覆盖 [results/reference/](results/reference/) 中的基准证据。

其他常用模式：

```bash
# 仅做小规模功能冒烟测试（不用于性能结论）
python -X utf8 reproduce.py --smoke

# 仅重跑 Z3 形式化验证与公式重放
python -X utf8 reproduce.py --formal-only

# 基于已保存的 reference 数据重新生成研究报告与图表
python -X utf8 src/build_report.py
```

### 跨平台与重新调参说明

- **数据与离线求解器**：Fashion-MNIST 原始压缩包已置于 `data/`，仅当本地缺失时由 `src/data.py` 从公开镜像下载并核验 MD5/SHA-256。Windows x64 环境下首次运行形式化验证会自动校验 `formal/wheels/` 中的 `z3-solver==4.15.4.0` 离线包并安装至项目局部目录 `.formal_deps/`；Linux / macOS 需先通过 `pip install -r requirements.txt` 安装对应平台的 Z3 发行包。
- **BLAS 差异**：原始实验环境的 NumPy 绑定 MKL sequential，而通用 pip 安装可能链接 OpenBLAS，因此跨机复现时检索结果应完全一致，绝对耗时与加速比需以本机实测为准（环境快照见 [results/reference/env.json](results/reference/env.json)）。
- **在新机器上重新调参**：不传 `--config` 参数即可在独立开发集查询上重新搜索最优批次与线程数：

```bash
python -X utf8 src/experiment.py --out results/new_machine
python -X utf8 src/pipeline.py --results results/new_machine
python -X utf8 src/audit.py --results results/new_machine
```

## 目录结构

| 路径 | 说明 |
|---|---|
| `output/研究报告.pdf` / `output/研究报告.md` | 完整研究报告（PDF 版与可编辑 Markdown 版） |
| `output/figures/` | 性能曲线与检索示例图（PDF + 300 DPI PNG） |
| `reproduce.py` | 一键复现入口脚本 |
| `src/retrieval.py` | 核心检索实现（直接距离基线、分批 GEMM、多线程调度与稳定 Top-k） |
| `src/data.py` | 数据校验、IDX 解析与缺失下载 |
| `src/experiment.py` / `src/pipeline.py` | 参数调优、随机配对计时、建索引计时与全新进程端到端计时 |
| `src/verify.py` / `src/audit.py` | `int64` 参考实现、边界测试与实验记录完整性审计 |
| `src/formal_verify.py` | Z3 形式化建模、反例测试、实现连接测试与 SMT-LIB 重放 |
| `src/build_report.py` / `src/package.py` | 报告生成脚本与交付包 SHA-256 封装校验 |
| `formal/形式化验证说明.md` | 形式化性质、前提条件、源码映射与信任边界说明 |
| `formal/results/reference/` | 26 项 UNSAT、5 项 SAT 负对照及 62 份 SMT-LIB 原始求解记录 |
| `results/reference/` | 调参记录、105 条正式计时、端到端数据、组件诊断与结果矩阵 |
| `verification.json` | 65,536 像素对穷举、90 组整数 oracle、边界测试与 960,000 项真实距离核验结果 |
| `data/` | Fashion-MNIST 原始数据文件、校验清单与许可说明 |
| `SHA256SUMS.txt` | 仓库交付文件 SHA-256 校验清单 |

## 形式化验证与边界说明

本项目重点验证图像精确近邻检索的批处理与多核 CPU 协同优化，实验范围为精确像素 L2 检索，未与近似索引（如 FAISS / HNSW）或 GPU 实现做横向评测，也未采集硬件 PMU 缓存事件（缓存局部性机理解释由批处理与逐查询消融及组件计时提供间接支撑）。

Z3 验证针对距离等价变换、数值范围、`binary64` 像素算术、Top-k 选择契约及并行分块映射的算法模型展开，覆盖任意有限维度（数学归纳）及 `N=1..8`、`N=12, k=10` 全符号 Top-k 模型；底层 NumPy/BLAS 二进制与线程运行时属于信任边界。详细边界讨论见 [formal/形式化验证说明.md](formal/形式化验证说明.md) 与 [output/研究报告.md](output/研究报告.md)。

## AI 使用情况声明

本项目在方案调研、代码原型搭建、测试与验证脚本编写及文档润色过程中使用了 AI 编程助手（Codex）辅助：

- **AI 辅助范围**：探讨计算组织与并行层面的优化思路，协助编写基准测试框架、`build_report.py` 报告生成脚本以及 Z3 SMT 形式化性质的初始建模模板。
- **人工主导与核验**：优化架构选型、实验边界设计（包含逐查询消融、全流程进程计时及消融对照）、形式化性质的前置条件与负对照设计均由本人把控；所有基准测试、数据一致性校验、Z3 求解及源码核对均在本地真实运行并通过审查，报告中的数据和结论完全基于实际测量结果。
- **复现独立性**：项目运行与一键复现仅依赖本地 Python 数值栈与离线 Z3 求解器，不依赖任何 AI API 或外部服务。

## 许可与致谢

Fashion-MNIST 数据集许可见 [data/FASHION_MNIST_LICENSE.txt](data/FASHION_MNIST_LICENSE.txt)，Z3 求解器许可见 [formal/Z3_LICENSE.txt](formal/Z3_LICENSE.txt)，完整文献引用见研究报告第 8 节。
