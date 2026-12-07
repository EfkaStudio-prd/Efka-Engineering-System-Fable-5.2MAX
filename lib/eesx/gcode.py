"""Static safety checks for three-axis router G-code."""
import math
import os
import re

from eesx.core import Report, num

_WORD = re.compile(
    r"([A-Za-z])([+-]?(?:(?:\d+(?:\.\d*)?)|(?:\.\d+))(?:[Ee][+-]?\d+)?)"
)
_ALLOWED = set((
    "G0 G1 G2 G3 G4 G17 G20 G21 G40 G43 G49 G54 G55 G56 G57 G58 G59 G64 G80 G90 G91 G94"
).split())


def _num(v):
    return float(v)


def _clean(line):
    line = re.sub(r"\([^)]*\)", "", line)
    line = line.split(";", 1)[0]
    line = line.strip()
    if line.startswith("/"):
        line = line[1:].lstrip()
    line = re.sub(r"^[Nn][+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?", "", line)
    return line.strip()


def _parse_line(line):
    text = _clean(line)
    if not text or text == "%":
        return [], None
    pos = 0
    words = []
    for match in _WORD.finditer(text):
        if text[pos:match.start()].strip():
            return [], text[pos:match.start()].strip()
        words.append((match.group(1).upper(), _num(match.group(2))))
        pos = match.end()
    if text[pos:].strip() or not words:
        return [], text[pos:].strip() or text
    return words, None


def _between(a, b, direction, clockwise):
    twopi = 2.0 * math.pi
    if clockwise:
        span = (a - b) % twopi
        test = lambda x: (a - x) % twopi
    else:
        span = (b - a) % twopi
        test = lambda x: (x - a) % twopi
    return test(direction) <= span + 1e-9


def _arc_center(sx, sy, ex, ey, r, clockwise):
    dx, dy = ex - sx, ey - sy
    chord = math.hypot(dx, dy)
    if chord == 0 or abs(r) < chord / 2.0:
        return None
    h = math.sqrt(max(0.0, r * r - (chord / 2.0) ** 2))
    mx, my = (sx + ex) / 2.0, (sy + ey) / 2.0
    nx, ny = -dy / chord, dx / chord
    candidates = [(mx + nx * h, my + ny * h), (mx - nx * h, my - ny * h)]
    want_major = r < 0
    for cx, cy in candidates:
        a = math.atan2(sy - cy, sx - cx)
        b = math.atan2(ey - cy, ex - cx)
        span = ((a - b) % (2 * math.pi)) if clockwise else ((b - a) % (2 * math.pi))
        major = span > math.pi + 1e-8
        if major == want_major:
            return cx, cy
    return candidates[0]


def _arc_points(sx, sy, ex, ey, g, words):
    i = words.get("I")
    j = words.get("J")
    radius = words.get("R")
    clockwise = g == 2
    if i is not None or j is not None:
        cx, cy = sx + (i or 0.0), sy + (j or 0.0)
    elif radius is not None:
        center = _arc_center(sx, sy, ex, ey, radius, clockwise)
        if center is None:
            return [(sx, sy), (ex, ey)], None, None
        cx, cy = center
    else:
        return [(sx, sy), (ex, ey)], None, None
    rs = math.hypot(sx - cx, sy - cy)
    re_ = math.hypot(ex - cx, ey - cy)
    a = math.atan2(sy - cy, sx - cx)
    b = math.atan2(ey - cy, ex - cx)
    if sx == ex and sy == ey:
        span = 2 * math.pi
    elif clockwise:
        span = (a - b) % (2 * math.pi)
    else:
        span = (b - a) % (2 * math.pi)
    points = [(sx, sy), (ex, ey)]
    for ang in (0.0, math.pi / 2.0, math.pi, 3.0 * math.pi / 2.0):
        if span >= 2 * math.pi - 1e-8 or _between(a, b, ang, clockwise):
            points.append((cx + rs * math.cos(ang), cy + rs * math.sin(ang)))
    return points, rs, re_


def _add_xy(bounds, x, y, kx, ky):
    """Grow the XY box with commanded positions only; an axis that was never commanded is skipped."""
    if kx:
        bounds[0] = min(bounds[0], x)
        bounds[1] = max(bounds[1], x)
    if ky:
        bounds[2] = min(bounds[2], y)
        bounds[3] = max(bounds[3], y)


def _add_point(bounds, x, y, z):
    bounds[0] = min(bounds[0], x)
    bounds[1] = max(bounds[1], x)
    bounds[2] = min(bounds[2], y)
    bounds[3] = max(bounds[3], y)
    bounds[4] = min(bounds[4], z)
    bounds[5] = max(bounds[5], z)


def check_gcode(path, opts=None):
    """Return a deterministic static safety report for a G-code file."""
    opts = dict(opts or {})
    bed = opts.get("bed")
    expected_units = opts.get("units", "mm")
    expected_g = 21 if expected_units == "mm" else 20
    safe_z = float(opts.get("safe_z", 5.0))
    max_depth = opts.get("max_depth")
    max_feed = opts.get("max_feed")
    max_plunge = opts.get("max_plunge")
    arc_tol = float(opts.get("arc_tol", 0.02))
    rapid_rate = float(opts.get("rapid_rate", 5000.0))
    allow_negative = bool(opts.get("allow_negative", False))
    rep = Report("gcode", path)
    lines = []
    read_error = None
    try:
        with open(path, "r", encoding="utf-8", errors="strict") as fh:
            lines = fh.readlines()
    except (OSError, UnicodeError) as exc:
        read_error = str(exc)
    parsed = []
    bad_lines = []
    executable = []
    if read_error is None:
        for lineno, raw in enumerate(lines, 1):
            words, bad = _parse_line(raw)
            if bad:
                bad_lines.append(lineno)
            if words:
                parsed.append((lineno, words))
                executable.extend((lineno, letter, value) for letter, value in words)
    has_text = bool(parsed)
    gcodes = [int(v) for _, l, v in executable if l == "G" and abs(v - round(v)) < 1e-9]
    motions_present = any(g in (0, 1, 2, 3) for g in gcodes)
    parse_ok = read_error is None and not bad_lines and has_text and motions_present
    if parse_ok:
        rep.ok("parse", "All lines contain valid words and the program has motion", True)
    else:
        why = []
        if read_error:
            why.append("unreadable file")
        if bad_lines:
            why.append("invalid text on lines " + ", ".join(str(x) for x in bad_lines[:5]))
        if not has_text:
            why.append("file is empty")
        elif not motions_present:
            why.append("no G0-G3 motion")
        rep.fail("parse", "G-code parsing failed", "; ".join(why))
    # Modal simulation. Coordinates are maintained in mm, including G20 input.
    x = y = z = 0.0
    known = [False, False, False]
    absolute = True
    unit_g = expected_g
    plane = 17
    motion_mode = 0
    feed = None
    spindle = False
    spindle_started = False
    spindle_s_seen = False
    feed_values = []
    feed_lines = []
    spindle_speeds = []
    moves = []
    unsupported = []
    relative_cut_lines = []
    z_before_xy_lines = []
    rapid_unsafe = []
    cutting_lines = []
    arc_errors = []
    arc_count = 0
    tool_nums = []
    m6_count = 0
    cut_len = rapid_len = 0.0
    bounds = [float("inf"), float("-inf"), float("inf"), float("-inf"), float("inf"), float("-inf")]
    first_motion = None
    units_seen = []
    first_cut = None
    first_cut_spindle_off = None
    last_cut_index = -1
    spindle_off_indices = []
    unknown_xy = False
    final_z_known = False
    for lineno, words in parsed:
        gline = [int(v) for l, v in words if l == "G" and abs(v - round(v)) < 1e-9]
        if any(g in (20, 21) for g in gline):
            for g in gline:
                if g in (20, 21):
                    unit_g = g
                    units_seen.append((g, lineno))
        if 90 in gline:
            absolute = True
        if 91 in gline:
            absolute = False
        if 17 in gline:
            plane = 17
        if 18 in gline:
            plane = 18
        if 19 in gline:
            plane = 19
        if 3 in [int(v) for l, v in words if l == "M"]:
            spindle = True
            spindle_started = True
        if 4 in [int(v) for l, v in words if l == "M"]:
            spindle = True
            spindle_started = True
        if 5 in [int(v) for l, v in words if l == "M"]:
            spindle = False
            spindle_off_indices.append(len(executable))
        for letter, value in words:
            if letter == "S":
                spindle_s_seen = True
                spindle_speeds.append(value)
            elif letter == "T":
                tool_nums.append(value)
            elif letter == "M" and int(value) == 6:
                m6_count += 1
        unsupported.extend("G%d" % g for g in gline if "G%d" % g not in _ALLOWED and "G%d" % g not in unsupported)
        line_g = gline[-1] if gline else None
        if line_g in (0, 1, 2, 3):
            motion_mode = line_g
        axis_words = dict((l, v) for l, v in words if l in ("X", "Y", "Z"))
        feed_words = [v for l, v in words if l == "F"]
        scale = 25.4 if unit_g == 20 else 1.0
        for value in feed_words:
            feed = value * scale
            feed_values.append(feed)
            feed_lines.append((lineno, feed))
        if motion_mode not in (0, 1, 2, 3) or not axis_words and motion_mode in (0, 1):
            continue
        if line_g is None and not axis_words:
            continue
        if motion_mode in (0, 1, 2, 3) and (axis_words or line_g in (0, 2, 3)):
            if first_motion is None:
                first_motion = lineno
            # G28, G53 and G92 are deliberately not simulated as envelope motion.
            if any(g in (28, 53, 92) for g in gline):
                continue
            sx, sy, sz = x, y, z
            sknown = tuple(known)
            if not known[0] and "X" in axis_words:
                unknown_xy = True
            if not known[1] and "Y" in axis_words:
                unknown_xy = True
            if motion_mode in (1, 2, 3) and (not known[2]) and not ("Z" in axis_words):
                pass
            if absolute:
                if "X" in axis_words:
                    x = axis_words["X"] * scale
                    known[0] = True
                if "Y" in axis_words:
                    y = axis_words["Y"] * scale
                    known[1] = True
                if "Z" in axis_words:
                    z = axis_words["Z"] * scale
                    known[2] = True
            else:
                if "X" in axis_words:
                    x += axis_words["X"] * scale
                    known[0] = True
                if "Y" in axis_words:
                    y += axis_words["Y"] * scale
                    known[1] = True
                if "Z" in axis_words:
                    z += axis_words["Z"] * scale
                    known[2] = True
            ex, ey, ez = x, y, z
            if ("X" in axis_words or "Y" in axis_words) and not sknown[2] and "Z" not in axis_words:
                z_before_xy_lines.append(lineno)
            dx, dy = ex - sx, ey - sy
            xy_dist = math.hypot(dx, dy)
            dz = ez - sz
            move_len = math.sqrt(dx * dx + dy * dy + dz * dz)
            if motion_mode == 0:
                rapid_len += move_len
            else:
                cut_len += move_len
                cutting_lines.append(lineno)
                last_cut_index = len(executable)
                if feed is None or feed <= 0:
                    pass
                candidate = (ez < 0) or (not sknown[2] and "Z" not in axis_words)
                if candidate and first_cut is None:
                    first_cut = lineno
                    if not spindle:
                        first_cut_spindle_off = lineno
            if motion_mode in (1, 2, 3) and not absolute:
                relative_cut_lines.append(lineno)
            if motion_mode == 0 and known[2] and (
                    ez < 0 or (xy_dist > 1e-12 and
                    (sz < safe_z - 1e-12 or ez < safe_z - 1e-12))):
                rapid_unsafe.append((lineno, ez))
            pts = [(sx, sy), (ex, ey)]
            rs = re_ = None
            if motion_mode in (2, 3):
                arc_count += 1
                aw = dict((l, v * scale) for l, v in words if l in ("I", "J", "R"))
                pts, rs, re_ = _arc_points(sx, sy, ex, ey, motion_mode, aw)
                if not ("R" in aw or "I" in aw or "J" in aw):
                    arc_errors.append((lineno, "missing R or I/J"))
                elif rs is not None:
                    tolerance = max(arc_tol, 0.001 * rs)
                    if abs(rs - re_) > tolerance:
                        arc_errors.append((lineno, "start/end radius differ"))
                if "R" in aw and abs(aw["R"]) < math.hypot(ex - sx, ey - sy) / 2.0 - arc_tol:
                    arc_errors.append((lineno, "R is smaller than half the chord"))
                if rs is not None:
                    if "I" in aw or "J" in aw:
                        cx, cy = sx + aw.get("I", 0.0), sy + aw.get("J", 0.0)
                    else:
                        center = _arc_center(sx, sy, ex, ey, aw["R"], motion_mode == 2)
                        cx, cy = center if center is not None else (sx, sy)
                    start_ang = math.atan2(sy - cy, sx - cx)
                    end_ang = math.atan2(ey - cy, ex - cx)
                    if sx == ex and sy == ey:
                        span = 2.0 * math.pi
                    elif motion_mode == 2:
                        span = (start_ang - end_ang) % (2.0 * math.pi)
                    else:
                        span = (end_ang - start_ang) % (2.0 * math.pi)
                    old_len = move_len
                    move_len = rs * span + abs(dz)
                    cut_len += move_len - old_len
            for i, (px, py) in enumerate(pts):
                first = (i == 0)
                kx = sknown[0] if first else known[0]
                ky = sknown[1] if first else known[1]
                if motion_mode in (2, 3) and not (sknown[0] and sknown[1]):
                    kx = ky = False
                _add_xy(bounds, px, py, kx, ky)
            moves.append({"line": lineno, "mode": motion_mode, "sx": sx, "sy": sy, "sz": sz, "x": ex, "y": ey, "z": ez,
                          "feed": feed, "xy": xy_dist, "length": move_len, "arc_points": pts,
                          "r": rs, "re": re_, "known_z": sknown[2] or known[2]})
            x, y, z = ex, ey, ez
            final_z_known = known[2]
    # Facts and check rows are intentionally emitted in spec order.
    if unknown_xy:
        rep.info("parse_origin", "Unknown X/Y starts are treated as 0 for distance maths",
                 "An explicit X/Y origin was not available before an early move")
    def before_motion(code):
        for ln, ws in parsed:
            for letter, value in ws:
                if letter == "G" and int(value) == code:
                    return True
                if letter == "G" and int(value) in (0, 1, 2, 3):
                    break
            if first_motion is not None and ln >= first_motion:
                break
        return False

    units_ok = (before_motion(expected_g)
                and not any(g != expected_g for g, _ in units_seen))
    rep.ok("units", "Expected unit mode is selected before the first motion", units_ok,
           "Expected G%d before motion; unit codes seen: %s" %
           (expected_g, ", ".join("G%d" % g for g, _ in units_seen)))
    g90_before = before_motion(90)
    rep.soft("absolute", "Absolute positioning (G90) is explicit before motion", g90_before, "No G90 appeared before the first motion")
    rep.soft("relative", "Cutting moves use absolute positioning (G90)", not relative_cut_lines,
             "G91 cutting move lines: " + ", ".join(map(str, relative_cut_lines[:5])))
    if 18 in gcodes or 19 in gcodes:
        rep.fail("plane", "G18/G19 non-XY plane is not supported", "Use G17 for router arcs")
    elif arc_count and 17 not in gcodes:
        rep.warn("plane", "Arcs are present but G17 was not explicit", "XY arc interpretation is assumed")
    else:
        rep.ok("plane", "XY plane selection is supported", True)
    feed_bad = next((m["line"] for m in moves
                     if m["mode"] in (1, 2, 3) and (m["feed"] is None or m["feed"] <= 0)), None)
    if feed_bad is None:
        rep.ok("feed_set", "Every cutting move has a positive feed", True)
    else:
        rep.fail("feed_set", "Cutting feed is unset or zero", "First affected move is line %d" % feed_bad)
    if max_feed is None:
        rep.info("feed_max", "No maximum feed limit was supplied",
                 "Feed range: %s to %s mm/min" %
                 (num(min(feed_values) if feed_values else 0),
                  num(max(feed_values) if feed_values else 0)))
    else:
        bad = next(((ln, value) for ln, value in feed_lines if value > float(max_feed)), None)
        if bad:
            rep.fail("feed_max", "Feed exceeds configured maximum",
                     "Line %d: %s mm/min > %s" % (bad[0], num(bad[1]), num(max_feed)))
        else:
            rep.ok("feed_max", "All feeds are within the configured maximum", True)
    plunge_bad = next(((m["line"], m["feed"]) for m in moves
                       if m["mode"] == 1 and m["z"] < m["sz"] and m["xy"] <= 1e-9
                       and m["feed"] is not None and max_plunge is not None
                       and m["feed"] > float(max_plunge)), None)
    if max_plunge is None:
        rep.info("plunge", "No maximum plunge feed was supplied")
    elif plunge_bad:
        rep.fail("plunge", "Vertical plunge feed exceeds the configured limit",
                 "Line %d: %s mm/min > %s" %
                 (plunge_bad[0], num(plunge_bad[1]), num(max_plunge)))
    else:
        rep.ok("plunge", "Vertical plunge feeds are within the configured limit", True)
    if first_cut_spindle_off is not None:
        rep.fail("spindle", "First cutting move runs with spindle off", "Line %d has no active M3/M4" % first_cut_spindle_off)
    elif spindle_started and not spindle_s_seen:
        rep.warn("spindle", "Spindle starts but no S speed was specified")
    else:
        rep.ok("spindle", "Spindle state is suitable for cutting", True)
    rep.soft("z_known", "Z is commanded before every XY move", not z_before_xy_lines,
             "XY moves before Z: " + ", ".join(map(str, z_before_xy_lines[:5])))
    if rapid_unsafe:
        rep.fail("rapid_safe", "Rapid XY travel starts or ends below safe Z",
                 "Line %d: Z=%s, safe_z=%s" %
                 (rapid_unsafe[0][0], num(rapid_unsafe[0][1]), num(safe_z)))
    else:
        rep.ok("rapid_safe", "Rapid XY travel stays at safe Z", True)
    lowest_z = min([m["z"] for m in moves] or [0.0])
    if max_depth is None:
        rep.info("depth", "No maximum cutting depth was supplied", "Lowest Z: %s mm" % num(lowest_z))
    elif lowest_z < -float(max_depth) - 1e-6:
        rep.fail("depth", "Cutting depth exceeds configured maximum", "Lowest Z %s mm < -%s mm" % (num(lowest_z), num(max_depth)))
    else:
        rep.ok("depth", "Cutting depth is within the configured maximum", True)
    if bounds[0] == float("inf"):
        bounds[0] = bounds[1] = 0.0
    if bounds[2] == float("inf"):
        bounds[2] = bounds[3] = 0.0
    if bed is None:
        rep.info("envelope", "No bed envelope was supplied", "XY bounding box: %s,%s to %s,%s mm" % tuple(num(v) for v in bounds[:4]))
    else:
        xmax, ymax = float(bed[0]), float(bed[1])
        out = []
        for m in moves:
            for px, py in m["arc_points"]:
                z_limit = opts.get("z_max") is not None and m["z"] > float(opts["z_max"])
                if ((not allow_negative and (px < -1e-6 or py < -1e-6)) or px > xmax + 1e-6
                        or py > ymax + 1e-6 or z_limit):
                    out.append((m["line"], px, py, m["z"]))
        if out:
            rep.fail("envelope", "Motion leaves the configured bed envelope",
                     "Line %d at (%s, %s, Z%s)" %
                     (out[0][0], num(out[0][1]), num(out[0][2]), num(out[0][3])))
        else:
            rep.ok("envelope", "All motion and arc extremes fit the bed envelope", True)
    if arc_errors:
        rep.fail("arcs", "Arc geometry is inconsistent", "Line %d: %s" % arc_errors[0])
    else:
        rep.ok("arcs", "All arcs are geometrically consistent (%d)" % arc_count, True)
    last_exec = executable[-1] if executable else None
    end_ok = bool(last_exec and last_exec[1] == "M" and int(last_exec[2]) in (2, 30))
    last_word = "none" if not last_exec else "%s%s" % (last_exec[1], num(last_exec[2], 0))
    rep.ok("end", "M2 or M30 is the last executable word", end_ok,
           "Last executable word is %s" % last_word)
    # Use line order to determine whether M5 followed the final cut and preceded the terminator.
    last_cut_line = max(cutting_lines) if cutting_lines else None
    last_m5_line = max((ln for ln, l, v in executable if l == "M" and int(v) == 5), default=None)
    if last_cut_line is not None and last_m5_line is not None and last_m5_line > last_cut_line and end_ok:
        rep.ok("spindle_off", "M5 appears after the final cutting move", True)
    else:
        rep.warn("spindle_off", "Spindle is not explicitly stopped after the final cut")
    final_z = moves[-1]["z"] if moves else 0.0
    rep.soft("retract", "Final Z is at or above safe Z", final_z >= safe_z and final_z_known, "Final Z=%s, safe_z=%s" % (num(final_z), num(safe_z)))
    comp = any(g in (41, 42) for g in gcodes)
    rep.soft("comp", "No controller-dependent cutter compensation is used", not comp, "G41/G42 requires controller-specific validation")
    if unsupported:
        rep.warn("unsupported", "Unsupported G codes are not simulated", ", ".join(unsupported))
    else:
        rep.ok("unsupported", "All G codes are in the supported set", True)
    rep.info("tools", "Tools: %s; M6 changes: %d" % (", ".join(num(t, 0) for t in tool_nums) if tool_nums else "none", m6_count))
    rep.fact("lines", len(lines))
    rep.fact("moves", len(moves))
    rep.fact("cut_length_mm", cut_len)
    rep.fact("rapid_length_mm", rapid_len)
    rep.fact("x_min", round(bounds[0], 6)); rep.fact("x_max", round(bounds[1], 6))
    rep.fact("y_min", round(bounds[2], 6)); rep.fact("y_max", round(bounds[3], 6))
    rep.fact("z_min", min([m["z"] for m in moves] or [0.0])); rep.fact("z_max", max([m["z"] for m in moves] or [0.0]))
    rep.fact("feed_min", min(feed_values) if feed_values else 0.0); rep.fact("feed_max", max(feed_values) if feed_values else 0.0)
    minutes = 0.0
    for m in moves:
        dist = m["length"]
        rate = rapid_rate if m["mode"] == 0 else (m["feed"] or 0.0)
        if rate > 0:
            minutes += dist / rate
    rep.fact("est_minutes", minutes)
    rep.fact("spindle_speeds", spindle_speeds)
    return rep
