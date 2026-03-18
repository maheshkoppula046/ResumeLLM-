"""
CV Sorter CLI
=============
A command-line tool to rank candidate resumes against a job description
using Claude (Anthropic LLM).

Usage:
  python main.py sort --resumes ./resumes --job ./jobs/jd.txt
  python main.py sort --resumes ./resumes --job ./jobs/jd.txt --top 5 --export json
  python main.py demo
  python main.py --help
"""

import sys
import json
from pathlib import Path

# Ensure the project root is always on the path (fixes "No module named 'src'")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.text import Text
from rich import box
from rich.rule import Rule
from rich.columns import Columns
from rich.padding import Padding

# Local modules
from src.parser import extract_text, load_resumes
from src.matcher import parse_job_description, rank_candidates
from src.exporter import export_json, export_csv

# ─────────────────────────────────────────────
app = typer.Typer(
    name="cv-sorter",
    help="🤖 Rank and sort candidate resumes using Claude AI.",
    add_completion=False,
)
console = Console()


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def score_bar(score: int, width: int = 20) -> str:
    """Return a visual bar for a score 0-100."""
    filled = int((score / 100) * width)
    bar = "█" * filled + "░" * (width - filled)
    if score >= 75:
        color = "green"
    elif score >= 50:
        color = "yellow"
    else:
        color = "red"
    return f"[{color}]{bar}[/{color}] {score:3d}/100"


def rank_badge(rank: int) -> str:
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    return medals.get(rank, f"#{rank} ")


def print_header():
    console.print()
    console.print(Panel.fit(
        "[bold cyan]CV Sorter[/bold cyan]  [dim]powered by Claude AI[/dim]\n"
        "[dim]Automated resume ranking for smarter hiring[/dim]",
        border_style="cyan",
        padding=(1, 4),
    ))
    console.print()


def print_job_summary(jd: dict):
    console.print(Rule("[bold]Job Description Analysis[/bold]", style="cyan"))
    console.print(f"  [bold]Title:[/bold]       {jd.get('job_title', 'N/A')}")
    console.print(f"  [bold]Experience:[/bold]  {jd.get('required_experience_years', 'Not specified')} years")
    console.print(f"  [bold]Education:[/bold]   {jd.get('education_requirement', 'Not specified')}")

    req_skills = jd.get("required_skills", [])
    if req_skills:
        skills_str = "  ".join(f"[cyan]{s}[/cyan]" for s in req_skills[:10])
        console.print(f"  [bold]Required Skills:[/bold]  {skills_str}")

    console.print()


def print_ranking_table(results: list[dict], top_n: int | None = None):
    display = results[:top_n] if top_n else results

    table = Table(
        title=f"[bold]Candidate Rankings[/bold]  [dim]({len(display)} of {len(results)} shown)[/dim]",
        box=box.ROUNDED,
        border_style="cyan",
        header_style="bold white on dark_blue",
        show_lines=True,
        expand=True,
    )

    table.add_column("Rank", justify="center", style="bold", width=6)
    table.add_column("Candidate", style="bold white", min_width=16)
    table.add_column("File", style="dim", min_width=18)
    table.add_column("Overall Score", min_width=28)
    table.add_column("Skills", min_width=26)
    table.add_column("Experience", min_width=26)
    table.add_column("Education", min_width=26)

    for r in display:
        if r.get("error"):
            table.add_row(
                f"#{r['rank']}",
                r.get("candidate_name", "?"),
                r.get("filename", ""),
                "[red]Parse Error[/red]", "-", "-", "-"
            )
            continue

        table.add_row(
            rank_badge(r["rank"]),
            r.get("candidate_name", "Unknown"),
            r.get("filename", ""),
            score_bar(r.get("overall_score", 0)),
            score_bar(r.get("skills_match_score", 0)),
            score_bar(r.get("experience_score", 0)),
            score_bar(r.get("education_score", 0)),
        )

    console.print(table)


def print_candidate_detail(r: dict):
    """Print full detail panel for one candidate."""
    score = r.get("overall_score", 0)
    color = "green" if score >= 75 else ("yellow" if score >= 50 else "red")
    name = r.get("candidate_name", "Unknown")

    console.print(Rule(f"[bold]{rank_badge(r['rank'])} {name}[/bold]", style=color))

    # Scores
    console.print(f"  Overall      {score_bar(score)}")
    console.print(f"  Skills       {score_bar(r.get('skills_match_score', 0))}")
    console.print(f"  Experience   {score_bar(r.get('experience_score', 0))}")
    console.print(f"  Education    {score_bar(r.get('education_score', 0))}")
    console.print()

    # Skills
    matched = r.get("matched_skills", [])
    missing = r.get("missing_skills", [])
    if matched:
        m_str = "  ".join(f"[green]✓ {s}[/green]" for s in matched)
        console.print(f"  [bold]Matched:[/bold]  {m_str}")
    if missing:
        x_str = "  ".join(f"[red]✗ {s}[/red]" for s in missing)
        console.print(f"  [bold]Missing:[/bold]  {x_str}")

    # Strengths & Weaknesses
    strengths = r.get("strengths", [])
    weaknesses = r.get("weaknesses", [])
    if strengths:
        console.print(f"\n  [bold green]Strengths:[/bold green]")
        for s in strengths:
            console.print(f"    [green]•[/green] {s}")
    if weaknesses:
        console.print(f"\n  [bold red]Weaknesses:[/bold red]")
        for w in weaknesses:
            console.print(f"    [red]•[/red] {w}")

    # Summary
    summary = r.get("summary", "")
    if summary:
        console.print(f"\n  [bold]Recommendation:[/bold]")
        console.print(f"  [italic dim]{summary}[/italic dim]")

    console.print()


# ─────────────────────────────────────────────
# COMMANDS
# ─────────────────────────────────────────────

@app.command()
def sort(
    resumes: str = typer.Option(..., "--resumes", "-r", help="Path to folder containing resume files (.pdf/.docx/.txt)"),
    job: str = typer.Option(..., "--job", "-j", help="Path to job description file (.pdf/.docx/.txt)"),
    top: int = typer.Option(None, "--top", "-t", help="Show only top N candidates in table"),
    detail: bool = typer.Option(False, "--detail", "-d", help="Show detailed breakdown for each candidate"),
    export: str = typer.Option(None, "--export", "-e", help="Export results: 'json', 'csv', or 'both'"),
    output_dir: str = typer.Option("results", "--output-dir", "-o", help="Directory to save exported results"),
):
    """
    Rank candidate resumes against a job description using Claude AI.

    Examples:\n
      python main.py sort --resumes ./resumes --job ./jobs/jd.txt\n
      python main.py sort --resumes ./resumes --job jd.pdf --top 5 --detail\n
      python main.py sort --resumes ./resumes --job jd.txt --export both
    """
    print_header()

    # ── Step 1: Load JD ──────────────────────────────
    console.print("[bold]Step 1/3[/bold]  Parsing job description...")
    try:
        jd_text = extract_text(job)
    except Exception as e:
        console.print(f"[red]Error reading job description:[/red] {e}")
        raise typer.Exit(1)

    with console.status("[cyan]Analyzing job description with Claude...[/cyan]"):
        try:
            jd_parsed = parse_job_description(jd_text)
        except Exception as e:
            console.print(f"[red]Failed to parse JD:[/red] {e}")
            raise typer.Exit(1)

    console.print("[green]✓[/green] Job description parsed successfully")
    print_job_summary(jd_parsed)

    # ── Step 2: Load Resumes ─────────────────────────
    console.print("[bold]Step 2/3[/bold]  Loading resumes from folder...")
    try:
        resume_map = load_resumes(resumes)
    except Exception as e:
        console.print(f"[red]Error loading resumes:[/red] {e}")
        raise typer.Exit(1)

    if not resume_map:
        console.print("[yellow]No readable resume files found in the specified folder.[/yellow]")
        raise typer.Exit(1)

    console.print(f"[green]✓[/green] Loaded [bold]{len(resume_map)}[/bold] resume(s)\n")

    # ── Step 3: Score & Rank ─────────────────────────
    console.print("[bold]Step 3/3[/bold]  Scoring candidates with Claude...\n")

    results = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=30),
        TextColumn("[cyan]{task.completed}/{task.total}[/cyan]"),
        console=console,
    ) as progress:
        task = progress.add_task("Scoring resumes...", total=len(resume_map))

        def on_progress(current, total, filename):
            progress.update(task, completed=current - 1,
                            description=f"Scoring [cyan]{filename}[/cyan]...")

        results = rank_candidates(resume_map, jd_parsed, progress_callback=on_progress)
        progress.update(task, completed=len(resume_map), description="[green]Done![/green]")

    console.print()

    # ── Display Results ──────────────────────────────
    print_ranking_table(results, top_n=top)
    console.print()

    if detail:
        console.print(Rule("[bold]Detailed Breakdown[/bold]", style="cyan"))
        console.print()
        display = results[:top] if top else results
        for r in display:
            print_candidate_detail(r)

    # ── Export ───────────────────────────────────────
    job_title = jd_parsed.get("job_title", "Job")
    if export in ("json", "both"):
        path = export_json(results, job_title, output_dir)
        console.print(f"[green]✓[/green] JSON exported → [dim]{path}[/dim]")
    if export in ("csv", "both"):
        path = export_csv(results, job_title, output_dir)
        console.print(f"[green]✓[/green] CSV  exported → [dim]{path}[/dim]")

    console.print()
    winner = results[0] if results else None
    if winner and not winner.get("error"):
        console.print(Panel(
            f"[bold green]Top Candidate:[/bold green]  {winner.get('candidate_name', 'Unknown')}  "
            f"[dim]({winner.get('filename', '')})[/dim]\n"
            f"[bold]Overall Score:[/bold]  {winner.get('overall_score', 0)}/100\n\n"
            f"[italic]{winner.get('summary', '')}[/italic]",
            title="🏆 Recommendation",
            border_style="green",
            padding=(1, 3),
        ))
    console.print()


@app.command()
def inspect(
    result_file: str = typer.Argument(..., help="Path to a previously exported JSON result file"),
    top: int = typer.Option(None, "--top", "-t", help="Show only top N candidates"),
):
    """
    Inspect a previously exported JSON results file.

    Example:\n
      python main.py inspect results/Software_Engineer_20240101.json --top 3
    """
    print_header()

    try:
        with open(result_file, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        console.print(f"[red]Could not load file:[/red] {e}")
        raise typer.Exit(1)

    candidates = data.get("candidates", [])
    console.print(f"[bold]Job Title:[/bold]  {data.get('job_title', 'N/A')}")
    console.print(f"[bold]Generated:[/bold]  {data.get('generated_at', 'N/A')}")
    console.print(f"[bold]Candidates:[/bold] {len(candidates)}\n")

    print_ranking_table(candidates, top_n=top)
    console.print()

    for r in (candidates[:top] if top else candidates):
        print_candidate_detail(r)


@app.command()
def demo():
    """
    Run a quick demo with sample data to verify your setup.
    
    Creates sample resume and job description files, then runs the full pipeline.
    """
    print_header()
    console.print("[bold cyan]Running Demo Mode[/bold cyan]\n")

    # Create sample files
    demo_dir = Path("demo_data")
    demo_dir.mkdir(exist_ok=True)
    (demo_dir / "resumes").mkdir(exist_ok=True)
    (demo_dir / "jobs").mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)

    # Sample Job Description
    jd = """
Software Engineer – Backend (Python)

We are looking for a senior backend engineer to join our platform team.

Requirements:
- 5+ years of experience with Python
- Strong knowledge of FastAPI or Django
- Experience with PostgreSQL and Redis
- Familiarity with Docker and Kubernetes
- Bachelor's degree in Computer Science or related field

Preferred:
- Experience with AWS or GCP
- Knowledge of GraphQL
- Open source contributions

Responsibilities:
- Design and implement scalable REST APIs
- Optimize database queries and caching strategies
- Collaborate with frontend and DevOps teams
- Write unit and integration tests
"""

    resume1 = """Alice Johnson
alice@email.com | linkedin.com/in/alice

EXPERIENCE
Senior Python Developer - TechCorp (2019-Present)
- Built REST APIs using FastAPI serving 2M+ requests/day
- Managed PostgreSQL databases and Redis caching layers
- Deployed services on AWS ECS with Docker containers
- Led migration to Kubernetes for container orchestration

Junior Developer - StartupXYZ (2017-2019)
- Developed Django web applications
- Wrote unit tests with pytest achieving 90% coverage

EDUCATION
B.Sc. Computer Science - MIT (2017)

SKILLS
Python, FastAPI, Django, PostgreSQL, Redis, Docker, Kubernetes, AWS, GraphQL, pytest
"""

    resume2 = """Bob Smith
bob@email.com

EXPERIENCE
Python Developer - WebAgency (2021-Present)
- Built Flask APIs for client projects
- Used MySQL for data storage
- Basic Docker knowledge

Intern - LocalShop (2020)
- PHP and JavaScript development

EDUCATION
Associate Degree in IT (2020)

SKILLS
Python, Flask, MySQL, JavaScript, HTML, CSS, PHP
"""

    resume3 = """Carol Lee
carol@email.com

EXPERIENCE
Backend Engineer - CloudCo (2018-Present)
- Designed microservices with FastAPI and gRPC
- PostgreSQL performance tuning and query optimization
- Extensive Kubernetes and Helm chart management
- GCP (BigQuery, Cloud Run, Pub/Sub)
- Active open source contributor (2.4k GitHub stars)

Software Engineer - DataFirm (2015-2018)
- Django applications for data pipelines
- Redis queues with Celery

EDUCATION
M.Sc. Computer Science - Stanford (2015)

SKILLS
Python, FastAPI, Django, gRPC, PostgreSQL, Redis, Docker, Kubernetes, GCP, GraphQL, Terraform
"""

    # Write all demo files explicitly as UTF-8 (fixes Windows encoding issues)
    (demo_dir / "jobs" / "software_engineer.txt").write_text(jd, encoding="utf-8")
    (demo_dir / "resumes" / "alice_johnson.txt").write_text(resume1, encoding="utf-8")
    (demo_dir / "resumes" / "bob_smith.txt").write_text(resume2, encoding="utf-8")
    (demo_dir / "resumes" / "carol_lee.txt").write_text(resume3, encoding="utf-8")

    console.print("[green]v[/green] Demo files created in [dim]demo_data/[/dim]\n")
    console.print("Running full pipeline...\n")
    console.print(Rule(style="dim"))
    console.print()

    # Call sort() directly - avoids CliRunner path/encoding issues on Windows
    sort(
        resumes=str(demo_dir / "resumes"),
        job=str(demo_dir / "jobs" / "software_engineer.txt"),
        top=None,
        detail=True,
        export="both",
        output_dir="results",
    )


# ─────────────────────────────────────────────
if __name__ == "__main__":
    app()