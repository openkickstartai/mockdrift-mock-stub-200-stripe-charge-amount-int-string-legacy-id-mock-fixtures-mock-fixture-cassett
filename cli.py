#!/usr/bin/env python3
"""MockDrift CLI — detect mock/fixture schema drift before production explodes."""
import json
import sys
import click
from rich.console import Console
from rich.table import Table
from mockdrift import extract_schema, diff_schemas, health_score, load_fixture, scan_directory

console = Console()
SEV_COLORS = {"critical": "red", "high": "yellow", "medium": "white", "low": "dim"}


def _render(drifts, score, src, tgt):
    color = "green" if score >= 80 else "yellow" if score >= 50 else "red"
    console.print(f"\n[bold]MockDrift Report[/bold]: {src} ↔ {tgt}")
    console.print(f"Health Score: [{color}]{score}/100[/{color}]")
    if not drifts:
        console.print("[green]✅ No schema drift detected![/green]\n")
        return
    tbl = Table(title=f"{len(drifts)} drift(s) detected")
    tbl.add_column("Path", style="cyan")
    tbl.add_column("Kind", style="magenta")
    tbl.add_column("Detail")
    tbl.add_column("Severity")
    for d in drifts:
        c = SEV_COLORS.get(d["severity"], "white")
        det = f"{d.get('old', '-')} → {d.get('new', '-')}" if d["kind"] == "type_changed" else "-"
        tbl.add_row(d["path"], d["kind"], det, f"[{c}]{d['severity']}[/{c}]")
    console.print(tbl)
    console.print()


@click.group()
@click.version_option("0.1.0", prog_name="mockdrift")
def cli():
    """MockDrift — Mock/Stub drift detection engine."""


@cli.command()
@click.argument("fixture_path")
@click.argument("live_path")
@click.option("--json-output", is_flag=True, help="Output JSON")
@click.option("--fail-on-drift", is_flag=True, help="Exit 1 if drift found")
def diff(fixture_path, live_path, json_output, fail_on_drift):
    """Compare two JSON files for schema drift."""
    try:
        old_s = extract_schema(load_fixture(fixture_path))
        new_s = extract_schema(load_fixture(live_path))
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(2)
    drifts = diff_schemas(old_s, new_s)
    score = health_score(drifts)
    if json_output:
        click.echo(json.dumps({"drifts": drifts, "health_score": score}, indent=2))
    else:
        _render(drifts, score, fixture_path, live_path)
    if fail_on_drift and drifts:
        sys.exit(1)


@cli.command()
@click.argument("directory")
@click.option("--pattern", default="*.json", help="Glob pattern")
def scan(directory, pattern):
    """Scan directory for fixture files and show schema summary."""
    try:
        files = scan_directory(directory, pattern)
    except NotADirectoryError as e:
        console.print(f"[red]{e}[/red]")
        sys.exit(2)
    if not files:
        console.print("[yellow]No fixtures found.[/yellow]")
        return
    tbl = Table(title=f"Fixtures in {directory}")
    tbl.add_column("File", style="cyan")
    tbl.add_column("Type")
    tbl.add_column("Top Fields", style="green")
    for fp in files:
        try:
            s = extract_schema(load_fixture(fp))
            flds = ", ".join(list(s.get("fields", {}).keys())[:6]) if s["type"] == "object" else "-"
            tbl.add_row(fp, s["type"], flds)
        except Exception as e:
            tbl.add_row(fp, "[red]error[/red]", str(e)[:50])
    console.print(tbl)


@cli.command()
@click.argument("fixture_path")
@click.argument("url")
@click.option("--header", "-H", multiple=True, help="Key:Value")
@click.option("--fail-on-drift", is_flag=True)
def check(fixture_path, url, header, fail_on_drift):
    """Check fixture against live API endpoint. [PRO]"""
    from mockdrift import probe_endpoint
    hdrs = {}
    for h in header:
        if ":" not in h:
            console.print(f"[red]Invalid header format (use Key:Value): {h}[/red]")
            sys.exit(2)
        k, v = h.split(":", 1)
        hdrs[k.strip()] = v.strip()
    try:
        old_s = extract_schema(load_fixture(fixture_path))
        new_s = extract_schema(probe_endpoint(url, hdrs))
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(2)
    drifts = diff_schemas(old_s, new_s)
    score = health_score(drifts)
    _render(drifts, score, fixture_path, url)
    if fail_on_drift and drifts:
        sys.exit(1)


if __name__ == "__main__":
    cli()
