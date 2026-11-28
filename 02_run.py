# 02_run.py - send scenarios to Claude one by one and save the answers.
#
# Usage:
#   python 02_run.py --prompt A --set development --preview     (sends nothing)
#   python 02_run.py --prompt A --set development
#   python 02_run.py --prompt A --set holdout --confirm-holdout
#
# Rules built in:
#   - The correct label is never read into the results file.
#   - Each answer is written to disk the moment it arrives.
#   - A failed scenario is not saved, so re-running sends only the missing ones.
#   - The holdout set runs only with --confirm-holdout.
#   - The API key is read from ANTHROPIC_API_KEY and never printed or saved.
import argparse
import csv
import os
import sys
from datetime import datetime, timezone

MODEL = "claude-sonnet-5-5"
MAX_TOKENS = 4000 # temperature is deliberately not set, so every run uses the same settings
SCENARIOS_FILE = "scenarios.csv"
RESULT_FIELDS = ["id", "prompt", "model", "answer", "input_tokens", "output_tokens", "stop_reason", "timestamp"]

sys.stdout.reconfigure(encoding="utf-8")


def parse_args():
    p = argparse.ArgumentParser(description="Send scenarios to Claude and save the answers.")
    p.add_argument("--prompt", required=True, help="instruction letter, e.g. A or B (reads prompts/prompt_<letter>.txt)")
    p.add_argument("--set", dest="split", required=True, choices=["development", "holdout"])
    p.add_argument("--confirm-holdout", action="store_true", help="required to actually run the holdout set")
    p.add_argument("--preview", action="store_true", help="show what would be sent; send nothing")
    return p.parse_args()


def load_scenarios(split):
    # Only id, scenario and split are kept; the label column is never used.
    with open(SCENARIOS_FILE, encoding="utf-8", newline="") as f:
        return [{"id": r["id"], "scenario": r["scenario"]} for r in csv.DictReader(f) if r["split"] == split]


def load_done_ids(path):
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8", newline="") as f:
        return {r["id"] for r in csv.DictReader(f)}


def append_row(path, row):
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        if is_new:
            w.writeheader()
        w.writerow(row)
        f.flush()
        os.fsync(f.fileno())  # make sure it is on disk before moving on


def main():
    args = parse_args()
    prompt_path = os.path.join("prompts", f"prompt_{args.prompt}.txt")
    if not os.path.exists(prompt_path):
        sys.exit(f"Instruction file not found: {prompt_path}")
    with open(prompt_path, encoding="utf-8") as f:
        instruction = f.read().strip()

    if args.split == "holdout" and not args.preview and not args.confirm_holdout:
        sys.exit("Refusing to run the holdout set. It is run once, at the end. "
                 "If you are sure, add --confirm-holdout.")

    scenarios = load_scenarios(args.split)
    os.makedirs("results", exist_ok=True)
    out_path = os.path.join("results", f"results_prompt_{args.prompt}_{args.split}.csv")
    done = load_done_ids(out_path)
    pending = [s for s in scenarios if s["id"] not in done]

    def build_message(s):
        return f"{instruction}\n\n{s['scenario']}"

    if args.preview:
        print(f"PREVIEW - nothing is sent. Model: {MODEL}, max_tokens: {MAX_TOKENS}, no temperature set.")
        print(f"Set: {args.split} ({len(scenarios)} scenarios), already answered: {len(done)}, "
              f"would send: {len(pending)}")
        print(f"Results file: {out_path}")
        if pending:
            print(f"\n--- Message for first scenario to send ({pending[0]['id']}) ---")
            print(build_message(pending[0]))
            print("--- end ---")
        return

    if not pending:
        print(f"Nothing to send: all {len(scenarios)} scenarios already have an answer in {out_path}.")
        return
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set.")

    import anthropic
    client = anthropic.Anthropic()  # reads the key from the environment

    ok = failed = 0
    for s in pending:
        try:
            msg = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                messages=[{"role": "user", "content": build_message(s)}],
            )
            answer = "".join(b.text for b in msg.content if b.type == "text")
            if not answer.strip():
                raise ValueError("empty answer")
            append_row(out_path, {
                "id": s["id"],
                "prompt": args.prompt,
                "model": MODEL,
                "answer": answer,
                "input_tokens": msg.usage.input_tokens,
                "output_tokens": msg.usage.output_tokens,
                "stop_reason": msg.stop_reason,
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            })
            ok += 1
            print(f"{s['id']}: saved")
        except Exception as e:  # nothing is saved for this scenario
            failed += 1
            print(f"{s['id']}: FAILED ({type(e).__name__}) - not saved")

    print(f"\nDone. Succeeded: {ok}, failed: {failed}.")
    if failed:
        print("Run the same command again to retry only the failed scenarios.")


if __name__ == "__main__":
    main()
