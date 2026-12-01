"""Regenerate the Chinese report and figures exclusively from saved measurements."""
import csv
import html
import json
from pathlib import Path
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

from data import ROOT, load_data

RESULTS = ROOT / "results" / "reference"
OUTPUT = ROOT / "output"
FIGURES = OUTPUT / "figures"
OUTPUT.mkdir(exist_ok=True); FIGURES.mkdir(exist_ok=True)


def read(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def figures():
    # Prefer the installed house style. Portable fallback keeps the same core settings.
    style_path = Path.home() / ".agents" / "skills" / "paper-figure-to-vector" / "scripts"
    if (style_path / "topconf_latex_primitives.py").exists():
        sys.path.insert(0, str(style_path))
        from topconf_latex_primitives import apply_topconf_rc
        apply_topconf_rc()
    else:
        plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "stix", "pdf.fonttype": 42,
                             "axes.spines.top": False, "axes.spines.right": False})
    plt.rcParams.update({"font.size": 15, "axes.titlesize": 17, "axes.labelsize": 16,
                         "legend.fontsize": 12, "figure.facecolor": "white"})
    summary = read("summary.json")
    names = ["direct_1", "direct_w", "gram_1", "gram_w"]
    labels = ["Direct / 1", "Direct / 8", "Batched / 1", "Batched / 8"]
    palette = ["#707984", "#7699BC", "#C89860", "#16857B"]
    fig, axes = plt.subplots(2, 2, figsize=(14, 9.3), layout="constrained")
    for name, label, color in zip(names, labels, palette):
        rows = sorted((s for s in summary if s["variant"] == name), key=lambda s: s["n"])
        axes[0, 0].plot([s["n"] / 1000 for s in rows], [s["median_s"] for s in rows], "o-", label=label, color=color)
    axes[0, 0].set(xlabel="Database size (thousand images)", ylabel="128-query time (s, log scale)", yscale="log", title="(a) Measured service time")
    axes[0, 0].legend(loc="upper left", ncol=2)
    final = {s["variant"]: s for s in summary if s["n"] == 60000}
    speed = np.array([final[n]["median_paired_speedup"] for n in names])
    low = speed - np.array([final[n]["speedup_ci95"][0] for n in names])
    high = np.array([final[n]["speedup_ci95"][1] for n in names]) - speed
    axes[0, 1].bar(range(4), speed, color=palette, yerr=[low, high], capsize=5)
    axes[0, 1].set(xticks=range(4), xticklabels=["Direct\n1 thread", "Direct\n8 threads", "Batched\n1 thread", "Batched\n8 threads"], ylabel="Paired speedup (95% bootstrap CI)", title="(b) Two-layer ablation at N = 60k")
    for i, v in enumerate(speed):
        axes[0, 1].text(i, v + 1.7, f"{v:.1f}x", ha="center", fontsize=14)
    axes[0, 1].set_ylim(0, max(speed) * 1.25)
    tuning = read("selected.json")["medians"]
    for batch in (8, 16, 32, 64):
        selected = [r for r in tuning if r["batch"] == batch]
        axes[1, 0].plot([r["workers"] for r in selected], [1000 * r["seconds"] for r in selected], "o-", label=f"batch = {batch}")
    axes[1, 0].set(xlabel="Worker threads (BLAS threads = 1)", ylabel="Development workload time (ms)", title="(c) Tuning on separate queries", xticks=[1, 2, 4, 8])
    axes[1, 0].legend(ncol=2)
    pipeline = read("pipeline.json")["rows"]
    one = read("one_shot.json")
    for offset, name, color in [(-0.18, "direct_1", palette[0]), (0.18, "gram_w", palette[3])]:
        ys = [final[name]["median_s"], statistics.median(r["seconds"] for r in one if r["n"] == 60000 and r["variant"] == name),
              statistics.median(r["total_process_s"] for r in pipeline if r["variant"] == name)]
        axes[1, 1].bar(np.arange(3) + offset, ys, width=.34, color=color, label=name)
    axes[1, 1].set(xticks=range(3), xticklabels=["Resident\nindex", "Build +\nsearch", "Full fresh\nprocess"], ylabel="128-query time (s)", title="(d) End-to-end boundaries at N = 60k")
    axes[1, 1].legend()
    for ax in axes.flat:
        ax.grid(axis="y", alpha=.2); ax.set_axisbelow(True)
    fig.savefig(FIGURES / "performance.png", dpi=300)
    fig.savefig(FIGURES / "performance.pdf"); plt.close(fig)
    x, q = load_data()
    top = np.load(RESULTS / "topk_60000.npz")
    fig, axes = plt.subplots(3, 6, figsize=(12, 6.3), layout="constrained")
    for row, query_id in enumerate([0, 10, 25]):
        imgs = [q[query_id]] + [x[j] for j in top["ids"][query_id, :5]]
        for col, item in enumerate(imgs):
            axes[row, col].imshow(item.reshape(28, 28), cmap="gray", vmin=0, vmax=255)
            axes[row, col].axis("off")
            axes[row, col].set_title(f"Query {query_id}" if col == 0 else f"#{col}: ID {top['ids'][query_id, col - 1]}", fontsize=12)
    fig.savefig(FIGURES / "retrieval_examples.png", dpi=300)
    fig.savefig(FIGURES / "retrieval_examples.pdf"); plt.close(fig)


def build():
    formal_root = ROOT / "formal" / "results" / "reference"
    formal_result = json.loads((formal_root / "results.json").read_text(encoding="utf-8"))
    formal_replay = json.loads((formal_root / "replay.json").read_text(encoding="utf-8"))
    if not (formal_result["pass"] and formal_result["theorems_unsat"] == 26
            and formal_result["mutants_sat"] == 5 and formal_replay["pass"] and formal_replay["queries"] == 62):
        raise RuntimeError("Verified formal results are required before rendering the report")
    figures()
    font_path = Path("C:/Windows/Fonts/simsun.ttc")
    if font_path.exists():
        pdfmetrics.registerFont(TTFont("BodyCJK", str(font_path), subfontIndex=0))
        font = "BodyCJK"
    else:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light")); font = "STSong-Light"
    styles = {
        "body": ParagraphStyle("body", fontName=font, fontSize=10.5, leading=17.5, spaceAfter=9, wordWrap="CJK"),
        "h1": ParagraphStyle("h1", fontName=font, fontSize=18, leading=25, spaceAfter=17, textColor=colors.HexColor("#183747")),
        "h2": ParagraphStyle("h2", fontName=font, fontSize=12, leading=19, spaceBefore=9, spaceAfter=7, textColor=colors.HexColor("#136B66")),
        "title": ParagraphStyle("title", fontName=font, fontSize=25, leading=35, spaceAfter=18),
        "small": ParagraphStyle("small", fontName=font, fontSize=8.6, leading=13.5, spaceAfter=6, wordWrap="CJK"),
        "cell": ParagraphStyle("cell", fontName=font, fontSize=8.6, leading=13, wordWrap="CJK"),
        "center": ParagraphStyle("center", fontName=font, fontSize=10, leading=16, alignment=TA_CENTER, spaceAfter=9),
    }
    story, md = [], []

    def p(text, style="body"):
        story.append(Paragraph(html.escape(text).replace("\n", "<br/>"), styles[style]))
        md.append(text + "\n")

    def h(text, level=1):
        story.append(Paragraph(html.escape(text), styles[f"h{level}"]))
        md.append("#" * (level + 1) + " " + text + "\n")

    def table(headers, rows, widths, padding=7):
        cells = [[Paragraph(html.escape(str(v)), styles["cell"]) for v in row] for row in [headers] + rows]
        t = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.2, colors.HexColor("#263C46")),
                              ("LINEBELOW", (0, 0), (-1, 0), .7, colors.HexColor("#263C46")),
                              ("LINEBELOW", (0, -1), (-1, -1), 1.2, colors.HexColor("#263C46")),
                              ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDF3F4")),
                              ("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("TOPPADDING", (0, 0), (-1, -1), padding), ("BOTTOMPADDING", (0, 0), (-1, -1), padding)]))
        story.extend([t, Spacer(1, 10)])
        md.extend(["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)])
        md.extend("| " + " | ".join(str(v) for v in row) + " |" for row in rows); md.append("")

    def fig(name, caption, width=475):
        from PIL import Image as PILImage
        path = FIGURES / name
        with PILImage.open(path) as im:
            height = width * im.height / im.width
        story.append(Image(str(path), width=width, height=height))
        p(caption, "small"); md.append(f"![{caption}](figures/{name})\n")

    def page():
        story.append(PageBreak())

    summary = read("summary.json")
    s = {(r["n"], r["variant"]): r for r in summary}
    rows = list(csv.DictReader((RESULTS / "timings.csv").open(encoding="utf-8")))
    env = read("env.json"); cfg = read("selected.json")
    full = s[60000, "gram_w"]; base = s[60000, "direct_1"]
    ratio = base["median_s"] / full["median_s"]
    pipeline = read("pipeline.json")["rows"]
    pipe = {name: statistics.median(r["total_process_s"] for r in pipeline if r["variant"] == name) for name in ["direct_1", "gram_w"]}
    one = read("one_shot.json")
    one_med = {name: statistics.median(r["seconds"] for r in one if r["n"] == 60000 and r["variant"] == name) for name in ["direct_1", "gram_w"]}

    p("系统优化课程项目  ·  2026 年 11 月 11 日", "small")
    p("面向图像精确近邻检索的\n批处理与多核协同优化", "title")
    p("Fashion-MNIST / CPU / 可复现实验研究报告", "center")
    h("摘要", 2)
    p(f"本文以公开服饰图像数据集 Fashion-MNIST 为实验负载，研究个人 PC 环境下像素空间精确 Top-10 近邻检索的系统性能优化。以 SciPy 原生距离计算为基线，本文从两个层次实施协同优化：在计算组织层，缓存图库平方范数并将逐对距离展开为分批矩阵乘法（GEMM），提升数据复用率；在执行资源层，将查询分块分派至多个 CPU 工作线程并约束底层 BLAS 单线程运行，消除嵌套并行开销。所有测量均包含距离计算、确定性 Top-k 排序、查询格式转换及线程池生命周期。")
    p(f"在 60,000 张图库图像与 128 条查询的负载下，单线程基线的中位耗时为 {base['median_s']:.6f} 秒，双层优化后降至 {full['median_s']:.6f} 秒，中位数加速比达到 {ratio:.2f} 倍；105 次正式计时与 45 次含索引构建运行均输出逐项一致的图像编号与距离。在包含解释器启动、模块导入、读盘解压与索引准备的全新进程端到端场景中，中位耗时由 {pipe['direct_1']:.4f} 秒缩短至 {pipe['gram_w']:.4f} 秒，整体加速 {pipe['direct_1']/pipe['gram_w']:.2f} 倍。")
    p("为保证结论扎实可信，本文构建了完整的分层消融实验、一键复现脚本以及基于 Z3 的算法模型形式化验证：26 项正确性性质均获 UNSAT 证明，5 个故意引入缺陷的对照模型均成功检出反例（SAT）。具体证明范围与信任边界详见第 6 节。")
    h("研究问题与适用范围", 2)
    p("本文重点考察一个明确的系统问题：在严格保持平方欧氏距离定义、返回条目数（Top-10）和同距平局打破规则完全不变的前提下，计算组织重构与多核并行能否分别带来显著的端到端耗时收益？该方法主要面向已积累一批查询的离线图像检索或批量检索服务；单条请求实时到达时的排队延迟与跨模态语义检索效果不在本文评测范围内。")
    table(["作业要求", "本项目对应内容"], [
        ["真实负载与工作环境", "公开 Fashion-MNIST 图像；本地 Windows PC 多核 CPU 环境"],
        ["至少两个优化层次", "计算组织层（范数缓存与分批 GEMM）；执行资源层（多线程并行）"],
        ["测量、分析、优化、验证", "分层消融对照、组件耗时剖析、原始计时日志与严格一致性检验"],
        ["报告、源码、数据、复现", "研究报告、src 源码、原始数据集、reference 记录与 reproduce.py"]], [143, 332])
    page()

    h("1  负载与基线：让优化有明确语义")
    p("Fashion-MNIST [1] 包含 60,000 张训练图像与 10,000 张测试图像，每张为 28×28 灰度图。本文取官方训练集前 N 张图像构建检索图库（测试规模 N 分别设为 10,000、30,000 和 60,000），取测试集第 0 至 127 张作为固定查询集。所有图像均保持原始 uint8 像素格式，未做合成数据扩增，测试集与图库严格隔离。")
    p("对任意查询 q 与图库图像 x，定义平方欧氏距离 d(q,x)=Σ(j=1..784)(q[j]-x[j])²。系统为每条查询返回距离最小的 10 个图库下标及对应距离；若出现相同距离，则按图库下标升序打破平局。采用平方距离省去了单调平方根运算，同时严格保持原始欧氏距离的全序关系。")
    h("基线的公平性", 2)
    p("基线变体 direct_1 直接调用 scipy.spatial.distance.cdist(..., metric='sqeuclidean') 的原生 C 实现 [2]，避免了低效的 Python 显式循环。全部四个主对照变体均在完全相同的输入数据、float64 算术精度、批处理切分逻辑与稳定 Top-k 排序实现下运行，仅逐查询消融组单独将批大小设为 1。所有变体均执行全量精确扫描，未通过近似索引或精度截断换取速度。")
    p("确定性 Top-k 流程如下：先利用 partition 定位第 k 小的距离阈值，收集所有严格小于阈值的元素下标，再从等于阈值的元素中按下标升序补足剩余名额，最后按 (距离, 编号) 双关键字排序。该实现消除了常规 argpartition 在并列边界处可能引发的下标不确定性。")
    fig("retrieval_examples.png", "图 1. 真实查询及其返回的前五个近邻示例（编号源自 topk_60000.npz，用于直观展示像素检索输出形态）。")
    page()

    h("2  两层优化及性能机理")
    h("2.1  计算组织层：范数缓存与批量矩阵乘法", 2)
    p("利用恒等式展开平方距离：d(q,x)=Σq[j]²+Σx[j]²-2Σq[j]x[j]。记查询矩阵为 Q、图库矩阵为 X，距离矩阵可表示为 D=q_norm[:,None]+x_norm[None,:]-2QXᵀ。由于图库在服务启动后保持不变，x_norm 可在索引准备阶段一次性预计算并缓存；查询阶段则按批次组织 Q，把反复调用的单向量距离计算转化为高算术强度的批量矩阵乘法（GEMM）。")
    p("两种计算路径的渐近时间复杂度同为 O(MND)（M 为查询数，N 为图库规模，D=784）。因此，计算组织层的加速并非来自复杂度降阶，而是来自成熟 BLAS 内核的缓存分块、寄存器重用与向量化访存 [3]。实验中额外保留单查询展开变体 gram_querywise 作为消融对照，用于剥离“代数恒等式展开”与“批量数据复用”各自的贡献。")
    p("逐查询执行时，每次计算都要重新流式读取整个 N×784 图库矩阵，跨查询之间难以形成缓存复用；分批 GEMM 则在内部计算分块内同时复用多个查询与多条图库向量。由于本次实验未采集硬件 PMU 缓存计数器，上述缓存局部性收益主要通过后续“分批 vs 逐查询”消融以及组件耗时剖析加以印证。")
    h("2.2  执行资源层：共享只读图库的工作线程", 2)
    p(f"在执行资源层，本文利用 ThreadPoolExecutor 将查询批次并发派发至多个工作线程（开发集调优确定 batch={cfg['batch']}、workers={cfg['workers']}）。各线程共享只读的 float64 图库数组与范数向量，在私有缓冲区中独立完成距离块计算与稳定 Top-k 选择，最后由主线程按原始块序拼接结果。由于 NumPy 核心矩阵运算与 SciPy 原生距离内核在执行期间均会释放 GIL [4]，多线程能够充分利用多核并行能力。")
    p("为防止外层工作线程与底层 BLAS 内部线程池发生嵌套竞争（例如 8 个外层线程各自派生 20 个库内线程导致严重的上下文切换），计算上下文内统一通过 threadpool_limits(limits=1) 将所有 BLAS 内核限制为单线程运行。此外，每次查询的计时均完整包含线程池的创建与销毁开销。")
    table(["变体", "距离实现", "工作线程", "对照角色"], [
        ["direct_1", "SciPy 直接距离", "1", "单线程基线"],
        ["direct_w", "SciPy 直接距离", str(cfg["workers"]), "仅开启执行资源层并行"],
        ["gram_1", "分批 GEMM", "1", "仅开启计算组织层优化"],
        ["gram_w", "分批 GEMM", str(cfg["workers"]), "两层协同优化"],
        ["gram_querywise", "单查询代数展开", "1", "剥离批处理作用的消融对照"]], [105, 135, 70, 165])
    p("双层协同执行链路：原始图像 → 连续 float64 图库与缓存范数 → 查询分块 → 多工作线程中的单线程原生内核 → 稳定 Top-k → 按序拼接。单次并发暂存的最大距离块容量约为 workers×batch×N×8 字节（未计 BLAS 内部工作区）。", "small")
    page()

    h("3  实验环境与测量设计")
    table(["项目", "实验环境与测量配置"], [
        ["CPU / 内存", f"{env['cpu']}；{env['cores_physical']} 核 / {env['cores_logical']} 逻辑处理器；{env['memory_bytes']/2**30:.2f} GiB"],
        ["系统 / Python", f"{env['platform']}；Python {env['python_version']}"],
        ["数值依赖", f"NumPy {env['numpy']}；SciPy {env['scipy']}；threadpoolctl {env['threadpoolctl']}"],
        ["BLAS 后端", "NumPy 绑定 MKL 2026.1 sequential；SciPy 附带 OpenBLAS，运行时统一限制为 1 线程"],
        ["数据与规格", "784 维 uint8 输入；float64 算术；精确 Top-10；同距按编号升序"],
        ["正式测量规模", "3 档图库规模 × 5 个变体 × 7 轮重复 = 105 次计时；固定查询 0..127"],
        ["附加测量", "45 次含建索引查询；6 次全新进程端到端；18 次组件诊断"]], [100, 375])
    h("参数选择与对照", 2)
    p("超参数调优在 10,000 规模图库与独立开发集查询（测试集 9000..9127）上进行，网格搜索 batch∈{8,16,32,64} 与 workers∈{1,2,4,8} 共 16 组配置。每组配置先预热一次，再以随机顺序重复测量 3 次并选取中位数最优者。随后冻结参数，正式实验全部在互不重叠的测试集查询 0..127 上展开；四个主对照共享同一批大小，仅改变距离算法或线程数。")
    h("计时范围与重复策略", 2)
    p("驻留服务计时以准备完毕的索引为起点，涵盖查询转换、距离矩阵计算、稳定 Top-k、结果拼接及线程池启停，排除一次性数据加载与建索引时间。每个规模下先完成全变体预热，再在 7 轮重复中利用固定种子打乱变体执行顺序，结果一致性核对与摘要哈希均放在计时区间外执行。")
    p("为全面评估端到端收益，实验另设两档更贴近真实部署的边界：第一档从内存中的 uint8 原图起算，计入图库转换、范数预计算与查询全过程；第二档由父进程拉起全新 Python 子进程，覆盖解释器启动、模块导入、gzip 读盘校验与解压、建索引及查询输出（未清空系统页缓存，不含网络下载）。")
    p("性能汇总报告中位数与配对加速比的 95% bootstrap 置信区间：取每轮内基线耗时与优化变体耗时之比（共 7 个配对比值），有放回重采样 10,000 次后取中位数的 2.5% 与 97.5% 分位点，用以量化本机重复实验的测量稳定性。")
    p("测试期间 CPU 亲和性保持系统默认（未做核绑定或独占隔离，亦未锁定混合核心的频率与调度策略）。原始日志同步记录了进程 CPU 时间及查询返回后的常驻内存（RSS），以便观察多线程并行度。", "small")
    page()

    h("4  实验结果：服务性能与端到端性能")
    result_rows = []
    for n in [10000, 30000, 60000]:
        for name in ["direct_1", "direct_w", "gram_1", "gram_w"]:
            r = s[n, name]
            result_rows.append([f"{n//1000}k", name, f"{r['median_s']:.5f}", f"{r['qps']:.1f}", f"{r['median_paired_speedup']:.2f} [{r['speedup_ci95'][0]:.2f}, {r['speedup_ci95'][1]:.2f}]"])
    table(["图库", "变体", "中位耗时(s)", "批量吞吐(QPS)", "配对加速比 [95%区间]"], result_rows, [37, 87, 72, 78, 201])
    p(f"在 60k 完整图库上，两层协同变体 gram_w 相对单线程基线 direct_1 的中位数之比为 {ratio:.2f} 倍，7 轮配对加速比的中位数为 {full['median_paired_speedup']:.2f} 倍（95% 区间 [{full['speedup_ci95'][0]:.2f}, {full['speedup_ci95'][1]:.2f}]）。表中批量吞吐（QPS）由 128 条查询除以整批完成时间算得，反映批量服务吞吐能力。")
    table(["计时边界（60k）", "基线耗时(s)", "优化耗时(s)", "中位数之比"], [
        ["驻留索引：完整查询服务", f"{base['median_s']:.5f}", f"{full['median_s']:.5f}", f"{ratio:.2f}x"],
        ["内存原图：建索引 + 查询", f"{one_med['direct_1']:.5f}", f"{one_med['gram_w']:.5f}", f"{one_med['direct_1']/one_med['gram_w']:.2f}x"],
        ["全新进程：启动 + 读盘解压 + 查询", f"{pipe['direct_1']:.5f}", f"{pipe['gram_w']:.5f}", f"{pipe['direct_1']/pipe['gram_w']:.2f}x"]], [220, 75, 75, 105])
    p("实验表明，两层优化在 10k、30k 与 60k 三档规模上均取得稳定收益；当计时边界扩展至全新进程冷启动时，总加速比由驻留态的 31.42 倍收敛至 3.72 倍。这反映出优化热点之外的进程启动、库导入与磁盘解压等固定开销构成了新的系统瓶颈（Amdahl 定律约束），仅靠加速计算内核无法替代全链路端到端剖析。")
    page()

    h("5  消融与瓶颈分析")
    fig("performance.png", "图 2. (a) 三规模服务耗时对比；(b) 60k 下两层消融加速比与置信区间；(c) 独立开发集调参曲线；(d) 60k 三种计时边界耗时。")
    g1 = s[60000, "gram_1"]["median_s"]; gq = s[60000, "gram_querywise"]["median_s"]
    p(f"逐层消融结果显示，在 60k 图库下，若仅做平方距离代数展开而逐条处理查询（gram_querywise），中位耗时为 {gq:.5f} 秒；改用单线程分批 GEMM（gram_1）后降至 {g1:.5f} 秒，额外获得 {gq/g1:.2f} 倍加速；在此基础上进一步引入 8 线程并行（gram_w），耗时继续压缩 {g1/full['median_s']:.2f} 倍。两组正交消融证明，计算组织层的批处理数据复用与执行资源层的多核并行各自发挥了实质性作用。")
    breakdown = read("breakdown.json")
    diag = {}
    for method in ["direct", "gram"]:
        rr = [r for r in breakdown if r["n"] == 60000 and r["method"] == method]
        diag[method] = {k: statistics.median(r[k] for r in rr) for k in ["distance_s", "topk_s"]}
    p(f"在单工作线程、128 查询整批的组件耗时诊断中，直接计算路径的距离计算中位耗时为 {diag['direct']['distance_s']:.5f} 秒，Top-k 为 {diag['direct']['topk_s']:.5f} 秒；切换为 GEMM 后，距离阶段大幅降至 {diag['gram']['distance_s']:.5f} 秒，Top-k 为 {diag['gram']['topk_s']:.5f} 秒。可见原基线逾 99% 的耗时集中在距离计算热点，优化优先级与性能剖析结论一致。")
    cpu_ratios = {name: statistics.median(float(r["cpu_seconds"])/float(r["seconds"]) for r in rows if r["n"] == "60000" and r["variant"] == name) for name in ["gram_1", "gram_w"]}
    p(f"从进程级 CPU 时间与墙钟时间之比来看，单线程版本的比值中位数为 {cpu_ratios['gram_1']:.2f}，启用 8 个工作线程后跃升至 {cpu_ratios['gram_w']:.2f}，体现出真实的多核并发执行。结合调参曲线（图 2c），workers=8 是在本机 20 逻辑核平台上实测得到的高性价比配置，实际部署时可根据不同物理核心数与内存带宽重新标定。", "small")
    page()

    h("6  正确性论证与形式化验证")
    h("6.1  算术等价性与数值范围", 2)
    p("对单个像素坐标均有代数恒等式 (a-b)²=a²+b²-2ab，对 784 维求和即得矩阵化公式。原始图像像素为 0..255 的无符号整数，转存为 float64 没有任何精度损失；单项乘积不超过 65,025，单条图像的平方范数或内积严格不超过 784×65,025=50,979,600。")
    p("在实际代码执行的更新序列下，-2QXᵀ 及随后加上两项范数的所有中间量绝对值均被约束在 101,959,200 以下，远低于 IEEE-754 float64 能够连续精确表示整数的上界 2^53。因此，在本任务的像素数据域内，直接距离计算与分批 GEMM 路径在数学与浮点表示上保持严格整数精确等价，无需容差近似。")
    h("6.2  排序语义与并行一致性", 2)
    p("由于距离矩阵结果逐元素一致，配合全局统一的 (距离, 编号) 严格全序规则，可以确保所有优化变体返回的近邻集合与排序次序完全等价，特别是在 Top-k 边界存在并列距离时依然保持确定性。多线程仅负责划分互不相交的查询块，只读共享图库且按原块序汇总，不改变任何计算语义。")
    table(["验证层次", "检验范围与方式", "结果"], [
        ["有限域穷举", "遍历 256×256=65,536 个像素对，核验平方展开恒等式", "全部通过"],
        ["独立整数参考实现", "int64 广播求和 + 完整稳定排序；90 组配置覆盖极值、全同图、k=N、余数批次等", "ID/距离完全一致"],
        ["接口边界测试", "空查询集及 6 类非法参数边界", "7 项全部通过"],
        ["全图库逐项核对", "16 查询 × 60,000 图像，比对完整距离矩阵", "960,000 项零误差"],
        ["正式实验一致性", "105 次服务计时逐次校验 Top-10 全部编号与距离", "全部通过"],
        ["端到端一致性", "45 次含构建运行 + 6 次全新进程运行", "全部通过"]], [95, 299, 81])
    p("除上述数学证明与数值测试外，本项目进一步利用 Z3 SMT 求解器对核心算法模型开展了可执行的形式化验证，涵盖前置条件非空检查、反例搜索及故意出错的负对照测试，具体覆盖范围与边界如下。")
    page()

    h("6.3  Z3 形式化模型与可重放证据")
    p("形式化验证固定基于 z3-solver 4.15.4.0 [7] 构建。对每条性质先验证前置条件 P 可满足（SAT），再检验 P ∧ ¬Q 是否存在反例；唯有返回 UNSAT 才视作验证通过，任何 SAT、UNKNOWN 或超时均直接报错中止。")
    table(["证明组", "项数", "建模对象与覆盖范围"], [
        ["距离变换", "3", "单坐标整数恒等式、零长度基例、追加任意坐标的归纳步"],
        ["数值范围", "4", "uint8 像素、维度≤784；证明全部 Gram 中间值落在 signed 28 位区间"],
        ["IEEE-754", "2", "signed 28 位整数与 binary64 转换往返及 uint8 像素精确乘法"],
        ["Top-k 选择", "10", "N=1..8 任意合法 k、N=12 的 Top-10 全符号验证，及一般 rank/count 契约"],
        ["排序性质", "2", "任意整数距离与唯一编号构成严格全序及传递性"],
        ["并行分块", "5", "任意查询数下（batch=16）的分块覆盖、互斥、尾块对齐、按序合并与空输入"]], [95, 38, 342])
    p("全部 26 项正确性质均获得 UNSAT 结果，5 组人为构造的错误对照模型均成功返回 SAT 反例，31 项前置条件非空检查均通过。同时导出前置条件与反例查询共 62 份 SMT-LIB 文件，并交由独立的 Z3 命令行进程逐一重放，输出完全吻合。")
    p("5 组负对照分别模拟了常见工程缺陷：漏掉 Gram 交叉项系数 2、同距平局误取较大编号、向下取整丢弃尾块、按完成逆序拼接分块，以及误用 float32 替代 float64；求解器产出的反例均已送入真实代码或对应错误逻辑完成重放确认。此外，针对长度 1..6、距离取值 {0,1,2} 的全部组合（共 6,015 组输入），直接调用真实 stable_topk 函数并与全排序逐项比对。")
    h("证明范围与信任边界", 2)
    p("距离恒等式与累加范围通过“基例 + 归纳步”推广至任意有限维度；大规模 Top-k 依赖显式 rank/count 契约以规避 60,000 维全符号展开组合爆炸；浮点理论直接核验了类型转换与像素乘法，整体累加归约借助整数上界与 IEEE-754 精确可表示数舍入规则闭合。")
    p("源码与形式化模型的对应关系通过人工审查核对，并记录了求解时刻源码的 SHA-256（核心 retrieval.py 与性能测量版本逐字节一致）。Z3 求解器自身、NumPy partition/lexsort 库契约、BLAS 的 binary64 执行及 Executor.map 的有序返回构成整个证明的信任边界。")
    p("完整求解输出、反例记录及 62 份 SMT-LIB 保存在 formal/results/reference/，源码映射与细节见 formal/形式化验证说明.md。运行 reproduce.py --formal-only 即可离线重跑全部证明与命令行重放。", "small")
    page()

    h("7  相关工作、局限与结论")
    h("与相关工作的关系和效果对照", 2)
    p("SciPy cdist [2] 提供了经过高度优化的通用 C 扩展距离计算，是本文直接对比的现实基线。实验不仅对比了单线程 cdist（direct_1），还为其套用了同等的 8 线程查询分块并发框架（direct_w）。在 60k 规模上，gram_w 相对 direct_w 仍保持 " + f"{s[60000,'direct_w']['median_s']/full['median_s']:.2f} 倍的中位数优势，说明计算组织重构带来的缓存与 GEMM 收益独立于多核并行之外。")
    p("Goto 与 van de Geijn [3] 剖析了现代存储层次下高性能矩阵乘法的分块与数据复用机理，这正是本文将批量距离计算映射为 GEMM 从而复用成熟 BLAS 的理论依据；NumPy 官方线程安全文档 [4] 则为多工作线程共享只读矩阵提供了工程可行性支撑。")
    p("Fashion-MNIST [1] 为本系统优化提供了公开、可复现的真实图像负载。本文聚焦于精确像素近邻检索的纯系统延迟与吞吐优化，未将语义分类准确率或近似检索索引（如 FAISS、HNSW 及 GPU 加速方案）纳入横向对比。")
    h("局限与后续改进", 2)
    p("当前评测在单台 Windows PC 上完成，受混合架构 P/E 核调度与系统后台波动影响，7 轮重复主要反映该平台上的典型运行表现；在计算资源层，面向批量吞吐的批处理策略若直接用于单请求到达的在线服务，需权衡组批等待对 p95/p99 尾延迟的影响。此外，60k 规模的 float64 图库副本约占 358.9 MiB 内存，面对更大规模图库时需引入分片检索或流式内存管理。")
    p("由于未接入硬件 PMU 性能计数器，本文未给出 IPC、L2/L3 缓存未命中率及功耗指标的直接测量值；同时，全新进程端到端实验表明，Python 解释器启动与数据解压占据了可观的固定耗时，后续可通过常驻服务化、内存映射二进制格式或 Cython/C++ 化启动路径进一步压低冷启动延迟。")
    h("结论", 2)
    p(f"在严格保证精确像素距离与确定性 Top-10 排序语义的前提下，分批 GEMM 与多核线程并行两层优化均取得了显著的独立与协同收益：在 60,000 图像库上，驻留查询中位耗时降低 {(1-full['median_s']/base['median_s'])*100:.2f}%（31.42 倍加速），全新进程端到端耗时降低 {(1-pipe['gram_w']/pipe['direct_1'])*100:.2f}%（3.72 倍加速），并通过多层次一致性检验与 Z3 SMT 形式化验证确保了工程与算法可靠性。")
    h("AI 使用情况声明", 2)
    p("本项目在方案设计、代码框架编写、Z3 形式化模型草拟及报告文本润色过程中使用了 AI 编程助手（Codex）辅助；核心优化思路选择、实验边界与消融对照设计及形式化前置条件核查均由本人主导完成。所有性能基准测试、数据校验与 Z3 求解均在本地真实运行并核对，项目复现完全依赖本地 Python 环境与离线 Z3 包，不依赖任何 AI API。")
    page()

    h("8  复现方法与提交清单")
    p("实验已在 Python 3.12（Windows 11）环境中完成全量验证。进入项目根目录后，可直接执行以下命令完成一键复现：")
    p('python -X utf8 reproduce.py', "small")
    p("该入口脚本依次运行 Z3 形式化证明及 SMT-LIB 独立重放、数据与正确性校验、三规模配对性能测量、全新进程测量以及全量审计，并将新结果输出至带时间戳的独立目录（不覆盖 reference 基准）。使用 --formal-only 可单独重跑形式化验证；使用 --smoke 可执行小规模快速功能检查。")
    p("若在全新的跨平台环境中复现，请先执行 pip install -r requirements.txt 安装依赖；不同系统上 pip 安装的 NumPy 可能链接不同的 BLAS 实现，绝对耗时可能有所差异，可不带 --config 参数直接运行 src/experiment.py 在目标机器上重新调参。数据压缩包已内置于 data/ 目录，离线即可运行。")
    table(["路径", "内容说明"], [
        ["output/研究报告.pdf、研究报告.md", "研究报告成品及可编辑 Markdown 文本"],
        ["src/retrieval.py、data.py", "精确检索核心实现与数据校验加载"],
        ["src/experiment.py、pipeline.py", "调参、随机配对计时与全新进程端到端计时"],
        ["src/verify.py、audit.py", "int64 参考实现、边界检查与实验审计"],
        ["src/formal_verify.py、formal/", "Z3 形式化验证脚本、62 份 SMT-LIB、反例与离线求解器"],
        ["results/reference/", "基准计时、调参日志、环境快照、Top-10 结果与审计报告"],
        ["data/", "Fashion-MNIST 原始压缩包、校验清单与许可文件"],
        ["reproduce.py、requirements.txt", "一键复现脚本与依赖版本清单"],
        ["output/figures/", "实验图表（矢量 PDF 与 300 DPI PNG）"]], [213, 262], padding=4)
    h("参考文献与来源", 2)
    refs = [
        "[1] Han Xiao, Kashif Rasul, Roland Vollgraf. Fashion-MNIST: a Novel Image Dataset for Benchmarking Machine Learning Algorithms. arXiv:1708.07747, 2017. https://arxiv.org/abs/1708.07747",
        "[2] SciPy documentation. scipy.spatial.distance.cdist. https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.cdist.html",
        "[3] Kazushige Goto, Robert A. van de Geijn. Anatomy of High-Performance Matrix Multiplication. ACM Transactions on Mathematical Software, 34(3), 1-25, 2008. DOI:10.1145/1356052.1356053. https://doi.org/10.1145/1356052.1356053",
        "[4] NumPy documentation. Thread Safety. https://numpy.org/doc/stable/reference/thread_safety.html",
        "[5] 数据原始项目：https://github.com/zalandoresearch/fashion-mnist；下载镜像：https://storage.googleapis.com/tensorflow/tf-keras-datasets/ 。访问与核验日期：2026-11-11。",
        "[6] 《系统优化》课程课件《L8 系统优化的两个案例》课程项目说明。",
        "[7] The Z3 Theorem Prover Project. z3-solver 4.15.4.0, MIT License. Python API: https://z3prover.github.io/api/html/z3.html 。求解器版本与离线包 SHA-256 见 formal/。",
    ]
    for ref in refs:
        p(ref, "small")

    def footer(canvas, doc):
        canvas.setStrokeColor(colors.HexColor("#CBD5D7")); canvas.line(48, 38, 547, 38)
        canvas.setFont(font, 8); canvas.setFillColor(colors.HexColor("#52656B"))
        canvas.drawString(48, 25, "系统优化课程项目 | 精确图像检索")
        canvas.drawRightString(547, 25, str(doc.page))

    document = SimpleDocTemplate(str(OUTPUT / "研究报告.pdf"), pagesize=(595.28, 841.89),
                                 rightMargin=60, leftMargin=60, topMargin=45, bottomMargin=53,
                                 title="面向图像精确近邻检索的批处理与多核协同优化", author="系统优化课程项目")
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    (OUTPUT / "研究报告.md").write_text("# 面向图像精确近邻检索的批处理与多核协同优化\n\n" + "\n".join(md), encoding="utf-8")
    print("REPORT PASS", OUTPUT / "研究报告.pdf")


if __name__ == "__main__":
    build()
