import subprocess, statistics, json, sys, os

ENGINES = {
    "rust": "/root/btbench/rust/target/release/bench-ui",
    "blood": "/root/btbench/blood/bench",
    "mfl": "/root/mbench/mfl-bench",
}
SCENES = ["blank", "label", "block", "paragraph", "table", "chart", "canvas", "sparkline"]
SIZES = [(80, 24), (120, 40)]
TRIALS = 21  # >=20 alternating runs
CPU = sys.argv[1] if len(sys.argv) > 1 else "2"

def run(binary, scene, w, h):
    out = subprocess.check_output(["taskset", "-c", CPU, binary, scene, str(w), str(h), "300", "20", "time"])
    return int(out.split(b"\n", 1)[0])

results = {}
for w, h in SIZES:
    for scene in SCENES:
        key = f"{scene}-{w}x{h}"
        ns = {e: [] for e in ENGINES}
        order = list(ENGINES)
        for t in range(TRIALS):
            for e in order:
                try:
                    ns[e].append(run(ENGINES[e], scene, w, h))
                except Exception as ex:
                    ns[e].append(-1)
            order = order[1:] + order[:1]
        med = {e: statistics.median(v) / 300 / 1000 for e, v in ns.items()}
        results[key] = {
            "us_per_frame": {e: round(m, 3) for e, m in med.items()},
            "ratio_blood_mfl": round(med["blood"] / med["mfl"], 3) if med["mfl"] > 0 else None,
            "raw": ns,
        }
        print(key, {e: round(m,1) for e,m in med.items()}, "blood/mfl:", results[key]["ratio_blood_mfl"], flush=True)

json.dump(results, open("/root/mbench/race-results.json", "w"), indent=1)
print("SAVED /root/mbench/race-results.json")
