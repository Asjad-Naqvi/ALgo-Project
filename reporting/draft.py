"""Typeset the Day 6 Operation LIFELINE report draft from the recorded evidence."""

import argparse
import csv
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab import rl_config
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle,
)

EVIDENCE = Path("results/day6")
WIDTH = 495
NAVY = colors.HexColor("#142C43")
TEAL = colors.HexColor("#12645C")
MUTED = colors.HexColor("#4C6172")
LINE = colors.HexColor("#D6E1E7")
PALE = colors.HexColor("#F0F5F7")

STYLES = {
    "eyebrow": ParagraphStyle("Eyebrow", fontName="Helvetica-Bold", fontSize=9, leading=12,
                             textColor=TEAL, spaceAfter=8),
    "title": ParagraphStyle("Title", fontName="Helvetica-Bold", fontSize=28, leading=32,
                            textColor=NAVY, spaceAfter=10),
    "cover": ParagraphStyle("Cover", fontName="Helvetica-Bold", fontSize=44, leading=46,
                            textColor=NAVY, spaceAfter=13),
    "subtitle": ParagraphStyle("Subtitle", fontName="Helvetica", fontSize=16, leading=21,
                                textColor=MUTED, spaceAfter=22),
    "section": ParagraphStyle("Section", fontName="Helvetica-Bold", fontSize=12, leading=15,
                               textColor=TEAL, spaceBefore=7, spaceAfter=5),
    "body": ParagraphStyle("Body", fontName="Times-Roman", fontSize=11.4, leading=15.3,
                           textColor=NAVY, spaceAfter=9, allowWidows=0, allowOrphans=0),
    "caption": ParagraphStyle("Caption", fontName="Helvetica", fontSize=8.5, leading=11.5,
                              textColor=MUTED, spaceAfter=8),
    "cell": ParagraphStyle("Cell", fontName="Helvetica", fontSize=8.7, leading=11.1,
                           textColor=NAVY, alignment=TA_LEFT),
    "th": ParagraphStyle("Table header", fontName="Helvetica-Bold", fontSize=8.7, leading=11.2,
                         textColor=colors.white, alignment=TA_LEFT),
    "code": ParagraphStyle("Pseudocode", fontName="Courier", fontSize=9, leading=13,
                           textColor=NAVY, backColor=PALE, borderPadding=8,
                           spaceBefore=4, spaceAfter=12),
}


def p(text, kind="body"):
    return Paragraph(text, STYLES[kind])


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class Evidence:
    def __init__(self, directory, benchmarks):
        self.directory = directory
        self.raw = read_rows(benchmarks)
        self.measurement = {(r["experiment"], int(r["size"]), r["algorithm"]): r for r in self.raw}
        self.fits = {(r["experiment"], r["algorithm"]): r
                     for r in read_rows(directory / "growth_fits.csv")}
        self.projections = read_rows(directory / "dnf_projections.csv")
        self.campaign = read_rows(directory / "campaign.csv")
        self.cases = sorted({r["case_id"] for r in self.campaign})

    def point(self, experiment, size, algorithm):
        return self.measurement[experiment, size, algorithm]

    def runtime(self, experiment, size, algorithm):
        return 1000 * float(self.point(experiment, size, algorithm)["time_s"])

    def outcome(self, experiment, size, algorithm):
        notes = self.point(experiment, size, algorithm)["note"]
        return int(notes.rsplit("checked_result=", 1)[-1])

    def campaign_for(self, case, mode):
        return [r for r in self.campaign if r["case_id"] == case and r["mode"] == mode]


def table(headers, rows, widths):
    content = [[p(escape(str(value)), "th") for value in headers]]
    content.extend([p(escape(str(value)), "cell") for value in row] for row in rows)
    output = Table(content, colWidths=widths, repeatRows=1, hAlign="LEFT")
    output.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, LINE),
    ]))
    return output


def caption(number, name, rule):
    return p(f"<b>{number}.</b> {name} {rule}", "caption")


def figure(data, filename, width=WIDTH):
    path = data.directory / (filename + ".png")
    pixel_width, pixel_height = ImageReader(path).getSize()
    image = Image(path, width=width, height=width * pixel_height / pixel_width)
    image.hAlign = "LEFT"
    return image


def heading(index, title, note=None):
    title_block = p(title, "title")
    title_block.outline = (f"section-{index}", title)
    content = [p(f"{index:02d}  /  TECHNICAL REPORT", "eyebrow"), title_block]
    if note:
        content.append(p(note))
    return content


def cover(data):
    draft = p("Operation LIFELINE", "cover")
    draft.outline = ("draft", "Cover and abstract")
    counts = Counter(r["status"] for r in data.raw)
    return [
        Spacer(1, 35), p("GROUP 1   /   ITERATION 2   /   DAY 6 DRAFT", "eyebrow"), draft,
        p("Algorithmic relief-command engine", "subtitle"),
        table(["Member", "Roll number", "Section"],
              [("Ali Asjad", "23I-2648", "B"), ("Sameer Khan", "23I-2521", "B"),
               ("Saad bin Saed", "23I-6050", "B")], [237, 145, 113]),
        Spacer(1, 32), p("Abstract", "section"),
        p("Operation LIFELINE evaluates algorithm choices for a relief command that must route supplies "
          "through closures, allocate scarce truck capacity and respond to time-sensitive requests. The "
          "engine reads the course master release, applies a seven-day event calendar and records decisions "
          "that can be checked against the original inputs. Its nine modules cover inventory, routing, rescue "
          "windows, alarms, radio logs, cable layout, matrix chains and drum cuts, hard planning problems, "
          "closest sites and checksum multiplication."),
        p(f"The experimental record contains {len(data.raw)} observations across all nine modules, including "
          f"{counts['DNF']} capped comparisons. It combines master-derived measurements with a synthetic "
          "network and inventory pilot. Each series is interpreted within its measurement scope. Exact "
          "references verify small cases, and deliberate faults show that tests can catch a wrong route cost, "
          "an invalid alarm tie and an incorrect matrix split. Campaign comparisons cover five complete "
          "master cases in both modes, including a large case and a trap. The route and cable objectives agree "
          "across modes, while exact loading recovers value that ratio greedy leaves behind in the trap."),
        p("The draft reports timing growth, approximation quality and allocation costs. It identifies the "
          "conditions under which the engine should switch algorithms, including tight memory budgets for "
          "edit scripts and tours beyond the exact solver’s current size limit."),
        Spacer(1, 14), p("Draft generated 29 November 2026", "caption"),
    ]


def data_page():
    return heading(1, "Problem and data", "The engine models response decisions after a disruption. "
                   "Road closures change which sites the truck can reach. On each day the engine applies the "
                   "current road, crate and alarm rules, then solves the resulting decisions from headquarters.") + [
        caption("Table 1", "Source and scope of the timing evidence.", "The original measurement notes remain in results/results.csv."),
        table(["Modules", "Evidence", "Construction"],
              [("A, B, F", "30 synthetic pilot rows", "Seed 1. Capacity 2× crate count and connected graphs with twice as many edges as nodes."),
               ("C, D, E", "55 master prefix rows", "Cases 1-40 (L) and 1-49 (X). Five sizes per family. Four exhaustive cases were capped."),
               ("G, H, I", "131 master-derived rows", "Seed-1 tier samples, matched case prefixes and consecutive pools.")],
              [78, 133, 284]),
        Spacer(1, 13),
        p("The six studies represent Delta Flood, Mountain Earthquake, Coastal Cyclone, Urban Flash Flood, "
          "Landslide Corridor and Outbreak Camp [1]. Release <b>master_release_v1</b> is dated 12 November 2026 "
          "and contains 3,622 accepted cases from 75 groups. The data are distributed as 20 CSV tables. The "
          "recorded SHA-256 checks passed for all 20 tables [2]. Tier S has 1,429 cases, M has 1,461, "
          "L has 440 and X has 292."),
        p("For G/H/I the first four seed-1 picks in each tier were taken at zero-based positions 1, 8, 15 "
          "and 22. The recorded consecutive pool begins at 1-41. The closest-pair run used up to four "
          "consecutive cases and translated each site block by the prescribed 1,000-unit grid shift. "
          "Checksum operands alternate eight-digit crate serials, in crate order, and take equal-length "
          "prefixes. Ration subtotals and induced graphs retain the planted feasibility of the selected "
          "prefix. The safety prefix keeps only clauses whose switches lie inside it."),
        p("Each prefix uses a source case with enough elements for that size. The C/D/E study uses nested prefixes "
          "from two cases and supplies evidence for those input families. The campaign uses five full "
          "master cases. Table 1 records the scope difference between those sources and the A/B/F pilot."),
        p("Section B follows members.txt. The Iteration 1 proposal lists Section A. Course records are "
          "the authority for the final submission label.", "caption"),
    ]


def architecture():
    drawing = Drawing(WIDTH, 123)
    entries = [
        (2, 73, 108, "Master CSVs", "20 checked tables"),
        (129, 73, 109, "Typed cases", "Metadata + rows"),
        (258, 73, 109, "Day state", "Calendar + HQ"),
        (386, 73, 107, "Campaign", "A / B / C / D / F"),
        (129, 9, 109, "Batch inputs", "Sample / pool"),
        (258, 9, 109, "Solvers", "Measured pairs"),
        (386, 9, 107, "Evidence", "CSV / JSON"),
    ]
    for x, y, width, first, second in entries:
        drawing.add(Rect(x, y, width, 35, 4, 4, fillColor=PALE, strokeColor=LINE))
        drawing.add(String(x + 9, y + 21, first, fontName="Helvetica-Bold",
                           fontSize=9.5, fillColor=NAVY))
        drawing.add(String(x + 9, y + 8, second, fontName="Helvetica", fontSize=8,
                           fillColor=MUTED))
    for x1, y1, x2, y2 in ((110, 90, 129, 90), (238, 90, 258, 90), (367, 90, 386, 90),
                            (183, 73, 183, 44), (238, 26, 258, 26), (367, 26, 386, 26),
                            (439, 73, 439, 44)):
        drawing.add(Line(x1, y1, x2, y2, strokeColor=TEAL, strokeWidth=1))
        points = [x2, y2, x2 - 5, y2 + 3, x2 - 5, y2 - 3] if y1 == y2 else [
            x2, y2, x2 - 3, y2 + 5, x2 + 3, y2 + 5]
        drawing.add(Polygon(points, fillColor=TEAL, strokeColor=TEAL))
    return drawing


def architecture_page():
    return heading(2, "Engine and campaign design") + [
        architecture(),
        caption("Figure 1", "Two paths through the shared data loader.", "The coordinator applies daily rules. The experiment runner creates matched inputs for solver comparisons."),
        p("The master loader checks the table shape and identifiers and returns typed, read-only records. "
          "The campaign coordinator constructs a fresh day state from base records. It starts at location 0, "
          "computes route and reachability, then passes the open HQ component to cable planning. "
          "Loading is conditional on a reachable destination and campaign day. Window and alarm decisions "
          "still run when travel is skipped. E and G/H/I use standalone entry points."),
        caption("Table 2", "Calendar rules applied by the current engine.", "Wave indices wrap over the available waves."),
        table(["Day", "Road closures", "Target index", "Changes"],
              [("1", "None", "0", "Normal operation"),
               ("2", "Wave 0", "1", "Travel minutes ×1.5, rounded up. Tools ×2. Add priority-9 alarm."),
               ("3", "Wave 1", "2", "Food value ×2."),
               ("4", "Wave 2", "0", "Double location penalties of at least 2."),
               ("5", "Wave 3", "1", "Medicine value ×3. Add priority-10 alarm."),
               ("6", "All waves", "2", "Flood closures remain in effect."),
               ("7", "All waves", "0", "One-way evacuation. Skip loading.")],
              [45, 100, 54, 296]),
        Spacer(1, 10),
        p("Each directed traversal costs the road minutes plus the destination penalty. "
          "Windows whose ID plus the day is divisible by five are omitted. Alarms rank by descending "
          "priority, ascending arrival tick and ascending ID, with one release per tick."),
        Preformatted("python3 -m src ../dataset 1-47 --mode both", STYLES["code"]),
    ]


def abc_design():
    return heading(3, "Inventory, roads and radio") + [
        caption("Table 3", "Algorithms and worst-case work for A-F.", "Here n is the item or event count, V and E are graph nodes and edges, W is capacity, and m is a second string length."),
        table(["Module / decision", "Primary and baseline", "Work and reconstruction"],
              [("A · Maximize crate value", "Capacity-indexed 0/1 DP. Exact-ratio greedy, with exhaustive small cases.", "DP O(nW). Recover item IDs from decisions. Greedy sorts O(n log n)."),
               ("B · Route and reachability", "Heap Dijkstra and ascending-neighbor BFS. Bellman-Ford for the minimum-cost baseline.", "Dijkstra O((V+E) log V), BFS O(V+E), Bellman-Ford O(VE). Recover the path from predecessors."),
               ("C · Compatible windows", "Earliest-finish greedy for count, weighted-interval DP for value. Exhaustive reference.", "Sort and predecessor search O(n log n). Backtrack the weighted table. Enumeration visits 2^n subsets."),
               ("D · Dispatch alarms", "Binary priority heap. Scan the pending list as baseline.", "Heap O(t+n log n). Scan O(t+n²) at peak overlap. The simulation advances across t ticks."),
               ("E · Search, edit and encode", "KMP and naive search. Full edit DP and Hirschberg. Huffman and fixed 6-bit encoding.", "KMP O(n+m), naive O(nm). Edit O(nm) time. Full DP uses O(nm) space. Row-based Hirschberg reduces workspace. With fixed alphabet, encoding scales with the text length."),
               ("F · Minimum-cost cable", "Kruskal with disjoint sets. Heap Prim.", "Kruskal O(E log E), Prim O(E log V). Return the selected edges on the open HQ component.")],
              [105, 166, 224]),
        Spacer(1, 11), p("Core steps", "section"),
        Preformatted("load:    for crate and capacity, keep max(skip, take); trace IDs\n"
                     "route:   relax open directed edges; run sorted-neighbor BFS\n"
                     "windows: compare skip with value + best compatible prefix\n"
                     "alarms:  enqueue arrivals, pop highest-ranked pending alarm\n"
                     "radio:   reuse prefix matches; trace edits; merge rare symbols\n"
                     "cable:   sort open edges and add edges joining components", STYLES["code"]),
        p("A, B, C, D and F retain their proposed primary and reference choices [3]. E retains KMP, "
          "optimal edit reconstruction and Huffman. The experiments add fixed six-bit encoding as a simple "
          "comparison for Huffman and compare two optimal edit reconstruction strategies."),
    ]


def ghi_design():
    return heading(4, "Chains, hard planning and checksums") + [
        caption("Table 4", "Algorithms and search limits for G-I.", "T is a ration target, k is the cover budget and d is the number of digits per operand."),
        table(["Decision", "Implementation and comparison", "Work / guarantee"],
              [("G · Matrix chain", "Bottom-up split DP and exhaustive bracketings.", "O(n³) time and O(n²) table space. Returns the brackets and exact scalar cost."),
               ("G · Drum cutting", "Bottom-up cut DP, exhaustive small cases and descending exact price ratio.", "O(L²) DP over L lengths. Greedy takes O(L log L) and returns a feasible cut list."),
               ("H · Safety rules", "DPLL with unit propagation. Exhaustive assignments and seeded WalkSAT.", "Exponential worst-case search. WalkSAT has a fixed restart/flip budget and returns a witness when found."),
               ("H · Rations", "Subset-sum DP and exhaustive subsets.", "O(nT) DP with one parent per sum. Descending transitions enforce one use per item."),
               ("H · Round trip", "Held-Karp, exhaustive tours, nearest-neighbor and 2-opt.", "Held-Karp O(n²2^n), exact through 16 sites. Larger tours use a bounded 2-opt search."),
               ("H · Cover edges", "Branch on an uncovered edge after degree and matching reductions. Compare enumeration.", "O(2^k E) search-tree bound. Returns a cover with at most k nodes if feasible."),
               ("I · Closest sites", "Divide-and-conquer with y-ordered strips and brute-force pairs.", "O(n log n) and O(n²). Compare squared Euclidean distances and break ties by site ID."),
               ("I · Decimal product", "Karatsuba with a 32-digit cutoff and schoolbook multiplication.", "O(d^log2(3)) for balanced inputs and O(d²) for schoolbook. Normalize decimal carries at the end.")],
              [99, 187, 209]),
        Spacer(1, 11), p("Core steps", "section"),
        Preformatted("chain / drum:  fill shorter spans first; trace the saved splits\n"
                     "safety / cover: propagate forced choices, then branch on either option\n"
                     "rations / tour: extend reachable sums or sets and save predecessors\n"
                     "closest sites: split by x, recurse, scan the y-ordered strip\n"
                     "product:       form low, high and mixed terms with three products", STYLES["code"]),
        p("These choices follow the proposal [3]. Large-tour comparisons add nearest-neighbor alone "
          "to measure the quality and cost of 2-opt. The exact tour metric is Manhattan distance. "
          "The larger chain series measures the primary DP after the practical enumeration range."),
    ]


def fit_table(data, choices):
    rows = []
    for label, experiment, algorithm in choices:
        row = data.fits[experiment, algorithm]
        estimate = float(row["estimate"])
        interval = f"{float(row['ci_low']):.2f} to {float(row['ci_high']):.2f}"
        kind = "base" if row["fit"] == "base_per_input" else "p"
        rows.append((label, row["points_ok"], f"{kind} {estimate:.2f}", interval,
                     f"{float(row['r_squared_log']):.3f}", f"{float(row['endpoint_error_pct']):+.1f}%"))
    return table(["Series", "Sizes", "Estimate", "95% interval", "Log R²", "Growth error"],
                 rows, [163, 42, 64, 84, 57, 85])


def network_page(data):
    dp = data.runtime("inventory", 256, "knapsack")
    greedy = data.runtime("inventory", 256, "ratio_greedy")
    dijkstra = data.runtime("routing", 512, "dijkstra")
    bellman = data.runtime("routing", 512, "bellman_ford")
    kruskal = data.runtime("cable", 512, "kruskal")
    prim = data.runtime("cable", 512, "prim")
    return heading(5, "Verification and benchmark method") + [
        p("Unit and integration tests cover malformed data, empty or infeasible inputs, valid witnesses, "
          "and small exact references. Tier S claims independently check drum value, tour length and "
          "minimum cover size. Randomized small tests compare closest pairs and hard-planning answers "
          "against exhaustive methods. The Saad branch passed 117 tests before the reporting run."),
        caption("Table 5", "Examples of deliberately introduced faults.", "Each affected check passed after the original implementation was restored."),
        table(["Module", "Temporary defect", "Observed detection"],
              [("B · Route", "Removed destination penalty", "Route invariant returned 2 instead of 6."),
               ("D · Alarm", "Reversed tied alarm IDs", "Randomized dispatch detected 20 failing subcases."),
               ("C · Windows", "Rejected touching windows", "Compatibility test returned one window instead of two."),
               ("E · Radio", "Reset match state after a match", "Overlap test returned [0] instead of [0, 1, 2]."),
               ("G · Chain", "Used the wrong split dimension", "Known optimum changed from 15,125 to 21,375.")],
              [89, 184, 222]),
        Spacer(1, 10),
        p("The timed series use one warm-up and five single-thread measurements per matched input. "
          "Charts show medians, with bars extending half the recorded IQR on either side. Peak allocation "
          "uses a separate Python tracing pass. Dataset loading is outside solver timings. Hardware "
          "and software vary by contributor, so all runtime comparisons in this report are within series."),
        figure(data, "networks"),
        caption("Figure 2", "Inventory, route and cable performance on synthetic seed-1 inputs.", "Both axes are logarithmic."),
        p(f"At 256 crates, exact loading took {dp:.2f} ms versus {greedy:.2f} ms. "
          f"At 512 locations, Dijkstra took {dijkstra:.2f} ms versus {bellman:.2f} ms, and "
          f"Kruskal took {kruskal:.2f} ms versus {prim:.2f} ms. The predicted winners held at these "
          "sizes. Bellman-Ford led at 128 and 256 locations, where early termination can keep relaxation "
          "work low. Prim led at 64 and 128 locations. The endpoint ratios were 17.59×, 1.37× and 1.19×, all within their prediction bands."),
        p("The plotted inventory sizes double capacity with crate count. The resulting near-quadratic "
          "DP time reflects growth in both variables. The graph pilot uses sparse inputs and includes "
          "validation and graph setup in the reported solver time."),
    ]


def operations_page(data):
    heap = data.runtime("alarms", 1024, "heap")
    scan = data.runtime("alarms", 1024, "scan")
    search = data.runtime("matching", 4096, "naive") / data.runtime("matching", 4096, "kmp")
    h_peak = int(data.point("edit", 256, "hirschberg")["mem_bytes"])
    f_peak = int(data.point("edit", 256, "full_dp")["mem_bytes"])
    dnf_guess = float(data.projections[0]["projected_s"]) / 3600
    doubling = data.runtime("scheduling", 256, "weighted") / data.runtime("scheduling", 128, "weighted")
    return heading(6, "Scheduling, alarms and radio") + [
        figure(data, "operations"),
        caption("Figure 3", "C/D/E measurements on master-release prefixes.", "Exhaustive scheduling completed at 16 windows. Its four capped points have no measured runtime. Edit memory uses peak Python allocations."),
        p(f"The heap was {scan / heap:.2f}× faster than the pending scan at 1,024 alarms. At 64 alarms, "
          f"the scan was slightly faster. KMP was {search:.2f}× faster than naive matching at 4,096 characters. "
          "Pattern length also rose across the matching sizes, so text length alone cannot explain the "
          "naive series."),
        p(f"At length 256 per report, Hirschberg peaked at {h_peak:,} bytes versus {f_peak:,} for full edit "
          "DP, while taking about twice as long. Huffman encoded 4,203 payload bits versus 24,576 fixed "
          "bits on the skewed case 1-49 prefix. Codebook storage is outside that comparison. "
          "Fixed-width encoding was faster over the measured range."),
        p("Earliest-finish maximizes count and weighted DP maximizes value. The last weighted-DP "
          f"doubling took {doubling:.2f}× as long, consistent with the sorting-based growth prediction. "
          "The exhaustive reference verified both at 16 windows and was capped above 18. "
          f"A subsets-only projection from its 0.152-second result gives {dnf_guess:.2f} hours at 32 "
          "windows. The separate DNF table records projections for all four sizes and treats them as "
          "extrapolations [4]."),
        fit_table(data, (("Scheduling weighted DP", "scheduling", "weighted"),
                         ("Alarm heap", "alarms", "heap"), ("Alarm scan", "alarms", "scan"),
                         ("KMP", "matching", "kmp"), ("Edit full DP", "edit", "full_dp"))),
        caption("Table 6", "Selected C/D/E growth estimates.", "The next section defines the interval and growth error."),
    ]


def numeric_page(data):
    dist_ratio = (data.runtime("closest_pair", 1024, "brute_closest") /
                  data.runtime("closest_pair", 1024, "closest_pair"))
    mult_ratio = (data.runtime("multiplication", 2048, "schoolbook") /
                  data.runtime("multiplication", 2048, "karatsuba"))
    return heading(7, "Chains, drum cuts and numeric growth") + [
        figure(data, "chains", 452),
        caption("Figure 4", "Matrix-chain and drum results on master prefixes.", "The exact references use smaller sizes. The larger chain series measures DP alone."),
        figure(data, "checksums", 452),
        caption("Figure 5", "Closest-site and checksum comparisons on master-derived inputs.", "Axes use logarithmic scales. Operand length is counted separately for each number."),
        p("The chain DP exponent is about 2.91 over 8 to 128 matrices, close to cubic work. For the "
          "12-matrix case, exhaustive generation evaluated 476,102 recursive splits and DP evaluated "
          "286. On the measured drum sizes, ratio greedy matched the DP revenue. The four-length unit "
          "example with prices 1, 5, 8 and 9 demonstrates a greedy loss."),
        p(f"The closest-pair solver was {dist_ratio:.2f}× faster at 1,024 sites and evaluated 1,116 "
          f"distances versus 523,776. Karatsuba was {mult_ratio:.2f}× faster at 2,048 digits. "
          "The measured exponent of about 1.69 covers the 32-digit cutoff and the Python work of "
          "building partial coefficients. Schoolbook is close to quadratic over the same sizes."),
        p("Each fit uses at least five distinct completed sizes. Linear least squares on log runtime "
          "against log size estimates the power p. Hard-search rows use log runtime against size and "
          "report the exponentiated slope as a per-input growth base. The 95% intervals use Student’s t "
          "with n−2 degrees of freedom. They describe residual fit uncertainty on these inputs. "
          "Growth error equals 100 × (observed endpoint growth divided by the theoretical proxy − 1). "
          "All tables and proxies are in growth_fits.csv [4].", "caption"),
    ]


def hard_page(data):
    nn = data.outcome("tour_heuristic", 128, "nearest_tour")
    opt = data.outcome("tour_heuristic", 128, "two_opt_tour")
    ration_ratio = data.runtime("rations", 19, "subset_sum") / data.runtime("rations", 19, "brute_rations")
    return heading(8, "Hard-planning performance") + [
        figure(data, "planning"),
        caption("Figure 6", "Hard-planning comparisons on master-derived inputs.", "Safety prefixes, ration targets and cover budgets change with the requested size. The exact tour family and the heuristic family use different ranges."),
        p(f"At 19 items, enumeration was {ration_ratio:.2f}× faster than ration DP. It found the "
          "planted subtotal after 909 subsets, while DP checked 17,484 transitions. SAT, ration "
          "and cover measurements are sensitive to search order, constraint density, target and "
          "budget. These factors explain why fitting size alone gives weak forecasts for some "
          "families. WalkSAT returned a witness on all five scaling inputs."),
        p(f"At 128 sites, 2-opt reduced Manhattan tour length from {nn:,} to {opt:,}, "
          f"a {100 * (nn - opt) / nn:.2f}% improvement within the predicted band. Held-Karp matched exhaustive tours through the "
          "measured exact range. Its fitted base summarizes that range, while its theoretical "
          "work also contains a polynomial factor."),
        fit_table(data, (("Chain DP (large)", "chain_scaling", "matrix_chain"),
                         ("Subset DP", "rations", "subset_sum"),
                         ("Held-Karp", "tour_exact", "held_karp"),
                         ("Bounded cover", "sensor_cover", "vertex_cover"),
                         ("Divide-and-conquer pair", "closest_pair", "closest_pair"),
                         ("Karatsuba", "multiplication", "karatsuba"))),
        caption("Table 7", "Selected G/H/I growth estimates.", "A base summarizes the measured range, including factorial or parameter-dependent effects that the simple fit cannot model."),
    ]


def campaign_page(data):
    cases = []
    for case in data.cases:
        primary, baseline = (data.campaign_for(case, mode) for mode in ("primary", "baseline"))
        skipped = ", ".join(row["day"] for row in primary if row["status"] != "completed") or "None"
        totals = [sum(int(row["load_value"]) for row in mode) for mode in (primary, baseline)]
        exact = sum(row["window_reference"] == "OK" for row in primary)
        cases.append((case, primary[0]["tier"], skipped, f"{totals[0]:,}", f"{totals[1]:,}", f"{exact}/7"))
    primary, baseline = (data.campaign_for("1-47", mode) for mode in ("primary", "baseline"))
    days = [(p["day"], p["target"], p["closed_roads"], p["route_cost"], p["cable_cost"],
             f"{p['load_value']} / {b['load_value']}", p["window_count"], p["alarm_count"])
            for p, b in zip(primary, baseline)]
    example = primary[4]
    return heading(9, "Campaign outcomes") + [
        p("The current campaign was rerun on five complete master cases. Every day began at HQ. "
          "The modes agreed on reachability, route cost, minimum cable cost and alarm release order "
          "in all 35 paired days. The checker recomputed directed route totals, verified cable "
          "connectivity, checked truck capacity, verified window compatibility and reconciled each "
          "alarm with its release tick."),
        caption("Table 8", "Five full master cases in both modes.", "The exhaustive scheduling column counts days with a completed small reference."),
        table(["Case", "Tier", "Skipped days", "Exact load total", "Greedy load total", "Window ref."],
              cases, [66, 38, 83, 109, 109, 90]),
        Spacer(1, 7),
        caption("Table 9", "Daily outcomes for trap case 1-47.", "The route and cable costs are shared. Load is shown as exact / greedy value."),
        table(["Day", "Target", "Closed", "Route", "Cable", "Load value", "Windows", "Alarms"], days,
              [39, 56, 57, 55, 62, 87, 69, 70]),
        Spacer(1, 8),
        p("Trap 1-47 exposes the load trade-off. On Day 1 the exact selection was worth 100, while "
          "ratio greedy returned 20. The medicine multiplier on Day 5 raised the gap to 300 versus 40. "
          "The exact loader still depends on capacity-indexed workspace. Day 6 was unreachable in "
          "cases 1-01 and 1-41. Day 7 carried no load in either mode."),
        caption("Figure 7", "Selected output fields for case 1-47, Day 5, primary mode.", "The campaign exporter records the same fields for all 70 mode-days."),
        Preformatted(f'{{"case_id":"1-47","day":5,"mode":"primary","origin":{example["origin"]},\n'
                     f' "target":{example["target"]},"status":"{example["status"]}","route_cost":{example["route_cost"]},\n'
                     f' "load_value":{example["load_value"]},"window_count":{example["window_count"]}}}',
                     STYLES["code"]),
        p("The older team campaign export used a rolling origin. This draft uses the fresh HQ-start "
          "export in campaign.csv. The live baseline shares both scheduling algorithms with primary "
          "mode. The exporter adds an independent exhaustive comparison up to 18 available windows."),
    ]


def close_page():
    return heading(10, "Recommendations and handoff") + [
        caption("Table 10", "Proposed defaults and monitoring signals.", "The choices reflect the evidence and limits of the timing and campaign runs."),
        table(["Module", "Default", "When to revisit it"],
              [("A", "Exact loader at current capacities", "Track nW, allocation and dispatch latency. Benchmark a fallback if capacity grows."),
               ("B / F", "Dijkstra + BFS and Kruskal", "Track open-edge density, route latency and cable cost parity."),
               ("C / D", "Objective-specific scheduling and a heap", "Track window objective, backlog size and high-priority release delays."),
               ("E", "KMP, full edit DP and skew-aware Huffman", "Move to Hirschberg under a memory constraint. Include codebook cost in the encoding decision."),
               ("G", "Exact chain and drum DP", "Track matrix count and drum length. Validate revenue before allowing a ratio heuristic."),
               ("H", "DPLL, subset DP, bounded cover and size-based tours", "Track solver budget, ration target, cover k and approximation gap on matched small tours."),
               ("I", "Divide-and-conquer closest pair and cutoff-aware Karatsuba", "Track site count and digit length. Recheck the multiplication crossover when runtimes or inputs change.")],
              [58, 189, 248]),
        Spacer(1, 8),
        p("The highest-priority failure is stale closure data, which can invalidate a route. Next is a "
          "large alarm backlog that delays urgent releases. Third is time or memory exhaustion in an "
          "exact optimizer. A checked route, a release-latency metric and limits on DP state size address "
          "the three risks directly."),
        p("The synthetic A/B/F pilot still needs an official timing series for a full master-based "
          "comparison. C/D/E uses two master prefixes, and most G/H/I size points derive from one "
          "selected input. Further independent cases would test fit stability and the observed "
          "crossovers. The team’s final review can verify the draft against an integrated checkout."),
        caption("Table 11", "Iteration 2 work division recorded in team sources.", "The report draft assembles the evidence available on the Day 6 branch."),
        table(["Member", "Implementation and verification", "Evidence used in the draft"],
              [("Ali Asjad", "A/B/F, shared loader and CLI", "Development timing pilot and network recommendations"),
               ("Sameer Khan", "C/D/E, campaign rules and fault tests", "Master prefix timings, radio and scheduling findings"),
               ("Saad bin Saed", "G/H/I, benchmark runner and consolidation", "Master measurements, growth analysis, campaign export and draft assembly")],
              [102, 188, 205]),
        Spacer(1, 8),
        p("References", "section"),
        p("[1] Course staff, <i>Operation LIFELINE Project Statement</i>, Iteration 2, §§4, 7–8. "
          "[2] Course staff, <i>master_release_v1</i>, README and published SHA-256 manifest, 12 November 2026. "
          "[3] Group 1, <i>Algorithm Selection Proposal</i>, Iteration 1. "
          "[4] Group 1, raw timings, predictions, growth fits and campaign evidence, repository working files.", "caption"),
    ]


def on_page(canvas, document):
    width, height = A4
    canvas.setFillColor(TEAL)
    canvas.rect(44, height - 43, 36, 3, fill=1, stroke=0)
    canvas.setStrokeColor(LINE)
    canvas.line(44, 44, width - 44, 44)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(44, 31, "OPERATION LIFELINE   /   GROUP 1   /   DAY 6 DRAFT")
    canvas.drawRightString(width - 44, 31, f"{document.page:02d}")


class Draft(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if hasattr(flowable, "outline"):
            key, title = flowable.outline
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, level=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    parser.add_argument("--benchmarks", type=Path, default=Path("results/results.csv"))
    parser.add_argument("--output", type=Path, default=Path("report_draft.pdf"))
    args = parser.parse_args()
    data = Evidence(args.evidence, args.benchmarks)
    pages = (cover(data), data_page(), architecture_page(), abc_design(), ghi_design(),
             network_page(data), operations_page(data), numeric_page(data), hard_page(data),
             campaign_page(data), close_page())
    story = []
    for page in pages:
        if story:
            story.append(PageBreak())
        story.extend(page)
    rl_config.useA85 = False
    draft = Draft(str(args.output), pagesize=A4, rightMargin=44, leftMargin=44,
                  topMargin=57, bottomMargin=51, title="Operation LIFELINE - Day 6 report draft",
                  author="Group 1", subject="Algorithm engineering and campaign evaluation")
    draft.build(story, onFirstPage=on_page, onLaterPages=on_page)


if __name__ == "__main__":
    main()
