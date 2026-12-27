"""Count tasks-table downloads and DuckDB connections during a real lerobot/libero import."""
import sys, time, duckdb
import hflow.importers.lerobot as prep
calls = {"tasks.parquet downloads": 0, "duckdb connections": 0}
real_download, real_connect = prep._download_file, duckdb.connect
def download(repo_id, revision, filename, cache_dir):
    if filename == "meta/tasks.parquet": calls["tasks.parquet downloads"] += 1
    return real_download(repo_id, revision, filename, cache_dir)
def connect(*a, **k):
    calls["duckdb connections"] += 1
    return real_connect(*a, **k)
prep._download_file = download
duckdb.connect = connect
episodes = int(sys.argv[2])
start = time.monotonic()
uris = prep.import_lerobot_dataset(dataset_repo="lerobot/libero", revision="main", output_dir=sys.argv[1],
                                   camera_keys=("observation.images.image",), episode_index=list(range(episodes)))
from hflow.episode import Episode
tasks = []
for uri in uris:
    with Episode(uri.removeprefix("file://")) as e: tasks.append(e.metadata_records["episode/v1"]["task"])
print(f"{episodes} episodes in {time.monotonic() - start:.1f}s;", calls, "distinct tasks:", len(set(tasks)), "empty:", tasks.count(""))
