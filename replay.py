from pathlib import Path
from app import replay
BASE=Path(__file__).resolve().parent
engine,practice_end=replay(BASE/'practice_month.jsonl',BASE/'practice_results.jsonl',BASE/'practice_end_actual.json')
proof_engine,proof_end=replay(BASE/'proof_month.jsonl',BASE/'proof_results.jsonl',BASE/'proof_end.json')
print(f"Practice events: {sum(1 for _ in open(BASE/'practice_results.jsonl'))}")
print(f"Proof events: {sum(1 for _ in open(BASE/'proof_results.jsonl'))}")
print(f"Proof final time: {proof_end['at']}")
