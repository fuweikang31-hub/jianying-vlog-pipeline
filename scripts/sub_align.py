# -*- coding: utf-8 -*-
"""字幕逐句对齐（实测最终版）
   台词 -> ASR 字级时间戳 difflib 匹配。处理两个真实问题：
   1) ASR 把「再…（静音5秒）…去看看」连成一段 -> 按字间间隙 >GAP 切块取最长连续块
   2) 同句被 ASR 断成两块 -> 短间隙 ≤JOIN 向后并块
   用法:
       import sub_align
       sub_align.set_asr_dir(r"<work_dir>/asr")
       subs, mode = sub_align.align("165", 27.74, 40.36, [("牛排 再加点虾滑", "Steak + shrimp"), ...])
   subs: [(start, duration, 中文, 英文), ...]  素材内时间，可直接转成片内时间
"""
import os
import json
import difflib

ASR_DIR = r"./asr"
PUNCT = "，。！？、；：“”‘’（）《》…—,.!?;:~· "
GAP = 0.70          # 字间超过这个间隙视为断开
JOIN = 0.34         # 块间小于这个间隙视为同一句被打断，可并
_cache = {}


def set_asr_dir(path):
    """指定 asr_extract.py 的输出目录（含 DJI_xxxx.json）"""
    global ASR_DIR, _cache
    ASR_DIR = path
    _cache = {}


def clean(s):
    return "".join(ch for ch in s if ch not in PUNCT)


def char_timeline(key):
    """素材的字级时间轴 [(字, start, end), ...]，无词级时按段内均分兜底"""
    if key in _cache:
        return _cache[key]
    d = json.load(open(os.path.join(ASR_DIR, "DJI_%04d.json" % int(key)),
                       encoding="utf-8"))
    out = []
    for seg in d["segments"]:
        ws = seg.get("words") or []
        if not ws:
            cs = clean(seg["text"])
            if not cs:
                continue
            step = (seg["end"] - seg["start"]) / max(len(cs), 1)
            for i, ch in enumerate(cs):
                out.append((ch, seg["start"] + i * step, seg["start"] + (i + 1) * step))
            continue
        for w in ws:
            cs = clean(w["w"])
            if not cs:
                continue
            step = (w["e"] - w["s"]) / max(len(cs), 1)
            for i, ch in enumerate(cs):
                out.append((ch, w["s"] + i * step, w["s"] + (i + 1) * step))
    _cache[key] = out
    return out


def match_line(target, chars, lo, hi):
    """返回 (start, end, next_idx, score)，已处理跨静音拆块"""
    tgt = clean(target)
    if not tgt:
        return None
    seq, ts, te = [], [], []
    for i in range(lo, len(chars)):
        ch, s, e = chars[i]
        if s > hi:
            break
        seq.append(ch)
        ts.append(s)
        te.append(e)
    if not seq:
        return None
    sm = difflib.SequenceMatcher(None, "".join(seq), tgt, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size]
    if not blocks:
        return None
    clusters, cur = [], [blocks[0]]
    for prev, nxt in zip(blocks, blocks[1:]):
        if nxt.a - (prev.a + prev.size) <= 2 and nxt.b - (prev.b + prev.size) <= 2:
            cur.append(nxt)
        else:
            clusters.append(cur)
            cur = [nxt]
    clusters.append(cur)
    best = max(clusters, key=lambda c: sum(b.size for b in c))
    i0, i1 = best[0].a, best[-1].a + best[-1].size - 1
    score = sum(b.size for b in best) / max(len(tgt), 1)

    pieces, p0 = [], i0
    for k in range(i0, i1):
        if ts[k + 1] - te[k] > GAP:
            pieces.append((p0, k))
            p0 = k + 1
    pieces.append((p0, i1))
    a0, a1 = max(pieces, key=lambda p: p[1] - p[0])

    while a1 + 1 <= i1 and ts[a1 + 1] - te[a1] <= JOIN:
        a1 += 1
    return ts[a0], te[a1], i0 + (i1 - i0) + 1, score


def align(key, st, en, lines, **kw):
    out, mode, _raw = align_ex(key, st, en, lines, **kw)
    return out, mode


def align_ex(key, st, en, lines, lead=0.08, tail=0.10, min_show=0.85,
             good=0.55, big_gap=0.80):
    """对齐一个画面块的多句台词。
    返回 (subs, mode, matched_raws)：
      subs = [(start, duration, 中文, 英文), ...]
      matched_raws = [(真实语音起, 真实语音止), ...] 用于切点决策
    """
    chars = char_timeline(key)
    lo = 0
    while lo < len(chars) and chars[lo][1] < st - 0.6:
        lo += 1

    raw = []
    for cn, eng in lines:
        r = match_line(cn, chars, lo, en + 0.5)
        if r:
            s, e, nxt, sc = r
            raw.append([s, e, sc])
            lo = max(lo, nxt - 2)
        else:
            raw.append([None, None, 0.0])

    ok = [i for i, (s, e, sc) in enumerate(raw)
          if s is not None and sc >= good and (e - s) >= 0.25]
    if not ok:
        d = [(en - st) * max(len(c), 2) / sum(max(len(c), 2) for c, _ in lines)
             for c, _ in lines]
        out, t = [], st
        for (cn, eng), dd in zip(lines, d):
            out.append((t, dd, cn, eng))
            t += dd
        return out, "fallback", [(o[0], o[0] + o[1]) for o in out]

    marks = [(i, raw[i][0], raw[i][1]) for i in ok]
    pos = {m[0]: k for k, m in enumerate(marks)}
    subs = [None] * len(lines)
    for i, s, e in marks:
        subs[i] = [s, e]

    def interp(a_idx, b_idx):
        s0 = marks[pos[a_idx]][2] if a_idx is not None else st
        e1 = marks[pos[b_idx]][1] if b_idx is not None else en
        hi = b_idx if b_idx is not None else len(lines)
        idxs = list(range(a_idx + 1, hi))
        if not idxs:
            return
        cs = [max(len(lines[i][0]), 2) for i in idxs]
        tot, t = sum(cs), s0
        for i, c in zip(idxs, cs):
            d = (e1 - s0) * c / tot
            subs[i] = [t, t + d]
            t += d

    prev = None
    for m in marks:
        if prev is not None and m[0] - prev > 1:
            interp(prev, m[0])
        prev = m[0]
    if prev is not None and prev < len(lines) - 1:
        interp(prev, None)
    if 0 not in pos:
        first = marks[0]
        idxs = list(range(0, first[0]))
        if idxs:
            cs = [max(len(lines[i][0]), 2) for i in idxs]
            tot, t = sum(cs), st
            for i, c in zip(idxs, cs):
                d = (first[1] - st) * c / tot
                subs[i] = [t, t + d]
                t += d

    # 先统一算所有起点（含 lead），再算时长 —— 顺序错了会产生 0.06s 级重叠
    starts = []
    for i in range(len(lines)):
        s2 = max(subs[i][0] - lead, st)
        starts.append(s2)
    for i in range(1, len(starts)):
        starts[i] = max(starts[i], starts[i - 1] + 0.30)

    out = []
    for i, (cn, eng) in enumerate(lines):
        s2 = starts[i]
        nxt_s = starts[i + 1] if i + 1 < len(lines) else en
        e = subs[i][1]
        e2 = e + 0.30 if nxt_s - e > big_gap else nxt_s + tail
        cap = max(len(cn) * 0.36 + 1.15, 1.5)
        e2 = min(e2, s2 + cap, en)
        hard = (nxt_s - 0.02) if i + 1 < len(lines) else en
        e2 = min(max(e2, s2 + 0.40), hard)
        if e2 - s2 < 0.30:
            e2 = min(s2 + 0.30, hard)
        out.append((s2, round(max(e2 - s2, 0.30), 3), cn, eng))
    raws = [(subs[i][0], subs[i][1]) for i in range(len(lines))]
    return out, "asr", raws


if __name__ == "__main__":
    # 简单自检：python sub_align.py <asr_dir> <key> <st> <en> <台词1>|<台词2>...
    import sys
    if len(sys.argv) >= 5:
        set_asr_dir(sys.argv[1])
        key, st, en = sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
        lines = [(p.split("|")[0], p.split("|")[1] if "|" in p else "")
                 for p in sys.argv[5:]]
        subs, mode = align(key, st, en, lines)
        print(f"[{mode}] {key} {st}-{en}")
        for s, d, cn, _ in subs:
            print(f"  {s:7.2f} +{d:4.2f}  {cn}")
