"""Runs hflow on public robot data: doctor on MCAP files, import + doctor on LeRobot v3 datasets. Writes logs to out/."""
import json, os, subprocess, sys, urllib.request
OUT = "out"; os.makedirs(OUT, exist_ok=True)
def hf(path):
    with urllib.request.urlopen(f"https://huggingface.co/api/{path}", timeout=60) as r: return json.load(r)
def run(name, cmd, timeout=900):
    try: p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired: out, code = "TIMEOUT", "timeout"
    else: out, code = p.stdout + "\n--- stderr ---\n" + p.stderr, p.returncode
    open(f"{OUT}/{name}.log", "w").write(f"$ {' '.join(cmd)}\nexit={code}\n{out}")
    print(f"{name}: exit={code}", flush=True)
    return code
# 1. MCAP files from Hugging Face datasets that hold .mcap files, up to 150 MB each.
mcaps = []
for d in hf("datasets?search=mcap&limit=40&sort=downloads"):
    try: files = hf(f"datasets/{d['id']}/tree/main?recursive=true")
    except Exception: continue
    for f in files:
        if f.get("type") == "file" and f["path"].endswith(".mcap") and f.get("size", 0) < 150_000_000:
            mcaps.append((d["id"], f["path"])); break
    if len(mcaps) >= 20: break
os.makedirs("mcap", exist_ok=True)
for i, (repo, path) in enumerate(mcaps):
    local = f"mcap/{i:02d}.mcap"
    try: urllib.request.urlretrieve(f"https://huggingface.co/datasets/{repo}/resolve/main/{path}", local)
    except Exception as e: print("download failed", repo, e); continue
    run(f"mcap_{i:02d}_{repo.replace('/', '__')}", ["uv", "run", "hflow", "doctor", local], 600)
# 2. LeRobot v3 datasets: import episode 0 with the first video feature, then doctor the result.
repos = [d["id"] for d in hf("datasets?author=lerobot&limit=100&sort=downloads")]
done = 0
for repo in repos:
    try:
        with urllib.request.urlopen(f"https://huggingface.co/datasets/{repo}/resolve/main/meta/info.json", timeout=60) as r: info = json.load(r)
    except Exception: continue
    if not str(info.get("codebase_version", "")).startswith("v3"): continue
    videos = [k for k, v in info.get("features", {}).items() if v.get("dtype") == "video"]
    if not videos: continue
    name = repo.replace("/", "__"); outdir = f"data/{name}"
    code = run(f"lerobot_{name}_import", ["uv", "run", "hflow", "import", "lerobot", "--repo", repo, "--revision", "main", "--camera", videos[0], "--episode-index", "0", "--output-dir", outdir], 1200)
    for root, _, fs in os.walk(f"{outdir}/landing"):
        for f in fs:
            if f.endswith(".mcap"): run(f"lerobot_{name}_doctor", ["uv", "run", "hflow", "doctor", os.path.join(root, f)], 600)
    done += 1
    if done >= 15: break
print("mcaps", len(mcaps), "lerobot", done)
