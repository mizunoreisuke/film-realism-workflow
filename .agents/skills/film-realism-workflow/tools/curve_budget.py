"""Estimate a practical starting segment count for a circular arc in projected pixels."""
import argparse
import json
import math


def circle_error(radius, pieces, degrees=360):
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError("投影半径必须是有限正数。")
    if not isinstance(pieces, int) or isinstance(pieces, bool) or pieces < 1:
        raise ValueError("分段数须为正整数。")
    if not math.isfinite(degrees) or not 0 < degrees <= 360:
        raise ValueError("角度范围应大于 0° 且至多 360°。")
    if degrees / pieces > 180 or (degrees == 360 and pieces < 3):
        raise ValueError("每段不能超过半圆，整圆至少有三段。")
    return radius * (2.0 * math.sin(math.radians(degrees) / (4 * pieces)) ** 2)


def estimate(radius, limit=0.15, degrees=360, multiple=1, current=None):
    if not math.isfinite(radius) or not math.isfinite(limit) or radius <= 0 or limit <= 0:
        raise ValueError("投影半径与容许偏差须为有限正数。")
    if not math.isfinite(degrees) or not 0 < degrees <= 360:
        raise ValueError("角度范围应大于 0° 且至多 360°。")
    if not isinstance(multiple, int) or isinstance(multiple, bool) or multiple < 1:
        raise ValueError("对齐倍数须为正整数。")
    step = 4 * math.asin(math.sqrt(min(0.5, (limit / radius) / 2)))
    if step == 0 or math.radians(degrees) / step > 10**10:
        raise ValueError("请求的精度超出估算范围，请核对单位与数值。")
    initial = max(3 if degrees == 360 else 1, math.ceil(math.radians(degrees) / step))
    def fits(n):
        e = circle_error(radius, n, degrees)
        return e <= limit or math.isclose(e, limit, rel_tol=1e-13)
    floor = 3 if degrees == 360 else math.ceil(degrees/180)
    if initial > floor and fits(initial-1):
        initial -= 1
    if not fits(initial):
        initial += 1
    aligned = ((initial + multiple - 1) // multiple) * multiple
    result = {"radius_px": radius, "arc_deg": degrees, "tolerance_px": limit,
              "min_segments": initial, "step_multiple": multiple, "segments": aligned,
              "estimated_error_px": circle_error(radius, aligned, degrees)}
    if current is not None:
        result["current_segments"] = current
        result["current_error_px"] = circle_error(radius, current, degrees)
        result["current_within_tolerance"] = fits(current)
    return result


def main():
    p = argparse.ArgumentParser(description="用成片中的最大投影半径，估算圆形轮廓的起始分段数。")
    p.add_argument("radius", type=float, help="在交付画幅中量得的半径，单位为像素")
    p.add_argument("--limit", type=float, default=.15, help="允许的中点弦高偏差，默认 0.15 像素")
    p.add_argument("--arc", type=float, default=360., help="所求弧段角度，默认 360 度")
    p.add_argument("--multiple", type=int, default=1, help="分段数向上对齐倍数，可选 4、8 或槽数等")
    p.add_argument("--current", type=int, help="现有弧段的分段数")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    a = p.parse_args()
    try:
        r = estimate(a.radius, a.limit, a.arc, a.multiple, a.current)
    except ValueError as exc:
        p.error(str(exc))
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    if a.current is not None:
        print(f"现有 {a.current} 段的预计偏差为 {r['current_error_px']:.5g} px。")
    print(f"此弧段至少需 {r['min_segments']} 段。按 {a.multiple} 的倍数对齐后取 {r['segments']} 段，预计偏差 {r['estimated_error_px']:.5g} px。")
    print("结果适用于等角圆弧。透视、反射、倒角和运动需在最终机位单独验收。")


if __name__ == "__main__":
    main()
