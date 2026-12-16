"""Verify Qwen replication from local logs only, including resumed segments."""
from pathlib import Path
from run_replication import core, prepare, run_item
from verify_four_runs import Offline, read_rows
import analyze_replication

root = Path("results/replication-v1")
dataset = Path("data/replication_v1.json")


def verify(name):
    folder = root / name
    plan = core.read(Path("data/replication_v1_manifest.json"))
    study = core.read(folder / "study_manifest.json")
    manifest = core.read(folder / "manifest.json")
    if manifest["status"] != "complete" or core.sha(dataset) != plan["dataset_sha256"]:
        raise ValueError(f"{name}: incomplete run or changed dataset")
    for path, digest in {**plan["files"], **study["code_sha256"]}.items():
        if core.sha(Path(path)) != digest:
            raise ValueError(f"Changed file {path}")
    model = {"qwen3b":"qwen2.5:3b", "qwen7b":"qwen2.5:7b", "phi-mini":"phi4-mini:3.8b"}[name]
    original = core.read(Path("results/followup-main-v1") / name / "study_manifest.json")
    if (study["model"] != model or study["options"] != plan["options"]
            or study["prompts"] != plan["prompts"]
            or study["models"][model]["digest"] != original["models"][model]["digest"]):
        raise ValueError(f"{name}: unexpected model or settings")
    runner = Offline(folder, model)
    for item in prepare(core.read(dataset)):
        run_item(runner, item)
    records = read_rows(folder / "records.jsonl")
    eligible = sum(r["answer"] == r["correct"] for r in records if r["record_type"] == "baseline")
    if not (runner.saved_records == records and runner.count == len(runner.saved)
            == manifest["calls"] == plan["n"] + 100 * eligible):
        raise ValueError(f"{name}: offline replay mismatch")
    return dict(calls=runner.count, records=len(records), initially_correct=eligible,
                runtime=study["runtime"], original_runtime=original["runtime"],
                digest=study["models"][model]["digest"], calls_sha256=core.sha(folder / "calls.jsonl"))


if __name__ == "__main__":
    verified = {name: verify(name) for name in ("qwen3b", "qwen7b")}
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        check = Path(tmp) / "replay.json"
        analyze_replication.main([str(root / name) for name in verified] +
                                 ["--dataset", str(dataset), "--output", str(check)])
        if core.read(check) != core.read(root / "qwen-analysis.json"):
            raise ValueError("Analysis mismatch")
    core.atomic(root / "qwen-verification.json", verified)
    print(verified)
