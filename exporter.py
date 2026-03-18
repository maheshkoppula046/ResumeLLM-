"""
Results Exporter
Saves ranked candidate results to JSON and CSV formats.
"""

import json
import csv
from pathlib import Path
from datetime import datetime


def export_json(results: list[dict], job_title: str, output_dir: str = "results") -> str:
    """Export full results to a JSON file."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_title = job_title.replace(" ", "_").replace("/", "-")[:40]
    filename = f"{output_dir}/{safe_title}_{timestamp}.json"

    export_data = {
        "job_title": job_title,
        "generated_at": datetime.now().isoformat(),
        "total_candidates": len(results),
        "candidates": results
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)

    return filename


def export_csv(results: list[dict], job_title: str, output_dir: str = "results") -> str:
    """Export summary results to a CSV file."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_title = job_title.replace(" ", "_").replace("/", "-")[:40]
    filename = f"{output_dir}/{safe_title}_{timestamp}.csv"

    columns = [
        "rank", "candidate_name", "filename",
        "overall_score", "skills_match_score", "experience_score", "education_score",
        "years_of_experience", "matched_skills", "missing_skills", "summary"
    ]

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()

        for r in results:
            row = {**r}
            # Flatten list fields for CSV
            if isinstance(row.get("matched_skills"), list):
                row["matched_skills"] = ", ".join(row["matched_skills"])
            if isinstance(row.get("missing_skills"), list):
                row["missing_skills"] = ", ".join(row["missing_skills"])
            writer.writerow(row)

    return filename
