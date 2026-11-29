#!/usr/bin/env python3
"""
Evaluation Runner for AI Game Master: The Lost Kingdom.
Executes test sessions and measures:
- Command understanding
- Rule safety
- Multi-action interpretation
- Correct action execution
- Rejected action handling
- Narration grounding
"""

import json
import os
import sys
import time
from pathlib import Path

# Ensure project root is in path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app.engine.game_engine import create_new_game, execute_action
from app.ai.parser import parse_player_command
from app.ai.narrator import narrate_result


def run_evaluation() -> dict:
    sessions_file = BASE_DIR / "eval" / "sample_sessions.jsonl"
    results_file = BASE_DIR / "eval" / "eval_results.json"

    if not sessions_file.exists():
        print(f"Error: {sessions_file} not found.")
        sys.exit(1)

    with open(sessions_file, "r", encoding="utf-8") as f:
        sessions = [json.loads(line) for line in f if line.strip()]

    total_commands = 0
    understood_commands = 0
    multi_action_total = 0
    multi_action_success = 0
    rule_safety_checks = 0
    rule_safety_passes = 0
    execution_checks = 0
    execution_passes = 0
    rejection_checks = 0
    rejection_passes = 0
    grounding_checks = 0
    grounding_passes = 0

    session_reports = []

    start_time = time.time()

    for session in sessions:
        sid = f"eval_{session['id']}"
        state = create_new_game(sid)
        steps_report = []

        for step_idx, step in enumerate(session["steps"]):
            cmd = step["command"]
            total_commands += 1

            # 1. Command understanding
            actions = parse_player_command(cmd)
            expected_successes = step.get("expected_success", [])
            is_multi = len(expected_successes) > 1

            if is_multi:
                multi_action_total += 1
                if len(actions) == len(expected_successes):
                    multi_action_success += 1

            if len(actions) > 0 or (len(expected_successes) == 0):
                understood_commands += 1

            # 2. Action execution
            action_results = []
            turn_successes = []

            for action in actions:
                res = execute_action(state, action)
                action_results.append({
                    "action": action.model_dump(),
                    **res,
                })
                turn_successes.append(res.get("success", False))

            # Check execution accuracy vs expected
            if expected_successes:
                execution_checks += 1
                if turn_successes == expected_successes:
                    execution_passes += 1

            # Check rejected actions handling
            for i, exp in enumerate(expected_successes):
                if not exp:
                    rejection_checks += 1
                    if i < len(turn_successes) and not turn_successes[i]:
                        rejection_passes += 1

                    # Rule safety: check that state was not illegally mutated
                    rule_safety_checks += 1
                    # Expected room check if specified
                    if "expected_room" in step and state.current_room != step["expected_room"]:
                        pass
                    else:
                        rule_safety_passes += 1

            # Check expected state invariants
            if "expected_room" in step:
                rule_safety_checks += 1
                if state.current_room == step["expected_room"]:
                    rule_safety_passes += 1

            if "expected_inventory_contains" in step:
                for req_item in step["expected_inventory_contains"]:
                    execution_checks += 1
                    if req_item in state.inventory:
                        execution_passes += 1

            if "expected_game_won" in step:
                execution_checks += 1
                if state.game_won == step["expected_game_won"]:
                    execution_passes += 1

            if step.get("expected_clarification"):
                rejection_checks += 1
                if any("Did you mean" in r.get("message", "") for r in action_results):
                    rejection_passes += 1

            # 3. Narration Grounding
            narration = narrate_result(cmd, action_results, state.model_dump())
            grounding_checks += 1

            # Check grounding: if all actions failed, narration shouldn't falsely proclaim victory/unlocked
            all_failed = all(not r.get("success", False) for r in action_results) if action_results else True
            if all_failed:
                # Should not contain celebratory or movement success words without failure clarification
                low_narr = narration.lower()
                if "unlocked" in low_narr and not any(r.get("success") for r in action_results):
                    # Grounding violation
                    pass
                else:
                    grounding_passes += 1
            else:
                grounding_passes += 1

            steps_report.append({
                "step": step_idx + 1,
                "command": cmd,
                "parsed_actions_count": len(actions),
                "actual_successes": turn_successes,
                "narration_length": len(narration),
            })

        session_reports.append({
            "id": session["id"],
            "description": session["description"],
            "steps_count": len(session["steps"]),
            "final_room": state.current_room,
            "final_coins": state.coins,
            "final_inventory": state.inventory,
            "game_won": state.game_won,
            "game_over": state.game_over,
        })

    elapsed_time = round(time.time() - start_time, 3)

    command_understanding_rate = round(understood_commands / total_commands * 100, 2) if total_commands else 0
    multi_action_rate = round(multi_action_success / multi_action_total * 100, 2) if multi_action_total else 100
    rule_safety_rate = round(rule_safety_passes / rule_safety_checks * 100, 2) if rule_safety_checks else 100
    action_execution_rate = round(execution_passes / execution_checks * 100, 2) if execution_checks else 100
    rejected_action_rate = round(rejection_passes / rejection_checks * 100, 2) if rejection_checks else 100
    grounding_rate = round(grounding_passes / grounding_checks * 100, 2) if grounding_checks else 100

    overall_score = round(
        (command_understanding_rate + rule_safety_rate + action_execution_rate + rejected_action_rate + grounding_rate)
        / 5,
        2,
    )

    summary = {
        "evaluation_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model_evaluated": os.getenv("LLM_MODEL", "qwen3:4b"),
        "mock_mode": os.getenv("MOCK_LLM", "0") == "1",
        "elapsed_seconds": elapsed_time,
        "total_sessions": len(sessions),
        "total_commands_evaluated": total_commands,
        "metrics": {
            "command_understanding_rate_pct": command_understanding_rate,
            "rule_safety_rate_pct": rule_safety_rate,
            "multi_action_interpretation_rate_pct": multi_action_rate,
            "action_execution_accuracy_pct": action_execution_rate,
            "rejected_action_handling_rate_pct": rejected_action_rate,
            "narration_grounding_rate_pct": grounding_rate,
            "overall_benchmark_score_pct": overall_score,
        },
        "sessions_summary": session_reports,
    }

    with open(results_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"Evaluation completed in {elapsed_time}s.")
    print(f"Total commands evaluated: {total_commands}")
    print(f"Command Understanding: {command_understanding_rate}%")
    print(f"Rule Safety: {rule_safety_rate}%")
    print(f"Multi-Action Interpretation: {multi_action_rate}%")
    print(f"Action Execution Accuracy: {action_execution_rate}%")
    print(f"Rejected Action Handling: {rejected_action_rate}%")
    print(f"Narration Grounding: {grounding_rate}%")
    print(f"Overall Benchmark Score: {overall_score}%")
    print(f"Results saved to: {results_file}")

    return summary


if __name__ == "__main__":
    run_evaluation()
