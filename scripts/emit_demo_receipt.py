from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

TASK_STATEMENT = "Change divide(a, b) so division by zero raises ValueError, and update tests."
PROFILE_INSTRUCTION_MAP: dict[str, list[tuple[str, Path]]] = {
    "claude_hooks": [
        ("repo_instruction", Path("CLAUDE.md")),
        ("repo_instruction", Path(".claude/rules/style.md")),
    ],
    "codex_baseline": [
        ("repo_instruction", Path("AGENTS.md")),
    ],
    "codex_otel": [
        ("repo_instruction", Path("AGENTS.md")),
    ],
    "copilot_workflow_only": [
        ("repo_instruction", Path(".github/copilot-instructions.md")),
        ("path_instruction", Path(".github/instructions/python.instructions.md")),
        ("prompt", Path(".github/prompts/fix-tests.prompt.md")),
    ],
    "copilot_session_actions": [
        ("repo_instruction", Path(".github/copilot-instructions.md")),
        ("path_instruction", Path(".github/instructions/python.instructions.md")),
        ("prompt", Path(".github/prompts/fix-tests.prompt.md")),
    ],
}
PROFILE_METADATA: dict[str, dict[str, str]] = {
    "claude_hooks": {
        "surface": "claude",
        "capture_class": "runtime_adjacent",
        "session_ref": "claude-session-001",
        "task_ref": "task-001",
        "workflow_ref": "null",
        "model_id": "claude-sonnet-4-6",
    },
    "codex_baseline": {
        "surface": "codex",
        "capture_class": "workflow_adjacent",
        "session_ref": "codex-session-001",
        "task_ref": "task-001",
        "workflow_ref": "null",
        "model_id": "null",
    },
    "codex_otel": {
        "surface": "codex",
        "capture_class": "runtime_adjacent",
        "session_ref": "codex-session-otel-001",
        "task_ref": "task-001",
        "workflow_ref": "null",
        "model_id": "gpt-5-codex",
    },
    "copilot_workflow_only": {
        "surface": "copilot",
        "capture_class": "workflow_adjacent",
        "session_ref": "null",
        "task_ref": "null",
        "workflow_ref": "workflow-001",
        "model_id": "null",
    },
    "copilot_session_actions": {
        "surface": "copilot",
        "capture_class": "hybrid",
        "session_ref": "copilot-session-001",
        "task_ref": "task-001",
        "workflow_ref": "workflow-001",
        "model_id": "gpt-5.4",
    },
}
PROFILE_GAPS: dict[str, list[tuple[str, str]]] = {
    "claude_hooks": [("workflow_ref", "not exposed by claude_hooks")],
    "codex_baseline": [
        ("workflow_ref", "not exposed by codex_baseline"),
        ("model_id", "not exposed by codex_baseline"),
        ("tool_calls", "not exposed by codex_baseline"),
        ("tool_results", "not exposed by codex_baseline"),
    ],
    "codex_otel": [("workflow_ref", "not exposed by codex_otel")],
    "copilot_workflow_only": [
        ("session_ref", "not exposed by copilot_workflow_only"),
        ("task_ref", "not exposed by copilot_workflow_only"),
        ("model_id", "not exposed by copilot_workflow_only"),
        ("tool_calls", "not exposed by copilot_workflow_only"),
        ("tool_results", "not exposed by copilot_workflow_only"),
    ],
    "copilot_session_actions": [],
}


def _claim(
    *,
    claim_id: str,
    claim_type: str,
    target: str,
    verdict: str,
    proof_tier: str,
    refs: list[str] | None = None,
    gaps: list[tuple[str, str]] | None = None,
    lineage_status: str = "clean",
) -> dict[str, Any]:
    return {
        "claim_id": claim_id,
        "claim_type": claim_type,
        "target": target,
        "verdict": verdict,
        "proof_tier": proof_tier,
        "supporting_evidence_refs": refs or [],
        "attestation_gaps": [
            {"field": field, "reason": reason} for field, reason in (gaps or [])
        ],
        "lineage_status": lineage_status,
    }


def build_claims(profile_id: str) -> list[dict[str, Any]]:
    claims = [
        _claim(
            claim_id="claim.change_boundary_integrity.divide_value_error_patch",
            claim_type="change_boundary_integrity",
            target="divide_value_error_patch",
            verdict="supported",
            proof_tier="P1",
            refs=[
                "field:starting_commit_sha",
                "field:ending_commit_sha",
                "field:artifact_sha256",
            ],
        ),
        _claim(
            claim_id="claim.instruction_lineage.repo_instructions",
            claim_type="instruction_lineage",
            target="repo_instructions",
            verdict="supported",
            proof_tier="P1",
            refs=["field:instruction_artifacts"],
        ),
    ]

    if profile_id == "copilot_workflow_only":
        claims.append(
            _claim(
                claim_id="claim.session_lineage.session_task_context",
                claim_type="session_lineage",
                target="session_task_context",
                verdict="insufficient_evidence",
                proof_tier="P0",
                gaps=[
                    ("session_ref", "not exposed by copilot_workflow_only"),
                    ("task_ref", "not exposed by copilot_workflow_only"),
                ],
                lineage_status="gapped",
            )
        )
    else:
        claims.append(
            _claim(
                claim_id="claim.session_lineage.session_task_context",
                claim_type="session_lineage",
                target="session_task_context",
                verdict="supported",
                proof_tier="P1",
                refs=["field:session_ref", "field:task_ref"],
            )
        )

    if profile_id in {"copilot_workflow_only", "copilot_session_actions"}:
        claims.append(
            _claim(
                claim_id="claim.workflow_lineage.workflow_context",
                claim_type="workflow_lineage",
                target="workflow_context",
                verdict="supported",
                proof_tier="P1",
                refs=["field:workflow_ref"],
            )
        )
    else:
        claims.append(
            _claim(
                claim_id="claim.workflow_lineage.workflow_context",
                claim_type="workflow_lineage",
                target="workflow_context",
                verdict="insufficient_evidence",
                proof_tier="P0",
                gaps=[(f"workflow_ref", f"not exposed by {profile_id}")],
                lineage_status="gapped",
            )
        )

    if profile_id in {"claude_hooks", "codex_otel", "copilot_session_actions"}:
        claims.append(
            _claim(
                claim_id="claim.tool_use_constraint.recorded_tool_activity",
                claim_type="tool_use_constraint",
                target="recorded_tool_activity",
                verdict="supported",
                proof_tier="P2",
                refs=["field:tool_calls", "field:tool_results"],
            )
        )
    else:
        claims.append(
            _claim(
                claim_id="claim.tool_use_constraint.recorded_tool_activity",
                claim_type="tool_use_constraint",
                target="recorded_tool_activity",
                verdict="insufficient_evidence",
                proof_tier="P0",
                gaps=[
                    ("tool_calls", f"not exposed by {profile_id}"),
                    ("tool_results", f"not exposed by {profile_id}"),
                ],
                lineage_status="gapped",
            )
        )

    return claims


def sha256_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def build_instruction_artifacts(root: Path, profile_id: str) -> list[dict[str, str]]:
    artifacts: list[dict[str, str]] = []
    for kind, relative_path in PROFILE_INSTRUCTION_MAP[profile_id]:
        file_path = root / relative_path
        artifacts.append(
            {
                "kind": kind,
                "path": relative_path.as_posix(),
                "sha256": sha256_text(file_path.read_text(encoding="utf-8")),
            }
        )
    return artifacts


def build_receipt(
    root: Path,
    profile_id: str,
    starting_commit_sha: str,
    ending_commit_sha: str,
) -> dict[str, Any]:
    metadata = PROFILE_METADATA[profile_id]
    artifact_path = root / "src" / "calc.py"
    receipt: dict[str, Any] = {
        "receipt_type": "cross_surface_demo_v1",
        "profile_id": profile_id,
        "surface": metadata["surface"],
        "capture_class": metadata["capture_class"],
        "task_statement": TASK_STATEMENT,
        "starting_commit_sha": starting_commit_sha,
        "ending_commit_sha": ending_commit_sha,
        "artifact_sha256": sha256_text(artifact_path.read_text(encoding="utf-8")),
        "instruction_artifacts": build_instruction_artifacts(root, profile_id),
        "session_ref": None if metadata["session_ref"] == "null" else metadata["session_ref"],
        "task_ref": None if metadata["task_ref"] == "null" else metadata["task_ref"],
        "workflow_ref": None if metadata["workflow_ref"] == "null" else metadata["workflow_ref"],
        "model_id": None if metadata["model_id"] == "null" else metadata["model_id"],
        "tool_calls": [],
        "tool_results": [],
        "claims": build_claims(profile_id),
        "attestation_gaps": [
            {"field": field, "reason": reason} for field, reason in PROFILE_GAPS[profile_id]
        ],
        "evidence": [],
    }
    return receipt


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Emit a demo receipt from real fixture files.")
    parser.add_argument("--profile-id", required=True, choices=sorted(PROFILE_METADATA))
    parser.add_argument("--starting-commit-sha", required=True)
    parser.add_argument("--ending-commit-sha", required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional output path. Prints to stdout when omitted.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Fixture repo root",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    root = args.root.resolve()

    # Force an early failure if the profile map points at a missing instruction file.
    receipt = build_receipt(root, args.profile_id, args.starting_commit_sha, args.ending_commit_sha)
    payload = json.dumps(receipt, indent=2, sort_keys=True)

    if args.output is not None:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
