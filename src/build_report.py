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
    p(f"本项目以真实服饰图像数据集 Fashion-MNIST 为负载，在个人 PC 上实现像素空间的精确 Top-10 近邻检索。基线采用 SciPy 原生距离计算；第一层将逐对距离计算重写为分批矩阵乘法，复用图库数据；第二层将查询块分派到多个 CPU 工作线程。完整检索包含距离计算、确定性 Top-k、查询转换以及线程池的创建和回收。")
    p(f"在 60,000 张图库图像和 128 个查询上，单线程基线中位耗时为 {base['median_s']:.6f} 秒，组合优化为 {full['median_s']:.6f} 秒，两者中位数之比为 {ratio:.2f} 倍。105 次正式计时与 45 次含索引构建的运行均得到完全相同的图像编号和距离。另测 6 次全新进程，从启动到输出的中位耗时由 {pipe['direct_1']:.4f} 秒降至 {pipe['gram_w']:.4f} 秒，加速 {pipe['direct_1']/pipe['gram_w']:.2f} 倍。")
    p("本项目提供分层对照、原始测量、一键复现及 Z3 算法模型验证：26 项性质检查无反例，5 个错误版本产生反例。证明边界见第 6 节。本项目不把成熟的矩阵乘法技巧宣称为新算法，也不以近似检索替代精确检索。")
    h("研究问题与适用范围", 2)
    p("研究问题：在不改变距离定义、返回条数和同距排序规则的前提下，计算组织方式与多核并行能否分别缩短完整查询耗时？适用场景是已经积累一批查询的离线图像检索或批量服务。本实验不测单用户在线到达时的排队延迟，也不声称原始像素 L2 是最好的语义相似度。")
    table(["作业要求", "本项目对应内容"], [
        ["真实负载与工作环境", "公开真实图像；本地 Windows PC 的 CPU 检索"],
        ["至少两个优化层次", "应用/计算组织层的批处理；执行资源层的多核并行"],
        ["测量、分析、优化、验证", "分层对照、组件计时、原始 CSV、严格一致性检查"],
        ["报告、源码、数据、复现", "本报告、src、data、results 与 reproduce.py"]], [143, 332])
    page()

    h("1  负载与基线：让优化有明确语义")
    p("Fashion-MNIST [1] 含 60,000 张训练图像和 10,000 张测试图像，每张为 28×28 灰度图。本项目把官方训练集的前 N 张作为图库，把官方测试集第 0 至 127 张作为固定查询，N 分别为 10,000、30,000 和 60,000。全部图像保持原始 uint8 像素，没有随机合成扩增，没有使用测试图像补充图库。")
    p("对查询 q 和图库图像 x 定义平方欧氏距离 d(q,x)=Σ(j=1..784)(q[j]-x[j])²。每个查询返回十个最小距离及其原始图库编号；相同距离按较小编号优先。选择平方距离可以省去平方根，并保持欧氏距离的完整排序。")
    h("基线的公平性", 2)
    p("direct_1 调用 scipy.spatial.distance.cdist(..., metric='sqeuclidean') 的原生实现 [2]。它不是 Python 双重循环。四个主对照使用相同数据、float64 算术、批次大小和稳定 Top-k 逻辑；逐查询消融单独将批次设为 1。逐次检查所有结果。所有变体仍扫描完整图库，未借助 ANN 索引、量化或精度退让。")
    p("Top-k 先用 partition 求第 k 小的阈值，收集严格小于阈值的编号，再按编号补足阈值处的并列项，最后按 (距离, 编号) 排序。相比直接对 argpartition 输出排序，这一步额外处理了 Top-k 边界上的同距情况。")
    fig("retrieval_examples.png", "图 1. 真实查询及返回的前五个近邻。编号来自保存的 topk_60000.npz；此图只说明负载和输出形态，不作为语义准确率评估。")
    page()

    h("2  两层优化及性能机理")
    h("2.1  计算组织层：范数缓存与批量矩阵乘法", 2)
    p("将平方距离展开：d(q,x)=Σq[j]²+Σx[j]²-2Σq[j]x[j]。对查询矩阵 Q 和图库矩阵 X，可写为 D=q_norm[:,None]+x_norm[None,:]-2QXᵀ。图库范数在索引准备时计算一次。每批查询共同调用 GEMM，避免反复执行单查询 GEMV。")
    p("两种方法的渐近复杂度都为 O(MND)，其中 M 是查询数、N 是图库规模、D=784。预期收益来自成熟 BLAS 的分块、向量计算与数据复用 [3]，并非降低渐近复杂度。单查询代数形式 gram_querywise 被保留为消融，用来区分“仅展开公式”和“真正批处理”的效果。")
    p("单个查询逐次扫过 N×784 的图库，下一查询又读取同一批数据。批量 GEMM 可以在内部缓存分块上复用多个查询与图库元素。本实验没有采集硬件 PMU 缓存事件，所以只把缓存复用作为机理解释；直接证据是分批/逐查询消融及组件计时，不声称测到了具体的缓存命中率提升。")
    h("2.2  执行资源层：共享只读图库的工作线程", 2)
    p(f"使用 ThreadPoolExecutor 同时处理多个查询块。调参选择 batch={cfg['batch']}、workers={cfg['workers']}；各工作线程共享只读图库数组，并独立生成距离块和 Top-k 输出。NumPy 的许多原生运算会释放 GIL [4]。按输入顺序收集结果，输出顺序不受完成先后影响。")
    p("所有 BLAS 库都通过 threadpool_limits(limits=1) 控制为单线程，避免“8 个外层线程×20 个库内线程”的嵌套过量并行。当前 NumPy 的 MKL 本身为 sequential 版本，因此外层并行具有清楚的控制边界。线程池创建与回收计入每次查询时间。")
    table(["变体", "距离实现", "工作线程", "作用"], [
        ["direct_1", "SciPy 直接距离", "1", "基线"],
        ["direct_w", "SciPy 直接距离", str(cfg["workers"]), "仅多核"],
        ["gram_1", "分批 GEMM", "1", "仅计算组织优化"],
        ["gram_w", "分批 GEMM", str(cfg["workers"]), "两层组合"],
        ["gram_querywise", "单查询代数计算", "1", "去掉批处理的消融"]], [105, 135, 70, 165])
    p("两层的执行路径：原始图像 → 连续 float64 图库/范数 → 查询分块 → 多工作线程中的单线程原生内核 → 稳定 Top-k → 按查询编号合并。最大距离块约为 workers×batch×N×8 字节；这是数组容量估算，未计 BLAS 内部工作区。", "small")
    page()

    h("3  实验环境与测量设计")
    table(["项目", "实测配置"], [
        ["CPU / 内存", f"{env['cpu']}；{env['cores_physical']} 核 / {env['cores_logical']} 逻辑处理器；{env['memory_bytes']/2**30:.2f} GiB"],
        ["系统 / Python", f"{env['platform']}；Python {env['python_version']}"],
        ["数值依赖", f"NumPy {env['numpy']}；SciPy {env['scipy']}；threadpoolctl {env['threadpoolctl']}"],
        ["BLAS", "NumPy: MKL 2026.1 sequential；SciPy 附带 OpenBLAS，测量时统一限制到 1 线程"],
        ["数据与结果", "784 维 uint8 输入；float64 运算；Top-10；同距按编号升序"],
        ["正式测量", "3 个图库规模×5 个变体×7 次=105 条；固定查询 0..127"],
        ["附加测量", "45 次建索引+查询；6 次全新进程；18 次组件诊断"]], [100, 375])
    h("参数选择与对照", 2)
    p("在 10,000 张图库图像、测试集查询 9000..9127 上，搜索 batch∈{8,16,32,64} 与 workers∈{1,2,4,8} 的 16 个组合，每组预热一次并随机顺序重复三次，选择中位数最小者。随后冻结配置，正式测量使用不重叠的查询 0..127。所有四个主对照使用相同 batch，单独改变计算方式或线程数。")
    h("计时范围与重复策略", 2)
    p("正式服务计时以驻留索引为起点，包含查询转换、全部距离计算、稳定 Top-k、结果拼接和线程池生命周期，排除一次性数据下载及索引构建。每个规模先为所有变体预热一遍，再在每轮中用固定种子打乱五个变体的顺序。返回结果的逐项比对和哈希发生在计时区间外。")
    p("另设两种更宽的边界：第一种从内存中的 uint8 图像开始，包含图库转换、范数计算和完整查询；第二种由父进程计时一个全新的 Python 子进程，包含解释器启动、导入、压缩文件读取、校验、解压、索引准备和查询。后者不包含网络下载，也没有清空操作系统文件缓存，不能称为冷磁盘实验。")
    p("报告中位数、原始范围和配对加速比的 95% bootstrap 区间。每轮基线耗时除以该轮变体耗时得到七个配对比值；对比值有放回重采样 10,000 次，再取中位数的 2.5%/97.5% 分位点。该区间描述本机本次运行的不确定性，不代表跨机器总体保证。")
    p("CPU 亲和性保持默认的全部 20 核；没有独占机器，也没有固定频率或 P/E 核放置。原始 CSV 额外记录进程 CPU 时间和返回后的 RSS。RSS 包含进程驻留对象，不能当作某个内核的峰值内存。", "small")
    page()

    h("4  实验结果：服务性能与端到端性能")
    result_rows = []
    for n in [10000, 30000, 60000]:
        for name in ["direct_1", "direct_w", "gram_1", "gram_w"]:
            r = s[n, name]
            result_rows.append([f"{n//1000}k", name, f"{r['median_s']:.5f}", f"{r['qps']:.1f}", f"{r['median_paired_speedup']:.2f} [{r['speedup_ci95'][0]:.2f}, {r['speedup_ci95'][1]:.2f}]"])
    table(["图库", "变体", "中位秒", "查询/秒", "配对倍数 [95%区间]"], result_rows, [37, 87, 72, 78, 201])
    p(f"60k 的两层组合：中位数之比 {ratio:.2f} 倍；七轮配对比值的中位数 {full['median_paired_speedup']:.2f} 倍，95% 区间 [{full['speedup_ci95'][0]:.2f}, {full['speedup_ci95'][1]:.2f}]。这两种汇总方式不同，数值略有差异；正文和图表均明确标注。QPS 由 128/批次完成时间计算，是批量吞吐，不能等同于单条在线请求延迟。")
    table(["计时边界（60k）", "基线/秒", "优化/秒", "中位数之比"], [
        ["已准备索引的完整查询", f"{base['median_s']:.5f}", f"{full['median_s']:.5f}", f"{ratio:.2f}x"],
        ["内存原图→构建→查询", f"{one_med['direct_1']:.5f}", f"{one_med['gram_w']:.5f}", f"{one_med['direct_1']/one_med['gram_w']:.2f}x"],
        ["全新进程→读盘解压→查询", f"{pipe['direct_1']:.5f}", f"{pipe['gram_w']:.5f}", f"{pipe['direct_1']/pipe['gram_w']:.2f}x"]], [220, 75, 75, 105])
    p("主结论：两个优化层次在三个规模的对照中均有收益；包含启动、校验和解压后，总体加速明显小于驻留查询加速。这说明优化热点之外的固定成本限制了应用总收益，不能用距离计算内核的速度代替实际端到端速度。")
    page()

    h("5  消融与瓶颈分析")
    fig("performance.png", "图 2. (a) 三规模服务耗时；(b) 两层消融及配对置信区间；(c) 独立查询上的批次/线程调参；(d) 三种计时边界。全部图形由保存的原始实验结果生成。")
    g1 = s[60000, "gram_1"]["median_s"]; gq = s[60000, "gram_querywise"]["median_s"]
    p(f"仅做代数展开且一次处理一个查询时，60k 的中位耗时为 {gq:.5f} 秒；改成相同单线程下的批处理后为 {g1:.5f} 秒，额外加速 {gq/g1:.2f} 倍。只改变工作线程数，gram_1→gram_w 额外加速 {g1/full['median_s']:.2f} 倍。这两个消融直接支持“批处理”和“多核”各自有效，而不仅仅是最终版本碰巧更快。")
    breakdown = read("breakdown.json")
    diag = {}
    for method in ["direct", "gram"]:
        rr = [r for r in breakdown if r["n"] == 60000 and r["method"] == method]
        diag[method] = {k: statistics.median(r[k] for r in rr) for k in ["distance_s", "topk_s"]}
    p(f"单独的单工作线程、128 查询整批组件诊断中，直接距离耗时中位数 {diag['direct']['distance_s']:.5f} 秒，Top-k 为 {diag['direct']['topk_s']:.5f} 秒；GEMM 距离耗时 {diag['gram']['distance_s']:.5f} 秒，Top-k 为 {diag['gram']['topk_s']:.5f} 秒。原始基线的主要耗时落在距离计算，因此优先优化这一部分有测量依据。组件诊断批次与正式实验不同，不能直接加和成正式版本的耗时。")
    cpu_ratios = {name: statistics.median(float(r["cpu_seconds"])/float(r["seconds"]) for r in rows if r["n"] == "60000" and r["variant"] == name) for name in ["gram_1", "gram_w"]}
    p(f"进程 CPU 时间/墙钟时间的中位比值从单线程版本的 {cpu_ratios['gram_1']:.2f} 上升到多线程版本的 {cpu_ratios['gram_w']:.2f}，与并行执行相符。该比值受 OS 计时粒度和调度影响，不是精确的活跃核心计数。选择 8 个线程是本次调参结果，不代表线程越多越快，也不代表其他 CPU 的最优值。", "small")
    page()

    h("6  正确性论证与形式化验证")
    h("6.1  算术等价性与数值范围", 2)
    p("对任意一个像素坐标，(a-b)²=a²+b²-2ab；对 784 个坐标求和得到矩阵形式使用的平方距离。这是整数多项式恒等式。图像像素是 0..255 的整数，转换为 float64 无舍入损失。每个乘积不超过 65,025，单个点积或范数不超过 784×65,025=50,979,600。")
    p("-2 点积的绝对值及范数相加的中间量均可保守约束在 101,959,200 以下，远小于 float64 连续精确表示整数的界限 2^53。因此在本任务数据域中，逐项乘加、直接距离和 GEMM 路径都保持整数精确性；无需使用容差或四舍五入来掩盖错误。该论证不直接适用于任意实数嵌入、float32、超大维度或有溢出的输入。")
    h("6.2  排序语义与并行一致性", 2)
    p("各距离精确相同，加上统一的 (距离, 编号) 全序，保证返回集合和顺序一致。并列距离只按编号补足到 k 个，不能任意选择不同的并列项。并行只改变查询块的执行时序，图库只读，每个输出块独立，按输入顺序拼接，因此不改变查询与结果的对应关系。")
    table(["验证层次", "已执行内容", "结果"], [
        ["有限域穷举", "遍历 256×256=65,536 个像素对，核对恒等式", "全部通过"],
        ["独立整数 oracle", "int64 广播求和+完整稳定排序；90 个配置，覆盖极值、全同图、k=N、单元素、余数批次", "ID/距离相同"],
        ["接口边界", "空查询和 6 项非法参数", "7 项通过"],
        ["真实全图库", "16 查询×60,000 图像，逐个核对完整距离矩阵", "960,000 项误差 0"],
        ["正式测量", "105 次服务计时；逐次核对 Top-10 的全部 ID 与距离", "全部通过"],
        ["宽边界运行", "45 次含构建运行+6 个全新进程", "全部通过"]], [90, 304, 81])
    p("以上为数学论证与实际实现检查。在此基础上，本项目新增 Z3 SMT 形式化验证：对明确的算法模型检查前置条件和反例公式，并用错误版本检验反例发现能力。下一页给出范围与结果；这些结论不扩张为对完整 Python/NumPy/BLAS 二进制的证明。")
    page()

    h("6.3  Z3 形式化模型与可重放证据")
    p("固定使用 z3-solver 4.15.4.0 [7]。每项性质先检查前提 P 可满足（SAT），再检查 P 与结论否定同时成立是否可能。正确性质均返回 UNSAT，表示模型范围内不存在反例；SAT、UNKNOWN 或超时均不能被当作证明通过。")
    table(["证明组", "项数", "范围与结论"], [
        ["距离变换", "3", "整数恒等式、零长度基例、追加任意坐标的归纳步骤"],
        ["数值范围", "4", "uint8 像素；维度≤784；所有 Gram 中间整数落在 signed 28 位范围"],
        ["IEEE-754", "2", "binary64 的 signed 28 位整数转换往返及 uint8 像素乘积"],
        ["Top-k 选择", "10", "N=1..8 的任意 k；N=12 的 Top-10；任意 N 下显式 rank/count 契约"],
        ["排序性质", "2", "任意整数距离和唯一编号的严格全序、传递性"],
        ["并行分块", "5", "任意查询数，batch=16：覆盖、互斥、尾块、按序合并、空输入"]], [95, 38, 342])
    p("总计 26 个正确性质均为 UNSAT；另有 5 个故意错误的模型均为 SAT，31 项前提均可满足。每项导出前提和反例查询各一份，共 62 份 SMT-LIB；已逐份交给全新的 Z3 命令行进程重放，结果一致。这是同一求解器的独立执行路径，不是第二求解器或证明证书检查。")
    p("负对照覆盖：丢掉 Gram 系数 2、同距时优先较大编号、舍弃不足一批的尾部、逆序拼接完成的块，以及用 float32 代替 float64。求解器给出的具体反例均通过真实实现或对应错误代码重放。另外对真实 stable_topk 穷举 6,015 组小规模输入，与完整稳定排序逐项比较；这些测试与 SMT 项数分别统计。")
    h("证明范围与信任边界", 2)
    p("距离证明检查基例和归纳步骤，由数学归纳规则推广到任意有限维度。大规模 Top-k 依赖明确的阈值/计数/排名契约；未将 60,000 个元素全部展开求解。浮点理论直接检查了转换和像素乘法，整个归约路径仍依赖数值界与 IEEE-754 的精确可表示结果舍入性质。")
    p("实际代码到模型的对应由人工核对，并保存源码 SHA-256；NumPy 的 partition/lexsort 契约、BLAS binary64 执行、Executor.map 的有序返回仍属于信任边界。分块证明不等于线程调度或无竞争性证明。核心检索源码与原性能实验相同，新增证明不改变已报告的计时。")
    p("证据与运行：formal/results/reference/ 保存求解结果、环境、反例及 SMT-LIB；formal/形式化验证说明.md 逐项解释前提与源码映射。执行 reproduce.py --formal-only 即可离线重跑证明和全部公式。Windows x64 求解器 wheel 随包提供并校验 SHA-256。", "small")
    page()

    h("7  相关工作、局限与结论")
    h("与相关工作的关系和效果对照", 2)
    p("SciPy cdist [2] 提供通用、成熟的直接距离实现，是本实验实际运行的对照。其单线程版本和同样包裹 8 个工作线程的版本均被测量。60k 上，本项目组合优化相对 direct_w 的中位数之比为 " + f"{s[60000,'direct_w']['median_s']/full['median_s']:.2f} 倍，因此收益不只是使用了更多核心。")
    p("Goto 与 van de Geijn [3] 研究高性能矩阵乘法中的多层存储模型和分块设计。本项目复用现有 BLAS，将应用中的距离计算映射为 GEMM；没有重新实现论文内核，也没有把该论文不同机器上的数值当作同机对照。NumPy 的线程安全说明 [4] 支持只读共享数组与原生运算并行的工程选择。")
    p("Fashion-MNIST [1] 是公开真实负载来源。本项目评估精确像素距离检索的系统性能，不评估类别识别准确率。未实测 FAISS、HNSW 或 GPU 检索，因而不声称优于这些系统；近似索引的召回率/延迟权衡也不在本实验比较范围内。")
    h("局限与后续改进", 2)
    p("本次结论来自单台 Windows PC、一次正式实验和固定查询子集。混合核心调度、频率和后台任务没有完全隔离；七次重复只能反映本次波动。以吞吐为导向的批处理会增加在线等待，真实服务需加入到达率和 p95/p99 延迟实验。完整图库的 float64 副本约 358.9 MiB，大规模部署还需要图库分块和内存预算。")
    p("没有 PMU 事件、能耗读数或峰值内存采样，因此不报告 IPC、缓存命中率、能效或精确峰值内存收益。内核之外的 Python 启动、导入、解压与数据校验占据固定成本；本项目已通过全新进程实验量化其对总加速的限制。")
    h("结论", 2)
    p(f"在明确的精确检索语义下，批处理和多核并行分别有效，组合后使 60k 图库的驻留查询中位耗时降低 {(1-full['median_s']/base['median_s'])*100:.2f}%，全新进程的总耗时降低 {(1-pipe['gram_w']/pipe['direct_1'])*100:.2f}%。整个项目形成“定义语义→选择可信基线→测量热点→两层优化→消融分析→正确性核验→复现”的完整链条。")
    h("AI 辅助披露", 2)
    p("代码、实验设计、形式化模型和报告撰写使用 Codex 辅助，测量与 Z3 求解均在本机实际执行。复现运行只依赖本地 Python 数值库与固定版本 Z3，不需要 AI API、账号或付费密钥。提交者应理解并检查实现、模型前提与报告中的适用范围。")
    page()

    h("8  复现方法与提交清单")
    p("本机解释器为 D:\\ecnu\\envs\\tiny\\python.exe。进入项目目录，在 PowerShell 执行下列命令。")
    p('& "D:\\ecnu\\envs\\tiny\\python.exe" -X utf8 .\\reproduce.py', "small")
    p("脚本先执行 SMT 证明及命令行重放，再核对数据与算法，最后运行测量与审计。每次创建新目录，不覆盖 reference。仅运行形式化验证加 --formal-only；快速功能检查加 --smoke，其小规模结果不能用于复述正式性能数值。")
    p("独立环境的准备步骤见 README.md 和 requirements.txt。普通 pip 安装可能链接不同的 BLAS，性能应重新测量；现有 tiny 环境已经实测，未声称对新建空环境完成了相同验证。若本地已包含两个数据压缩包，则复现不访问网络；缺失时由 data.py 下载并验证固定 MD5，另保存 SHA-256。")
    table(["路径", "内容"], [
        ["output/研究报告.pdf、研究报告.md", "最终报告及可编辑文本"],
        ["src/retrieval.py、data.py", "检索实现与数据读取校验"],
        ["src/experiment.py、pipeline.py", "随机配对计时与全新进程计时"],
        ["src/verify.py、audit.py", "独立 oracle、边界测试、原始结果审计"],
        ["src/formal_verify.py、formal/", "形式化模型、62 份 SMT-LIB、反例、离线求解器"],
        ["results/reference/", "原始计时、调参、环境、结果矩阵、摘要与审计"],
        ["data/", "两份原始数据、哈希清单、上游许可"],
        ["reproduce.py、requirements.txt", "一键复现入口和依赖版本"],
        ["output/figures/", "可编辑矢量图与 300 DPI 位图"]], [213, 262], padding=4)
    h("参考文献与来源", 2)
    refs = [
        "[1] Han Xiao, Kashif Rasul, Roland Vollgraf. Fashion-MNIST: a Novel Image Dataset for Benchmarking Machine Learning Algorithms. arXiv:1708.07747, 2017. https://arxiv.org/abs/1708.07747",
        "[2] SciPy documentation. scipy.spatial.distance.cdist. https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.cdist.html",
        "[3] Kazushige Goto, Robert A. van de Geijn. Anatomy of High-Performance Matrix Multiplication. ACM Transactions on Mathematical Software, 34(3), 1-25, 2008. DOI:10.1145/1356052.1356053. https://doi.org/10.1145/1356052.1356053",
        "[4] NumPy documentation. Thread Safety. https://numpy.org/doc/stable/reference/thread_safety.html",
        "[5] 数据原始项目：https://github.com/zalandoresearch/fashion-mnist；下载镜像：https://storage.googleapis.com/tensorflow/tf-keras-datasets/ 。访问与核验日期：2026-11-11。",
        "[6] 课程课件《L8 系统优化的两个案例》最后一页：课程项目要求。报告内容依据本次实际源码与测量记录生成。",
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
