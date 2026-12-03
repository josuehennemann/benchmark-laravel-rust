"""Resume os resultados de cada execução (app x perfil) em JSON.

Throughput da rampa: melhor janela de 10 s sem falha HTTP (metodologia do repositório oficial).
Latência do estável: janela de 10 s com mais requisições bem-sucedidas.
CPU e memória: docker stats a cada ~1 s, só entre start e end.
"""
import gzip, json, sys, pathlib, re, collections

root = pathlib.Path(sys.argv[1])


def pct(values, p):
    if not values:
        return None
    v = sorted(values)
    pos = (len(v) - 1) * p / 100
    lo = int(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def mib(s):
    m = re.match(r"([\d.]+)\s*([KMG]i?B)", s.strip())
    n, u = float(m.group(1)), m.group(2)
    return n * {"KiB": 1 / 1024, "MiB": 1, "GiB": 1024, "kB": 1 / 1024, "MB": 1, "GB": 1024}[u]


def parse_iso(t):
    # 2026-12-03T10:01:12.123456789Z -> epoch
    import datetime
    t = t.rstrip("Z")
    main, _, frac = t.partition(".")
    dt = datetime.datetime.strptime(main[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
    return dt.timestamp() + float("0." + (frac[:6] or "0"))


def analyze(run):
    app, profile = run.name.split("-", 1)
    start = int((run / "start.txt").read_text())
    end = int((run / "end.txt").read_text())
    ok = collections.Counter()
    fail = collections.Counter()
    dur = collections.defaultdict(list)
    dropped = 0
    t0 = None
    total_ok = total_fail = 0
    with gzip.open(run / "samples.json.gz", "rt") as f:
        for line in f:
            o = json.loads(line)
            if o.get("type") != "Point":
                continue
            m = o["metric"]
            d = o["data"]
            if m == "dropped_iterations":
                dropped += d["value"]
                continue
            if d["tags"].get("phase") != "load":
                continue
            ts = parse_iso(d["time"])
            if t0 is None:
                t0 = ts
            if m == "http_req_failed":
                w = int((ts - t0) // 10)
                if d["value"] == 0:
                    ok[w] += 1
                    total_ok += 1
                else:
                    fail[w] += 1
                    total_fail += 1
            elif m == "http_req_duration":
                dur[int((ts - t0) // 10)].append(d["value"])
    windows = sorted(set(ok) | set(fail))
    full = windows[:-1]  # descarta a última janela, possivelmente incompleta
    clean = [w for w in full if fail[w] == 0]
    best = max(clean, key=lambda w: ok[w]) if clean else None
    busiest = max(full, key=lambda w: (ok[w], -w)) if full else None
    lat_w = best if profile == "ramp" else busiest

    # stats
    app_cpu, app_mem, db_cpu, db_mem = [], [], [], []
    timeline = []
    for line in (run / "stats.csv").read_text().splitlines():
        parts = line.split(",")
        if len(parts) < 4:
            continue
        ts, name, cpu, mem = float(parts[0]), parts[1], parts[2], parts[3]
        if ts < start or ts > end + 1:
            continue
        try:
            c = float(cpu.strip("%"))
            mm = mib(mem.split("/")[0])
        except Exception:
            continue
        if f"lrbench-{app}-" in name:
            app_cpu.append(c)
            app_mem.append(mm)
            timeline.append((round(ts - start, 1), c, round(mm, 1)))
        elif "lrbench-mysql-" in name:
            db_cpu.append(c)
            db_mem.append(mm)
    idle = {}
    for line in (run / "idle.txt").read_text().splitlines():
        name, cpu, mem = line.split(",")
        if f"lrbench-{app}-" in name:
            idle = {"cpu": float(cpu.strip("%")), "mem_mib": round(mib(mem.split("/")[0]), 1)}
    avg = lambda v: round(sum(v) / len(v), 1) if v else None
    res = {
        "app": app,
        "profile": profile,
        "idle": idle,
        "requests_ok": total_ok,
        "requests_failed": total_fail,
        "dropped_iterations": int(dropped),
        "best_window_rps": round(ok[best] / 10, 1) if best is not None else None,
        "best_window_start_s": best * 10 if best is not None else None,
        "lat_window_rps": round(ok[lat_w] / 10, 1) if lat_w is not None else None,
        "p50": round(pct(dur[lat_w], 50), 1) if lat_w is not None else None,
        "p95": round(pct(dur[lat_w], 95), 1) if lat_w is not None else None,
        "p99": round(pct(dur[lat_w], 99), 1) if lat_w is not None else None,
        "cpu_avg": avg(app_cpu),
        "cpu_max": max(app_cpu) if app_cpu else None,
        "cpu_median": round(pct(app_cpu, 50), 1) if app_cpu else None,
        "cpu_p95": round(pct(app_cpu, 95), 1) if app_cpu else None,
        "mem_avg_mib": avg(app_mem),
        "mem_max_mib": round(max(app_mem), 1) if app_mem else None,
        "mysql_cpu_avg": avg(db_cpu),
        "mysql_cpu_max": max(db_cpu) if db_cpu else None,
        "samples": len(app_cpu),
    }
    if profile == "steady" and res["cpu_avg"] and res["lat_window_rps"]:
        # 1% de um núcleo = 10 ms de CPU por segundo
        res["cpu_ms_per_req"] = round(res["cpu_avg"] * 10 / 50, 2)
    if profile == "ramp":
        # RPS oferecido cresce ~linear; registra CPU/mem por minuto
        per_min = collections.defaultdict(list)
        for t, c, mm in timeline:
            per_min[int(t // 60)].append((c, mm))
        res["per_minute"] = [
            {"min": k, "cpu_avg": avg([c for c, _ in v]), "mem_max": round(max(m for _, m in v), 1),
             "ok_rps": round(sum(ok[w] for w in range(k * 6, k * 6 + 6)) / 60, 1),
             "fail": sum(fail[w] for w in range(k * 6, k * 6 + 6))}
            for k, v in sorted(per_min.items())
        ]
    return res


out = [analyze(r) for r in sorted(root.iterdir()) if r.is_dir() and (r / "end.txt").exists()]
print(json.dumps(out, indent=1, ensure_ascii=False))
