from __future__ import annotations
import typer
from rich.console import Console
from dev_command_center.utils.paths import ensure_dirs, load_settings
from dev_command_center.agents.devlog import DevLoggerAgent
from dev_command_center.agents.git_agent import GitAgent
from dev_command_center.agents.mr_agent import MRAgent
from dev_command_center.agents.report_agent import ReportAgent
from dev_command_center.agents.knowledge import KnowledgeAgent
from dev_command_center.agents.test_agent import TestAgent
from dev_command_center.agents.observability_agent import ObservabilityAgent
from dev_command_center.agents.nav_agent import NavigationMemoryAgent

app = typer.Typer(help="Developer Command Center CLI agents")
devlog_app = typer.Typer(help="Daily dev logging")
git_app = typer.Typer(help="Git automation")
mr_app = typer.Typer(help="Merge request helpers")
report_app = typer.Typer(help="Report generation")
knowledge_app = typer.Typer(help="Knowledge capture")
test_app = typer.Typer(help="Playwright test helpers")
otel_app = typer.Typer(help="Observability helpers")
nav_app = typer.Typer(help="Navigation memory — persist browser flows across sessions")
library_app = typer.Typer(help="Packet Library scanner and NotebookLM pack generator")
vendor_app = typer.Typer(help="Vendor docs crawler and playbook builder (Grafana, Datadog)")
console = Console()

app.add_typer(devlog_app, name="devlog")
app.add_typer(git_app, name="git-agent")
app.add_typer(mr_app, name="mr-agent")
app.add_typer(report_app, name="report-agent")
app.add_typer(knowledge_app, name="knowledge-agent")
app.add_typer(test_app, name="test-agent")
app.add_typer(otel_app, name="otel-agent")
app.add_typer(nav_app, name="nav-agent")
app.add_typer(library_app, name="library")
app.add_typer(vendor_app, name="vendor")

@app.command()
def init():
    """Create required folders."""
    ensure_dirs()
    console.print("[green]Developer Command Center initialized.[/green]")

@devlog_app.command("start")
def devlog_start(project: str = typer.Option(None, help="Project name")):
    path = DevLoggerAgent().start(project)
    console.print(f"[green]Started dev log:[/green] {path}")

@devlog_app.command("end")
def devlog_end(notes: str = typer.Option(None, help="Closing notes")):
    path = DevLoggerAgent().end(notes)
    console.print(f"[green]Ended dev log:[/green] {path}")

@devlog_app.command("capture")
def devlog_capture(title: str, body: str):
    path = DevLoggerAgent().capture(title, body)
    console.print(f"[green]Captured note:[/green] {path}")

@git_app.command("status")
def git_status(repo: str = "."):
    console.print(GitAgent(repo).status())

@git_app.command("rebase-check")
def git_rebase_check(repo: str = ".", base: str = "main"):
    console.print(GitAgent(repo, base).rebase_check())

@git_app.command("summarize-push")
def git_summarize_push(repo: str = ".", base: str = "main"):
    path = GitAgent(repo, base).summarize_push()
    console.print(f"[green]Push summary written:[/green] {path}")

@mr_app.command("draft")
def mr_draft(repo: str = ".", base: str = "main"):
    path = MRAgent(repo, base).draft_description()
    console.print(f"[green]MR draft written:[/green] {path}")

@mr_app.command("check-comments")
def mr_check_comments(repo: str = typer.Option(None, help="owner/repo-name (auto-detected from git remote)")):
    console.print(MRAgent().check_comments(repo))

@mr_app.command("list-open")
def mr_list_open(repo: str = typer.Option(None, help="owner/repo-name")):
    """List all open MRs/PRs in a repo."""
    console.print(MRAgent().list_open(repo))

@report_app.command("standup")
def standup():
    path = ReportAgent().standup()
    console.print(f"[green]Standup report written:[/green] {path}")

@report_app.command("weekly-summary")
def weekly_summary():
    """Generate a weekly work summary from this week's logs and push summaries."""
    path = ReportAgent().weekly_summary()
    console.print(f"[green]Weekly summary written:[/green] {path}")

@app.command("run-all")
def run_all(
    repo: str = typer.Option(".", help="Repo path"),
    base: str = typer.Option("main", help="Base branch"),
    project: str = typer.Option(None, help="Project name for the log"),
):
    """Run the full daily workflow: start log → git status → push summary → MR draft → standup."""
    console.print("[bold cyan]Running full daily workflow...[/bold cyan]")
    log_path = DevLoggerAgent().start(project)
    console.print(f"  [green]✓[/green] Dev log started: {log_path}")
    console.print(GitAgent(repo, base).status())
    push_path = GitAgent(repo, base).summarize_push()
    console.print(f"  [green]✓[/green] Push summary: {push_path}")
    mr_path = MRAgent(repo, base).draft_description()
    console.print(f"  [green]✓[/green] MR draft: {mr_path}")
    standup_path = ReportAgent().standup()
    console.print(f"  [green]✓[/green] Standup: {standup_path}")
    console.print("[bold green]Done. Review outputs in reports/[/bold green]")

@knowledge_app.command("command")
def capture_command(command: str, purpose: str, category: str = "debugging", example: str = None):
    path = KnowledgeAgent().capture_command(command, purpose, category, example)
    console.print(f"[green]Command captured:[/green] {path}")

@knowledge_app.command("fix")
def capture_fix(issue: str, fix: str):
    path = KnowledgeAgent().capture_fix(issue, fix)
    console.print(f"[green]Fix captured:[/green] {path}")

@test_app.command("record-template")
def record_template(name: str = "workflow"):
    path = TestAgent().record_template(name)
    console.print(f"[green]Playwright template written:[/green] {path}")

@test_app.command("run-info")
def run_info():
    console.print(TestAgent().run_instructions())

@otel_app.command("review-template")
def review_template():
    path = ObservabilityAgent().review_template()
    console.print(f"[green]Observability review template written:[/green] {path}")

@nav_app.command("init")
def nav_init():
    """Create navigation memory folder structure."""
    paths = NavigationMemoryAgent().init()
    console.print(f"[green]Navigation memory initialized:[/green] {paths[0]}")

# --- Library commands ---

@library_app.command("scan")
def library_scan(
    path: str = typer.Argument(..., help="Path to your Packt library folder"),
    output: str = typer.Option("outputs/index/library_index.json", help="Output JSON path"),
):
    """Recursively scan a book library and generate an index."""
    from dev_command_center.library.scanner import LibraryScanner
    scanner = LibraryScanner(path)
    console.print(f"[cyan]Scanning:[/cyan] {path}")
    index = scanner.scan()
    json_path = scanner.save_index(index, output)
    csv_path = scanner.save_csv(index, output.replace(".json", ".csv"))
    console.print(f"[green]Found {index.book_count} books, {index.chapter_count} chapters[/green]")
    console.print(f"  JSON: {json_path}")
    console.print(f"  CSV:  {csv_path}")

@library_app.command("classify")
def library_classify(
    index_path: str = typer.Option("outputs/index/library_index.json", help="Path to library index JSON"),
    config: str = typer.Option(None, help="Path to domains.yaml config"),
):
    """Classify books and chapters by domain."""
    import json as _json
    from dacite import from_dict
    from dev_command_center.library.scanner import LibraryIndex
    from dev_command_center.library.classifier import classify_index

    data = _json.loads(Path(index_path).read_text())
    # Reconstruct the index from JSON
    index = LibraryIndex(**{k: v for k, v in data.items() if k != "books"})
    from dev_command_center.library.scanner import BookEntry, ChapterEntry
    index.books = []
    for b in data.get("books", []):
        chapters = [ChapterEntry(**c) for c in b.get("chapters", [])]
        book = BookEntry(**{k: v for k, v in b.items() if k != "chapters"}, chapters=chapters)
        index.books.append(book)

    index = classify_index(index, config)
    # Save back
    from dev_command_center.library.scanner import LibraryScanner
    from dataclasses import asdict
    out = Path(index_path)
    out.write_text(_json.dumps(asdict(index), indent=2), encoding="utf-8")

    # Summary
    domain_counts: dict[str, int] = {}
    for book in index.books:
        for ch in book.chapters:
            for d in ch.domains:
                domain_counts[d] = domain_counts.get(d, 0) + 1
    console.print("[green]Classification complete:[/green]")
    for d, count in sorted(domain_counts.items(), key=lambda x: -x[1]):
        console.print(f"  {d}: {count} chapters")

@library_app.command("generate-packs")
def library_generate_packs(
    index_path: str = typer.Option("outputs/index/library_index.json", help="Path to classified library index"),
    output: str = typer.Option("outputs/notebooklm_packs", help="Output directory for packs"),
):
    """Generate NotebookLM source packs and prompt templates per domain."""
    import json as _json
    from dev_command_center.library.scanner import LibraryIndex, BookEntry, ChapterEntry
    from dev_command_center.library.notebooklm_packer import generate_packs

    data = _json.loads(Path(index_path).read_text())
    index = LibraryIndex(**{k: v for k, v in data.items() if k != "books"})
    index.books = []
    for b in data.get("books", []):
        chapters = [ChapterEntry(**c) for c in b.get("chapters", [])]
        book = BookEntry(**{k: v for k, v in b.items() if k != "chapters"}, chapters=chapters)
        index.books.append(book)

    packs = generate_packs(index, output)
    console.print(f"[green]Generated {len(packs)} NotebookLM packs:[/green]")
    for p in packs:
        console.print(f"  {p}")

@library_app.command("run-all")
def library_run_all(
    path: str = typer.Argument(..., help="Path to your Packt library folder"),
    output_dir: str = typer.Option("outputs", help="Base output directory"),
):
    """Scan → Classify → Generate NotebookLM packs in one command."""
    import json as _json
    from dev_command_center.library.scanner import LibraryScanner, LibraryIndex, BookEntry, ChapterEntry
    from dev_command_center.library.classifier import classify_index
    from dev_command_center.library.notebooklm_packer import generate_packs
    from dataclasses import asdict

    console.print(f"[bold cyan]Phase 1: Scanning {path}...[/bold cyan]")
    scanner = LibraryScanner(path)
    index = scanner.scan()
    json_path = f"{output_dir}/index/library_index.json"
    scanner.save_index(index, json_path)
    scanner.save_csv(index, json_path.replace(".json", ".csv"))
    console.print(f"  [green]✓[/green] {index.book_count} books, {index.chapter_count} chapters")

    console.print("[bold cyan]Phase 2: Classifying...[/bold cyan]")
    index = classify_index(index)
    Path(json_path).write_text(_json.dumps(asdict(index), indent=2), encoding="utf-8")
    console.print("  [green]✓[/green] Classification complete")

    console.print("[bold cyan]Phase 3: Generating NotebookLM packs...[/bold cyan]")
    packs = generate_packs(index, f"{output_dir}/notebooklm_packs")
    console.print(f"  [green]✓[/green] {len(packs)} domain packs generated")
    console.print("[bold green]Done. Review outputs in outputs/[/bold green]")

# --- NotebookLM automation commands ---

@library_app.command("notebooklm-auth")
def notebooklm_auth():
    """Open NotebookLM in a browser. Sign into Google — your login persists in a Chrome profile."""
    from dev_command_center.library.notebooklm_runner import NotebookLMRunner
    console.print("[cyan]Opening Chrome with a persistent profile...[/cyan]")
    console.print("[cyan]Sign into Google in the browser window.[/cyan]")
    console.print("[cyan]Your login will be saved automatically for future runs.[/cyan]")
    runner = NotebookLMRunner(headed=True)
    logged_in = runner.navigate_home()
    if logged_in:
        console.print("[green]✓ You're logged into NotebookLM![/green]")
        console.print("[green]Your Google session is saved in the Chrome profile.[/green]")
    else:
        console.print("[yellow]Could not confirm login. Try running this command again.[/yellow]")
    runner.wait_and_close()

@library_app.command("notebooklm-create")
def notebooklm_create(
    title: str = typer.Argument(..., help="Notebook title"),
    sources: list[str] = typer.Option([], "--source", "-s", help="PDF file paths to upload"),
):
    """Create a NotebookLM notebook and optionally upload source files."""
    from dev_command_center.library.notebooklm_runner import NotebookLMRunner
    runner = NotebookLMRunner(headed=True)
    result = runner.create_notebook(title, sources if sources else None)
    if result.success:
        console.print(f"[green]✓ {result.message}[/green]")
    else:
        console.print(f"[red]✗ {result.message}[/red]")
    runner.wait_and_close()

@library_app.command("notebooklm-prompt")
def notebooklm_prompt(
    prompt_file: str = typer.Argument(..., help="Path to a prompt .md file"),
    mode: str = typer.Option("chat", help="Mode: chat, audio, slides, reports, infographic"),
):
    """Run a prompt in the currently open NotebookLM notebook."""
    from dev_command_center.library.notebooklm_runner import NotebookLMRunner
    prompt_text = Path(prompt_file).read_text(encoding="utf-8")
    if "## Instruction" in prompt_text:
        parts = prompt_text.split("## Instruction")
        if len(parts) > 1:
            instruction = parts[1].split("##")[0].strip()
            prompt_text = instruction

    runner = NotebookLMRunner(headed=True)
    if mode == "audio":
        result = runner.run_audio_prompt(prompt_text)
    elif mode in ("slides", "reports", "infographic"):
        result = runner.run_studio_action(mode.title(), prompt_text)
    else:
        result = runner.run_chat_prompt(prompt_text)

    console.print(f"[green]✓ {result.message}[/green]" if result.success else f"[red]✗ {result.message}[/red]")
    runner.wait_and_close()

@nav_app.command("new")
def nav_new(name: str, url: str = typer.Option("", help="Base URL for this flow")):
    """Create a blank navigation flow template to edit."""
    json_path, md_path = NavigationMemoryAgent().create_flow_template(name, url or None)
    console.print(f"[green]Flow template created:[/green] {json_path}")
    console.print(f"[green]Markdown guide:[/green] {md_path}")

@nav_app.command("learn")
def nav_learn(
    name: str,
    url: str = typer.Argument(..., help="Starting URL to open"),
    save_storage: bool = typer.Option(False, help="Save browser storage state (cookies/localStorage)"),
):
    """Open a browser, navigate manually, then save selectors and page memory."""
    md, selectors, storage = NavigationMemoryAgent().learn(name, url, headed=True, save_storage=save_storage)
    console.print(f"[green]Learned flow saved:[/green] {md}")
    console.print(f"[green]Selector map:[/green] {selectors}")
    if storage:
        console.print(f"[yellow]Storage state saved:[/yellow] {storage}")

@nav_app.command("run")
def nav_run(name: str, headed: bool = typer.Option(False, help="Show browser window")):
    """Replay a saved navigation flow."""
    result = NavigationMemoryAgent().run(name, headed=headed)
    console.print(result)

@nav_app.command("list")
def nav_list():
    """List all saved navigation flows."""
    console.print(NavigationMemoryAgent().list_flows())

@nav_app.command("record")
def nav_record(
    name: str,
    url: str = typer.Option("", help="Starting URL"),
    language: str = typer.Option("typescript", help="Output language: python or typescript"),
):
    """Launch Playwright codegen to record a flow as a test script."""
    path = NavigationMemoryAgent().record_with_codegen(name, url or None, language)
    console.print(f"[green]Recorded test saved:[/green] {path}")

# --- Vendor docs commands ---

@vendor_app.command("discover")
def vendor_discover(vendor: str = typer.Argument(..., help="Vendor: grafana or datadog")):
    """Discover documentation URLs from vendor sitemaps."""
    from dev_command_center.vendor_docs.crawler import VendorDocsCrawler
    crawler = VendorDocsCrawler(vendor)
    console.print(f"[cyan]Discovering {vendor} doc URLs from sitemaps...[/cyan]")
    urls = crawler.discover_urls()
    console.print(f"[green]Found {len(urls)} doc pages[/green]")
    console.print(f"  Index saved to: outputs/vendor_docs/{vendor}/url_index.json")

@vendor_app.command("crawl")
def vendor_crawl(
    vendor: str = typer.Argument(..., help="Vendor: grafana or datadog"),
    max_pages: int = typer.Option(100, help="Max pages to fetch"),
    rate_limit: float = typer.Option(1.0, help="Seconds between requests"),
):
    """Crawl vendor documentation pages and cache locally."""
    from dev_command_center.vendor_docs.crawler import VendorDocsCrawler
    crawler = VendorDocsCrawler(vendor, rate_limit=rate_limit, max_pages=max_pages)
    console.print(f"[cyan]Discovering URLs...[/cyan]")
    urls = crawler.discover_urls()
    console.print(f"[cyan]Crawling {len(urls)} pages (rate limit: {rate_limit}s)...[/cyan]")
    pages = crawler.crawl(urls)
    console.print(f"[green]Fetched {len(pages)} pages[/green]")

@vendor_app.command("build-playbooks")
def vendor_build_playbooks(vendor: str = typer.Argument(..., help="Vendor: grafana or datadog")):
    """Generate quick-reference playbooks from cached vendor docs."""
    from dev_command_center.vendor_docs.playbook_builder import PlaybookBuilder
    builder = PlaybookBuilder(vendor)
    console.print(f"[cyan]Building {vendor} playbooks...[/cyan]")
    paths = builder.build_all()
    console.print(f"[green]Generated {len(paths)} playbooks[/green]")
    for p in paths:
        console.print(f"  {p}")

@vendor_app.command("build-comparisons")
def vendor_build_comparisons():
    """Generate Grafana vs Datadog comparison guides."""
    from dev_command_center.vendor_docs.playbook_builder import ComparisonBuilder
    builder = ComparisonBuilder()
    console.print("[cyan]Building comparison guides...[/cyan]")
    paths = builder.build_all()
    console.print(f"[green]Generated {len(paths)} comparison guides[/green]")
    for p in paths:
        console.print(f"  {p}")

@vendor_app.command("run-all")
def vendor_run_all(
    vendor: str = typer.Argument(..., help="Vendor: grafana or datadog"),
    max_pages: int = typer.Option(100, help="Max pages to fetch"),
):
    """Discover → Crawl → Build playbooks in one command."""
    from dev_command_center.vendor_docs.crawler import VendorDocsCrawler
    from dev_command_center.vendor_docs.playbook_builder import PlaybookBuilder

    console.print(f"[bold cyan]Phase 1: Discovering {vendor} URLs...[/bold cyan]")
    crawler = VendorDocsCrawler(vendor, max_pages=max_pages)
    urls = crawler.discover_urls()
    console.print(f"  [green]✓[/green] {len(urls)} URLs found")

    console.print(f"[bold cyan]Phase 2: Crawling pages...[/bold cyan]")
    pages = crawler.crawl(urls)
    console.print(f"  [green]✓[/green] {len(pages)} pages fetched")

    console.print(f"[bold cyan]Phase 3: Building playbooks...[/bold cyan]")
    builder = PlaybookBuilder(vendor)
    paths = builder.build_all(pages)
    console.print(f"  [green]✓[/green] {len(paths)} playbooks generated")
    console.print("[bold green]Done.[/bold green]")

if __name__ == "__main__":
    app()
