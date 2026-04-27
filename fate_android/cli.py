"""Command-line helpers for inspecting checkpoints and building tools."""

from __future__ import annotations

import argparse
import json
import os

from fate_android.failure_collector import FailureCollector
from fate_android.llm import QwenTextLlm
from fate_android.runner import FateAndroidPipeline


def _cmd_inspect(args: argparse.Namespace) -> int:
  collector = FailureCollector(tail_steps=args.tail_steps)
  failed_samples = collector.collect_from_checkpoint_dir(args.checkpoint_dir)
  successful_samples = collector.collect_from_checkpoint_dir(
      args.checkpoint_dir, include_success=True
  )
  success_count = max(0, len(successful_samples) - len(failed_samples))

  print(f"checkpoint_dir={args.checkpoint_dir}")
  print(f"total_episodes={len(successful_samples)}")
  print(f"failed_episodes={len(failed_samples)}")
  print(f"successful_episodes={success_count}")

  if failed_samples:
    preview = failed_samples[0].to_dict()
    print("first_failed_sample=")
    print(json.dumps(preview, ensure_ascii=True, indent=2, default=str))
  return 0


def _cmd_build(args: argparse.Namespace) -> int:
  llm = QwenTextLlm(
      model_name=args.model_name,
      temperature=args.temperature,
  )
  pipeline = FateAndroidPipeline(
      llm=llm,
      workspace_dir=args.workspace_dir,
      collector=FailureCollector(tail_steps=args.tail_steps),
  )
  results = pipeline.synthesize_from_checkpoint_dir(
      args.checkpoint_dir,
      max_samples=args.max_samples,
  )
  print(f"checkpoint_dir={args.checkpoint_dir}")
  print(f"workspace_dir={args.workspace_dir}")
  print(f"processed_failures={len(results)}")
  accepted = [result for result in results if result.audit_result.accepted]
  print(f"accepted_tools={len(accepted)}")
  for result in results:
    print("---")
    print(f"task_id={result.failure_sample.task_id}")
    print(f"tool_name={result.candidate.tool_name}")
    print(f"accepted={result.audit_result.accepted}")
    if result.written_file:
      print(f"written_file={result.written_file}")
    if result.audit_result.errors:
      print("errors=")
      for error in result.audit_result.errors:
        print(f"  - {error}")
  return 0


def build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="FATE Android tool synthesis CLI.")
  subparsers = parser.add_subparsers(dest="command", required=True)

  inspect_parser = subparsers.add_parser("inspect", help="Inspect checkpoint episodes.")
  inspect_parser.add_argument("checkpoint_dir", help="AndroidWorld checkpoint directory.")
  inspect_parser.add_argument("--tail-steps", type=int, default=6)
  inspect_parser.set_defaults(func=_cmd_inspect)

  build_parser = subparsers.add_parser("build", help="Build tools from failed episodes.")
  build_parser.add_argument("checkpoint_dir", help="AndroidWorld checkpoint directory.")
  build_parser.add_argument(
      "--workspace-dir",
      default=os.path.join("output", "fate_build"),
      help="Directory where generated tools and registry are written.",
  )
  build_parser.add_argument("--tail-steps", type=int, default=6)
  build_parser.add_argument("--max-samples", type=int, default=1)
  build_parser.add_argument("--model-name", default="qwen-turbo")
  build_parser.add_argument("--temperature", type=float, default=0.0)
  build_parser.set_defaults(func=_cmd_build)
  return parser


def main() -> int:
  parser = build_parser()
  args = parser.parse_args()
  return int(args.func(args))


if __name__ == "__main__":
  raise SystemExit(main())
