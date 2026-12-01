# L8 课程项目：图像精确近邻检索的批处理与多核优化

本项目对应《L8 系统优化的两个案例》最后一页的课程作业。题目属于“检索/数据处理 + PC”范围。报告和实测数据已在 2026-11-11 生成。

## 先看什么

- `output/研究报告.pdf`：完整研究报告，包括研究意义、方法、结果、相关工作、数值等价性和局限。
- `output/研究报告.md`：可编辑的报告文本。
- `src/retrieval.py`：核心实现，直接距离与批处理 GEMM 两条路径。
- `results/reference/summary.json`：正式实验结果；`timings.csv` 是 105 条逐次原始计时。
- `verification.json`：65,536 组像素穷举、90 组整数 oracle 配置、7 项边界检查及 960,000 个真实距离验证。
- `formal/形式化验证说明.md`：新增 Z3 证明范围、前提、源码对应和重放方法。
- `formal/results/reference/`：26 项 UNSAT、5 个 SAT 错误版本及 62 份 SMT-LIB 的独立进程重放记录。

## 项目结果与口径

真实数据：Fashion-MNIST 官方 60,000 张训练图像作为完整图库，测试集前 128 张作为查询，784 维原始像素，精确 Top-10。另测 10,000/30,000 图库规模。

两个优化层次：

1. 应用/计算组织层：缓存图库范数，把距离计算重写为分批 GEMM，通过批处理复用图库数据。
2. 执行资源层：8 个工作线程共享只读图库；每个 BLAS 内核限制为 1 线程，避免嵌套并行。

60k 图库实测：驻留索引下完整查询中位数由约 **2.399 秒降至 0.076 秒（31.42 倍）**；全新进程从启动、导入、读盘解压到结果输出，由约 **3.213 秒降至 0.863 秒（3.72 倍）**。精确值、七轮配对统计及置信区间见报告和原始数据。后者没有清空系统文件缓存，也不含下载时间。

这是精确的像素相似度检索，不是语义分类任务。未与 FAISS/HNSW/GPU 做实验，不宣称超过它们。没有采集硬件 PMU 事件，不把缓存机理解释写成实测缓存命中率。

## 本机一键复现（已验证的环境）

在本目录打开 PowerShell：

```powershell
& "D:\ecnu\envs\tiny\python.exe" -X utf8 .\reproduce.py
```

流程：SMT 证明与保存公式重放 → 数据校验与正确性检查 → 3 规模×5 变体×7 次正式计时 → 6 个全新进程计时 → 原始记录审计。使用随包冻结的 `batch=16, workers=8` 配置，每次创建新的结果目录，不覆盖原始 `reference`。预计数分钟，耗时随机器变化。

先做小规模功能检查：

```powershell
& "D:\ecnu\envs\tiny\python.exe" -X utf8 .\reproduce.py --smoke
```

快速模式只验证可运行性，不可用其小规模计时替换正式性能结论。

只重跑形式化验证及公式重放：

```powershell
& "D:\ecnu\envs\tiny\python.exe" -X utf8 .\reproduce.py --formal-only
```

Windows x64 首次执行会校验随包的 `z3-solver==4.15.4.0` wheel，并离线安装到项目 `.formal_deps/`。此过程不更改 tiny 或全局环境。其他平台应先安装 requirements.txt 中相应平台的固定 Z3 版本。完整命令、信任边界和反例说明见 `formal/形式化验证说明.md`。

数据已经包含在 `data/` 中，无需联网。只有数据文件缺失时才自动从公开 Keras 镜像下载，下载后检查固定 MD5 和 IDX 结构，并记录 SHA-256。总压缩数据约 31 MB。没有使用 GPU，不需要 AI API、密钥或网络服务。

## 换一台电脑

要求 Python 3.12、足够内存（推荐至少 4 GB 空闲）以及 requirements.txt 中的依赖。可在自己的虚拟环境中执行：

```text
<该环境的python完整路径> -m pip install -r requirements.txt
<该环境的python完整路径> -X utf8 reproduce.py
```

当前机器已经实测；未单独创建一个空白环境重新安装。pip 安装的 NumPy 可能使用 OpenBLAS，而本次原始运行使用 MKL sequential，因此数值应一致，性能不保证相同。`results/reference/env.json` 保存真实 CPU、系统、解释器、依赖、线程环境和 BLAS 构建；`effective_threadpools.json` 保存生效的线程数。

若需要在新机器重新调参，运行下面命令，不传 `--config` 即会先执行独立查询调参：

```text
<python完整路径> -X utf8 src/experiment.py --out results/new_machine
<python完整路径> -X utf8 src/pipeline.py --results results/new_machine
<python完整路径> -X utf8 src/audit.py --results results/new_machine
```

`--out` 必须为不存在的新目录，以保护历史证据。

## 文件导航

| 文件或目录 | 用途 |
|---|---|
| `reproduce.py` | 一键入口，所有 Python 子进程使用同一解释器 |
| `src/data.py` | 原始数据下载、固定校验和、IDX 解析 |
| `src/retrieval.py` | 精确 Top-10、批处理和线程并行 |
| `src/experiment.py` | 调参、正式配对计时、建索引计时、组件诊断、统计 |
| `src/pipeline.py` | 全新子进程的总耗时测量 |
| `src/verify.py` | 独立 int64 参考计算、穷举和边界用例 |
| `src/audit.py` | 检查完整实验组、结果一致性和摘要重算 |
| `src/build_report.py` | 从 reference 数据再生成报告和图表 |
| `src/package.py` | 结构检查、SHA-256 封装和 ZIP 校验 |
| `src/formal_verify.py` | Z3 模型、前提非空检查、错误版本反例、真实实现连接测试与 CLI 重放 |
| `formal/results/reference/` | 形式化求解结果、源码哈希、反例、62 份 SMT-LIB、命令行重放 |
| `formal/wheels/` | 固定 Z3 Win64 离线安装包 |
| `data/` | 两份原始 gzip、数据清单与许可 |
| `results/reference/tuning.csv` | 16 组参数×3 次的开发集测量 |
| `results/reference/timings.csv` | 105 次正式计时、执行顺序、CPU 时间、返回后 RSS、结果哈希 |
| `results/reference/topk_*.npz` | 各规模的实际 Top-10 编号与距离 |
| `results/reference/one_shot.json` | 45 次“内存原图→构建→查询”的计时 |
| `results/reference/pipeline.json` | 6 次全新进程的总时间及组件时间 |
| `results/reference/breakdown.json` | 18 次距离/Top-k 组件诊断 |
| `results/reference/source_hashes.json` | 正式运行开始时的核心源码哈希；不会补写历史 |
| `output/figures/` | 曲线和检索实例，PNG + PDF 双格式 |
| `SHA256SUMS.txt` | 交付包中所有文件的校验和 |

重建报告（读取已保存的 reference，不重新测性能）：

```powershell
& "D:\ecnu\envs\tiny\python.exe" -X utf8 .\src\build_report.py
```

Markdown 适合自行修订；若再次运行报告生成器，会按源码内容重新生成该 Markdown 和 PDF。

## 关于形式化验证和 AI 辅助

新增 Z3 SMT 验证：**26 项正确性质 UNSAT、5 个错误模型 SAT、31 项非空前提检查，以及全部 62 份公式的独立命令行进程重放。**另有 6,015 组真实 Top-k 实现连接测试。核心检索源码与原性能实验保持一致。

证明对象为距离变换、数值范围、部分 IEEE-754 性质、Top-k 契约与并行分块的明确模型。Top-k 的全符号展开覆盖 N=1..8 的所有 k 及 N=12,k=10；任意规模的结论依赖显式计数契约。模型到源码的映射、NumPy/BLAS 和有序线程执行器属于信任边界。**没有宣称对整个 Python/NumPy/BLAS 二进制完成形式化证明。**

项目使用 Codex 辅助设计、编写和检查，所有性能数字来自本机真实运行。复现本身不需要 AI 环境；提交者应理解实现、核对报告并能解释消融结果。

## 提交前

请按课程要求补充你自己的姓名、学号和班级；这些信息没有猜填。课件最后一页写明 **12 月 14 日前**提交报告、代码和复现材料，收件人为助教 `tyliu@stu.ecnu.edu.cn` 和教师 `jmguo@dase.ecnu.edu.cn`。本项目文件已本地准备，没有发送邮件。

数据来源及许可见 `data/FASHION_MNIST_LICENSE.txt`；完整参考文献见报告。
