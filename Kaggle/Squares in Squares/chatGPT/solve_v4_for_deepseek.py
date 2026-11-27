# -*- coding: utf-8 -*-
"""
V4：在 V3 提交文件上，对网格布局进行定向 Slab Compression 搜索。

推荐先小规模试跑：
    python solve_v4.py --input submission_v3.csv --output submission_v4.csv \
        --max-puzzles 10 --seconds 2 --restarts 1

扩大搜索到所有网格题：
    python solve_v4.py --input submission_v3.csv --output submission_v4.csv \
        --all-grid --seconds 5 --restarts 2

依赖：
    numpy
    项目中的 solver/sa.py、solver/geometry.py、solver/validate.py
    项目中的 tools/check_packing.py（Decimal 精确校验需要）

目录要求：
    project/
      solve_v4.py
      submission_v3.csv
      solver/
      tools/
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def load_submission(path: Path):
    """读取 Kaggle CSV，返回 {n: (x, y, theta)}。"""
    groups = defaultdict(list)
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"n", "square_id", "x", "y", "angle"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"CSV 缺少必要列：{required - set(reader.fieldnames or [])}")

        for row in reader:
            n = int(row["n"])
            sid = int(row["square_id"])
            groups[n].append(
                (sid, float(row["x"]), float(row["y"]), float(row["angle"]))
            )

    result = {}
    for n, rows in groups.items():
        rows.sort(key=lambda z: z[0])
        if len(rows) != n:
            raise ValueError(f"n={n}: 应有 {n} 个正方形，实际 {len(rows)} 个")
        ids = [r[0] for r in rows]
        if ids != list(range(n)):
            raise ValueError(f"n={n}: square_id 不连续或重复")
        result[n] = (
            np.asarray([r[1] for r in rows], dtype=np.float64),
            np.asarray([r[2] for r in rows], dtype=np.float64),
            np.asarray([r[3] for r in rows], dtype=np.float64),
        )

    expected = set(range(1, 1001))
    if set(result) != expected:
        missing = sorted(expected - set(result))
        extra = sorted(set(result) - expected)
        raise ValueError(f"CSV 的 n 集合不完整。缺失={missing[:10]}，多余={extra[:10]}")
    return result


def side_length(geo, x, y, th):
    return float(geo.container_side(x, y, th))


def is_axis_grid(geo, x, y, th, n, tol=1e-7):
    """判断是否为当前 V3 中未旋转的 ceil(sqrt(n)) 网格基线。"""
    L = side_length(geo, x, y, th)
    k = math.ceil(math.sqrt(n))
    if abs(L - k) > tol:
        return False
    # 角度按正方形的 90° 对称性归一化后应接近 0。
    a = np.mod(th, math.pi / 2)
    a = np.minimum(a, math.pi / 2 - a)
    if np.max(np.abs(a)) > tol:
        return False
    return True


def choose_targets(packings, geo, max_puzzles, seed):
    """按规模分层，从网格题中抽取小规模实验集合。"""
    candidates = [
        n for n, (x, y, th) in packings.items()
        if n >= 2 and is_axis_grid(geo, x, y, th, n)
    ]
    candidates.sort()
    if max_puzzles <= 0 or max_puzzles >= len(candidates):
        return candidates

    # 将候选按 n 的大小分层抽样，避免只测试小 n。
    rng = random.Random(seed)
    chosen = []
    bins = min(max_puzzles, 10)
    chunks = np.array_split(np.asarray(candidates, dtype=int), bins)
    for chunk in chunks:
        if len(chunk):
            chosen.append(rng.choice(chunk.tolist()))
    chosen = sorted(set(chosen))

    # 若去重导致数量不足，从剩余候选中补齐。
    remaining = [n for n in candidates if n not in set(chosen)]
    while len(chosen) < max_puzzles and remaining:
        j = rng.randrange(len(remaining))
        chosen.append(remaining.pop(j))
    return sorted(chosen)


def validate_candidate(geo, x, y, th, old_L, tolerance=1e-9):
    """快速独立 SAT + 边长检查。候选必须严格优于原布局。"""
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))
            and np.all(np.isfinite(th))):
        return False, math.inf, "存在 NaN/Inf"

    L = side_length(geo, x, y, th)
    if not math.isfinite(L) or L >= old_L - 1e-8:
        return False, L, "边长没有严格下降"

    overlap = float(geo.max_overlap(x, y, th)) if len(x) > 1 else -1.0
    if overlap > tolerance:
        return False, L, f"SAT 检测到重叠，max_overlap={overlap:.3e}"

    return True, L, "快速校验通过"


def decimal_validate(validate, x, y, th, precision=25):
    """使用项目的 Decimal checker 检查所有正方形对。"""
    result = validate.decimal_check(
        x, y, th, precision=precision, pair_limit=None
    )
    return bool(result["ok"]), result


def write_submission(path, packings):
    """按 Kaggle 格式写出完整提交文件，并重新计算总分。"""
    total_score = 0.0
    total_rows = 0

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "n", "square_id", "x", "y", "angle"])
        gid = 0

        for n in range(1, 1001):
            x, y, th = packings[n]
            L = side_length_from_arrays(x, y, th)
            total_score += L / math.sqrt(n) - 1.0

            for i in range(n):
                writer.writerow([
                    gid, n, i,
                    repr(float(x[i])),
                    repr(float(y[i])),
                    repr(float(th[i])),
                ])
                gid += 1
                total_rows += 1

    if total_rows != 500500:
        raise RuntimeError(f"提交行数错误：{total_rows}，预期 500500")
    return total_score, total_rows


def side_length_from_arrays(x, y, th):
    e = 0.5 * (np.abs(np.cos(th)) + np.abs(np.sin(th)))
    return float(max(
        (x + e).max() - (x - e).min(),
        (y + e).max() - (y - e).min(),
    ))


def main():
    parser = argparse.ArgumentParser(
        description="V3 网格题的 Slab Compression 定向优化"
    )
    parser.add_argument("--input", default="submission_v3.csv",
                        help="V3 基线 CSV")
    parser.add_argument("--output", default="submission_v4.csv",
                        help="输出 CSV")
    parser.add_argument("--seconds", type=float, default=2.0,
                        help="每个正方形布局、每次 restart 的搜索秒数")
    parser.add_argument("--restarts", type=int, default=1,
                        help="每题独立随机重启次数")
    parser.add_argument("--max-puzzles", type=int, default=10,
                        help="首轮最多优化多少个网格题；0 表示全部")
    parser.add_argument("--all-grid", action="store_true",
                        help="优化所有检测到的网格题（覆盖 max-puzzles）")
    parser.add_argument("--seed", type=int, default=20261118)
    parser.add_argument("--decimal-precision", type=int, default=25)
    parser.add_argument("--skip-decimal", action="store_true",
                        help="跳过 Decimal 全量校验（不建议用于最终提交）")
    args = parser.parse_args()

    if args.seconds <= 0 or args.restarts < 1:
        raise ValueError("--seconds 必须大于 0，--restarts 必须至少为 1")

    from solver import geometry as geo
    from solver import sa
    from solver import validate

    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = ROOT / input_path
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    print(f"[1/5] 读取基线：{input_path}")
    packings = load_submission(input_path)
    baseline_sides = {
        n: side_length(geo, *packings[n]) for n in range(1, 1001)
    }
    baseline_score = sum(
        baseline_sides[n] / math.sqrt(n) - 1.0 for n in range(1, 1001)
    )

    grid_targets = [
        n for n, (x, y, th) in packings.items()
        if n >= 2 and is_axis_grid(geo, x, y, th, n)
    ]
    if args.all_grid:
        targets = sorted(grid_targets)
    else:
        targets = choose_targets(
            packings, geo, args.max_puzzles, args.seed
        )

    print(f"V3 总分：{baseline_score:.9f}")
    print(f"识别到网格题：{len(grid_targets)}")
    print(f"本轮实际优化：{len(targets)}")
    print(f"参数：每次 {args.seconds:.2f}s，重启 {args.restarts} 次")
    if not targets:
        raise RuntimeError("没有识别到可优化的网格题，请检查输入 CSV。")

    improvements = []
    failed = 0
    started = time.time()

    print("[2/5] 开始 Slab Compression")
    for idx, n in enumerate(targets, 1):
        x0, y0, th0 = packings[n]
        old_L = baseline_sides[n]
        best = None
        best_L = old_L

        print(f"\n({idx}/{len(targets)}) n={n}, 初始 L={old_L:.10f}")
        for restart in range(args.restarts):
            seed = args.seed + n * 1009 + restart
            try:
                x1, y1, th1, reported_L = sa.compress_slab(
                    x0.copy(), y0.copy(), th0.copy(), old_L,
                    budget_s=args.seconds,
                    seed=seed,
                    d0=0.02,
                    verbose=False,
                )
                ok, measured_L, reason = validate_candidate(
                    geo, x1, y1, th1, old_L
                )
                print(
                    f"  restart {restart + 1}: "
                    f"reported L={reported_L:.10f}, "
                    f"measured L={measured_L:.10f}, "
                    f"{'候选通过' if ok else '舍弃：' + reason}"
                )
                if ok and measured_L < best_L - 1e-8:
                    best = (x1.copy(), y1.copy(), th1.copy())
                    best_L = measured_L
            except Exception as exc:
                print(f"  restart {restart + 1}: 异常，舍弃：{exc!r}")
                failed += 1

        if best is None:
            print("  本题没有得到更优且通过快速 SAT 的布局。")
            continue

        # Decimal 精确校验。失败时绝不接受候选。
        if not args.skip_decimal:
            print("  执行 Decimal 全量校验……")
            try:
                exact_ok, exact_result = decimal_validate(
                    validate, *best, precision=args.decimal_precision
                )
            except Exception as exc:
                print(f"  Decimal 校验异常，保留 V3：{exc!r}")
                failed += 1
                continue

            print(
                f"  Decimal: ok={exact_ok}, "
                f"pairs={exact_result['n_pairs']}, "
                f"bad={exact_result['nbad']}, "
                f"max_overlap={exact_result['max_overlap']:.3e}"
            )
            if not exact_ok:
                print("  精确校验失败，保留 V3 原布局。")
                failed += 1
                continue

        packings[n] = best
        gain = (old_L - best_L) / math.sqrt(n)
        improvements.append((n, old_L, best_L, gain))
        print(
            f"  接受改进：L {old_L:.10f} -> {best_L:.10f}，"
            f"单题分数下降 {gain:.9f}"
        )

    print("\n[3/5] 计算最终分数")
    final_sides = {
        n: side_length(geo, *packings[n]) for n in range(1, 1001)
    }
    final_score = sum(
        final_sides[n] / math.sqrt(n) - 1.0 for n in range(1, 1001)
    )
    print(f"本轮改进题数：{len(improvements)}")
    print(f"V3 总分：{baseline_score:.9f}")
    print(f"V4 总分：{final_score:.9f}")
    print(f"总分下降：{baseline_score - final_score:.9f}")
    print(f"异常/校验失败次数：{failed}")

    print("[4/5] 写出完整提交文件")
    score_written, rows = write_submission(output_path, packings)
    if abs(score_written - final_score) > 1e-8:
        raise RuntimeError("写出前后分数不一致，停止流程。")

    print("[5/5] 完成")
    print(f"文件：{output_path}")
    print(f"行数：{rows}")
    print(f"总分：{score_written:.9f}")
    print("\n改进明细：")
    if improvements:
        for n, old_L, new_L, gain in improvements:
            print(
                f"  n={n:4d}: L {old_L:.9f} -> {new_L:.9f}, "
                f"score_gain={gain:.9f}"
            )
    else:
        print("  本轮没有找到可接受的改进。")


if __name__ == "__main__":
    main()
