"""Run or resume both frozen Qwen replications sequentially, then analyze."""
from pathlib import Path
import run_300 as core
import run_replication
import analyze_replication

if __name__ == "__main__":
    root = Path("results/replication-v1")
    data = "data/replication_v1.json"
    plan = core.read(Path("data/replication_v1_manifest.json"))
    folders = []
    for size in ("3b", "7b"):
        if (core.sha(Path(data)) != plan["dataset_sha256"]
                or any(core.sha(Path(p)) != digest for p, digest in plan["files"].items())
                or run_replication.PROMPTS != plan["prompts"] or core.OPTIONS != plan["options"]):
            raise ValueError("The frozen inputs have changed")
        folder = str(root / ("qwen" + size))
        run_replication.main(["--dataset", data, "--model", "qwen2.5:" + size, "--output", folder])
        folders.append(folder)
    analyze_replication.main(folders + ["--dataset", data, "--output", str(root / "qwen-analysis.json")])
    print("Both runs and analysis complete.", flush=True)
