# SPDX-License-Identifier: Apache-2.0
import csv
from contextlib import contextmanager
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import __version__
from .core import audit
from .lerobot import load, write_inventory, digest
from .records import read
from .report import write_report


@contextmanager
def staging_directory(out):
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise ValueError("Output already exists. Choose a new report directory.")
    with TemporaryDirectory(dir=out.parent) as work:
        staging = Path(work) / "report"
        staging.mkdir()
        yield staging
        staging.rename(out)


def discover(args, parser):
    if args.run and (args.command != "audit" or args.input):
        parser.error("Use audit RUN or --input separately")
    if args.require_metrics and args.command != "audit":
        parser.error("--require-metrics applies to audit only")
    if args.command == "audit" and not args.input:
        root = args.run or Path(".")
        if not (root / "eval_info.json").is_file():
            parser.error(f"Expected {root / 'eval_info.json'}. Use --input FILE for a standalone audit.")
        args.input = root
        if not args.lengths and (root / "lengths.csv").is_file():
            args.lengths = root / "lengths.csv"
        if not args.scores and not args.latent:
            found = [root / n for n in ("scores.csv", "updates.csv") if (root / n).is_file()]
            if len(found) > 1:
                parser.error("Both scores.csv and updates.csv found. Choose --scores FILE.")
            if found:
                args.scores = found[0]
        if not args.output:
            args.output = root / "egooddball-report"
            i = 2
            while args.output.exists():
                args.output = root / f"egooddball-report-{i}"
                i += 1
        for key in ("input", "lengths", "scores", "latent"):
            if getattr(args, key):
                print(f"{key}: {getattr(args, key)}")
    args.output = args.output or Path("audit-report")


def main():
    import sys
    if sys.argv[1:2] == ["benchmark"]:
        from .suites import main as replay
        return replay(sys.argv[2:])
    parser = argparse.ArgumentParser(description="Offline robot failure monitor audit. Run egooddball benchmark --help for recorded suites.")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("command", choices=["demo", "audit", "lerobot"])
    parser.add_argument(
        "--input", type=Path, help="Rollout file, eval_info.json, or LeRobot directory"
    )
    parser.add_argument(
        "--lengths", type=Path, help="Measured lengths and splits for eval_info.json"
    )
    parser.add_argument(
        "--latent", type=Path, help="Forecast and observed vectors in JSONL"
    )
    parser.add_argument(
        "--outcomes", type=Path, help="LeRobot episode outcomes and split assignments"
    )
    parser.add_argument(
        "--scores", type=Path, help="LeRobot monitor arrivals in episode-local frames"
    )
    parser.add_argument("run", nargs="?", type=Path, help="audit RUN discovers eval_info.json, lengths.csv and scores.csv or updates.csv")
    parser.add_argument("--require-metrics", action="store_true", help="Exit 2 if only a template or unsupported full TEST metrics are available")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--landmarks", type=float, nargs="+", default=[0.25, 0.5, 0.75])
    parser.add_argument("--profiles", type=Path, help="Monitor comparison JSON")
    parser.add_argument("--quantile", type=float)
    parser.add_argument(
        "--clock-stride",
        type=int,
        help="Assumed fixed sampling interval for metadata-only logs",
    )
    parser.add_argument("--quantile-method", choices=["higher", "linear"])
    parser.add_argument("--draws", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    discover(args, parser)
    if args.command == "audit" and args.input and args.input.is_dir():
        args.input = args.input / "eval_info.json"
    post = (
        args.command == "audit" and args.input and args.input.name == "eval_info.json"
    )
    if (args.lengths or args.latent) and not post:
        parser.error("--lengths and --latent require audit --input eval_info.json")
    if args.latent and args.scores:
        parser.error("Choose either --scores or --latent")
    if post and args.outcomes:
        parser.error("eval_info.json supplies outcomes")
    if post and args.profiles and not (args.scores or args.latent):
        parser.error("Profiles require score updates")
    if args.profiles and (
        args.quantile is not None
        or args.quantile_method
        or args.clock_stride is not None
        or (args.command == "lerobot" and not args.scores)
    ):
        parser.error(
            "Profiles require scores and specify their own calibration and clock"
        )
    if args.quantile is None:
        args.quantile = 0.95
    args.quantile_method = args.quantile_method or "higher"
    if (args.command != "demo") != bool(args.input):
        parser.error(
            "Use lerobot --input ROOT, audit --input FILE, or demo without --input"
        )
    if (
        not 0 < args.quantile < 1
        or args.draws < 0
        or not all(0 < x < 1 for x in args.landmarks)
    ):
        parser.error(
            "Quantile and landmarks must be in (0,1); draws must be nonnegative"
        )
    if (args.outcomes or args.scores) and args.command != "lerobot" and not post:
        parser.error("--outcomes and --scores require lerobot")
    if (
        args.command == "lerobot"
        and not args.outcomes
        and (args.scores or args.clock_stride is not None)
    ):
        parser.error("--outcomes is required to compute LeRobot metrics")
    source = args.input or Path(__file__).with_name("demo.csv")
    out = args.output
    manifest = None
    try:
        synthetic = args.synthetic or not args.input
        if post:
            from .posteval import load_eval, template

            eps, manifest, loaded = load_eval(
                source, args.lengths, args.scores, args.latent
            )
            synthetic |= manifest["synthetic"]
            manifest["synthetic"] = synthetic
            if loaded is None:
                if args.clock_stride is not None:
                    raise ValueError("Missing measured lengths")
                with staging_directory(out) as stage:
                    template(stage / "lengths.csv", eps)
                print(
                    f"No metrics computed. Fill {out/'lengths.csv'} with actual decision counts and splits, then rerun with --lengths and a new output directory."
                )
                if args.require_metrics:
                    parser.error("Template only. No measured episode lengths.")
                return
            tasks, streams = loaded
            fingerprint = hashlib.sha256(
                json.dumps(manifest, sort_keys=True).encode()
            ).hexdigest()
        elif args.command == "lerobot":
            entries, manifest, loaded = load(source, args.outcomes, args.scores)
            synthetic |= manifest["synthetic"]
            manifest["synthetic"] = synthetic
            if loaded is None:
                with staging_directory(out) as stage:
                    write_inventory(stage, entries, manifest)
                print(
                    f"{manifest['episodes']} episodes, {manifest['frames']} frames. Open {out / 'inventory.html'}. No outcomes supplied. Fill {out / 'outcomes.csv'} before auditing."
                )
                return
            tasks, streams = loaded
            fingerprint = hashlib.sha256(
                json.dumps(manifest, sort_keys=True).encode()
            ).hexdigest()
        else:
            fingerprint = digest(source)
            synthetic |= fingerprint == digest(Path(__file__).with_name("demo.csv"))
            if source.suffix.lower() == ".json":
                meta = json.loads(source.read_text(encoding="utf-8-sig"))
                synthetic |= isinstance(meta, dict) and meta.get("synthetic") is True
            tasks, streams = read(source)
        if post and args.scores and not streams:
            raise ValueError("Expected score or score_NAME columns")
        if args.profiles and args.require_metrics:
            raise ValueError("Use benchmark.json for profile runs. --require-metrics is for the common pipeline.")
        if args.profiles:
            from .benchmark import benchmark
            from .page import render

            def unique(pairs):
                if len(dict(pairs)) != len(pairs):
                    raise ValueError("Duplicate profile key")
                return dict(pairs)

            plan = json.loads(
                args.profiles.read_text(encoding="utf-8"), object_pairs_hook=unique
            )
            data = dict(
                version=__version__,
                synthetic=synthetic,
                sha256=fingerprint,
                profiles_sha256=digest(args.profiles),
                plan=plan,
                lerobot=manifest,
                seed=args.seed,
                draws=args.draws,
                landmarks=args.landmarks,
                tasks=benchmark(
                    tasks, streams, plan, args.landmarks, args.draws, args.seed
                ),
            )
            with staging_directory(out) as stage:
                render(stage, data)
            print(out / "index.html")
            return
        summary = dict(
            version=__version__,
            synthetic=synthetic,
            sha256=fingerprint,
            quantile=args.quantile,
            draws=args.draws,
            seed=args.seed,
            landmarks=args.landmarks,
            quantile_method=args.quantile_method,
            clock_stride=args.clock_stride,
            pipeline="paired-grid-max-strict"
            if streams
            else ("fixed-grid-clock" if args.clock_stride else "length-only"),
            tasks=audit(
                tasks,
                streams,
                args.landmarks,
                args.quantile,
                args.draws,
                args.seed,
                args.clock_stride,
                args.quantile_method,
            ),
        )
        if manifest:
            summary["evaluation" if post else "lerobot"] = manifest
        with staging_directory(out) as stage:
            write_report(stage, summary)
        print("SYNTHETIC DEMO" if synthetic else "LOCAL AUDIT")
        for task, result in summary["tasks"].items():
            ceiling = result["ceiling"]
            if ceiling is None:
                print(f"{task}: insufficient TEST outcome support")
                continue
            print(f"{task}: best retrospective length-only bAcc {ceiling:.3f}")
            for name, m in result.get("full", {}).get("metrics", {}).items():
                delta = "" if name == "clock" else f" (vs clock {m['delta_bacc']:+.3f})"
                print(f"  {name}: {m['bacc']:.3f}{delta}")
        print(out / "audit_report.html")
        if args.require_metrics and any(r["ceiling"] is None for r in summary["tasks"].values()):
            parser.error("At least one task has only one TEST outcome. See report.")
    except (OSError, ValueError, TypeError, KeyError, csv.Error, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
