"""Community LeRobot v3 datasets: import first+last episode with every video camera, then verify + doctor."""
import json, os, subprocess, urllib.request
OUT = "out"; os.makedirs(OUT, exist_ok=True)
def get(url):
    with urllib.request.urlopen(url, timeout=60) as r: return json.load(r)
def run(name, cmd, timeout=900):
    try: p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired: out, code = "TIMEOUT", "timeout"
    else: out, code = p.stdout + "\n--- stderr ---\n" + p.stderr, p.returncode
    open(f"{OUT}/{name}.log", "w").write(f"$ {' '.join(cmd)}\nexit={code}\n{out}")
    print(f"{name}: exit={code}", flush=True)
    return code
seen, repos = set(), []
skip = set(open(".github/realdata/done.txt").read().split())
for page in ("datasets?filter=LeRobot&sort=likes&limit=500", "datasets?filter=LeRobot&sort=downloads&limit=1000"):
    for d in get("https://huggingface.co/api/" + page):
        if d["id"] not in seen and d["id"] not in skip: seen.add(d["id"]); repos.append(d["id"])
done = 0
for repo in repos:
    try: info = get(f"https://huggingface.co/datasets/{repo}/resolve/main/meta/info.json")
    except Exception: continue
    if not str(info.get("codebase_version", "")).startswith("v3"): continue
    videos = [k for k, v in info.get("features", {}).items() if v.get("dtype") == "video"]
    total = int(info.get("total_episodes") or 0)
    if not videos or total < 1: continue
    name = repo.replace("/", "__"); outdir = f"data/{name}"
    cmd = ["uv", "run", "hflow", "import", "lerobot", "--repo", repo, "--revision", "main", "--output-dir", outdir, "--episode-index", "0"]
    if total > 2: cmd += ["--episode-index", str(total // 2)]
    if total > 1: cmd += ["--episode-index", str(total - 1)]
    for v in videos: cmd += ["--camera", v]
    code = run(f"{done:02d}_{name}_import", cmd, 1200)
    if code == 0:
        run(f"{done:02d}_{name}_verify", ["uv", "run", "hflow", "verify", "lerobot-import", outdir], 600)
        files = [os.path.join(r, f) for r, _, fs in os.walk(f"{outdir}/landing") for f in fs if f.endswith(".mcap")]
        if files: run(f"{done:02d}_{name}_doctor", ["uv", "run", "hflow", "doctor", *files], 600)
    subprocess.run(["rm", "-rf", outdir, os.path.expanduser("~/.cache/huggingface")])
    done += 1
    if done >= 40: break
print("datasets", done)
