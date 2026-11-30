import os
import sys
import subprocess
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
import questionary
from groq import Groq

app = typer.Typer(help="GitTrace-AI: Automated Semantic Commit & PR Synthesizer")
console = Console()


def load_env_file() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue

        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file()

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise RuntimeError("Missing GROQ_API_KEY. Add it to the .env file in the project root.")

def get_staged_diff():
    try:
        result = subprocess.run(["git", "diff", "--staged"], capture_output=True, text=True, check=True)
        return result.stdout
    except subprocess.CalledProcessError as e:
        console.print(f"[bold red]Error running git diff:[/bold red] {e}")
        return ""

def get_branch_diff(base_branch="main"):
    try:
        result = subprocess.run(["git", "diff", f"{base_branch}...HEAD"], capture_output=True, text=True, check=True)
        return result.stdout
    except subprocess.CalledProcessError as e:
        console.print(f"[bold red]Error running git diff for branch:[/bold red] {e}")
        return ""

def generate_commit_message(diff: str) -> str:
    if not diff.strip():
        return ""
    
    prompt = f"""
You are an expert developer. Analyze the following git diff and generate a clean, structured commit message using Conventional Commits format (feat:, fix:, refactor:, etc.). 
Only output the commit message, without any markdown formatting around it or conversational text.

Git Diff:
{diff}
"""
    try:
        client = Groq(api_key=GROQ_API_KEY)
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model="qwen/qwen3.8-27b",
            temperature=0.7,
            max_tokens=500
        )
        return chat_completion.choices[0].message.content.strip()
    except Exception as e:
        console.print(f"[bold red]Error generating commit message:[/bold red] {e}")
        return ""

def generate_pr_description(diff: str) -> str:
    if not diff.strip():
        return ""
    
    prompt = f"""
You are an expert developer. Analyze the following git branch diff and generate a full markdown Pull Request description.
Include a title, a high-level summary, details of changes, and a brief checklist if applicable.

Git Diff:
{diff}
"""
    try:
        client = Groq(api_key=GROQ_API_KEY)
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model="qwen/qwen3.8-27b",
            temperature=0.7,
            max_tokens=1500
        )
        return chat_completion.choices[0].message.content.strip()
    except Exception as e:
        console.print(f"[bold red]Error generating PR description:[/bold red] {e}")
        return ""

@app.command()
def commit():
    """Analyze staged changes and generate a commit message."""
    diff = get_staged_diff()
    if not diff.strip():
        console.print("[bold yellow]No staged changes found. Use 'git add' to stage files first.[/bold yellow]")
        raise typer.Exit()
    
    with console.status("[bold cyan]Analyzing diff and generating commit message...[/bold cyan]"):
        message = generate_commit_message(diff)
    
    if not message:
        console.print("[bold red]Failed to generate commit message.[/bold red]")
        raise typer.Exit(1)
    
    while True:
        console.print("\n[bold green]Generated Commit Message:[/bold green]")
        console.print(message, style="bold")
        console.print("-" * 40)
        
        choice = questionary.select(
            "What would you like to do?",
            choices=[
                "Accept & Commit",
                "Edit in CLI",
                "Regenerate",
                "Cancel"
            ]
        ).ask()
        
        if choice == "Accept & Commit":
            try:
                subprocess.run(["git", "commit", "-m", message], check=True)
                console.print("[bold green]Successfully committed![/bold green]")
                break
            except subprocess.CalledProcessError as e:
                console.print(f"[bold red]Commit failed:[/bold red] {e}")
                break
        elif choice == "Edit in CLI":
            edited_message = questionary.text("Edit message:", default=message).ask()
            if edited_message:
                message = edited_message
        elif choice == "Regenerate":
            with console.status("[bold cyan]Regenerating commit message...[/bold cyan]"):
                message = generate_commit_message(diff)
        else:
            console.print("[bold yellow]Commit cancelled.[/bold yellow]")
            break

@app.command()
def pr(base: str = typer.Option("main", help="The base branch to compare against")):
    """Generate a Pull Request description based on branch differences."""
    diff = get_branch_diff(base)
    if not diff.strip():
        console.print(f"[bold yellow]No differences found between '{base}' and HEAD.[/bold yellow]")
        raise typer.Exit()
    
    with console.status("[bold cyan]Analyzing diff and generating PR description...[/bold cyan]"):
        description = generate_pr_description(diff)
    
    if not description:
        console.print("[bold red]Failed to generate PR description.[/bold red]")
        raise typer.Exit(1)
    
    console.print("\n[bold green]Generated Pull Request Description:[/bold green]")
    console.print(Markdown(description))

@app.command()
def install_hook():
    """Install the Git hooks for automatic message generation."""
    hook_dir = os.path.join(".git", "hooks")
    if not os.path.exists(hook_dir):
        console.print("[bold red]Error: .git/hooks directory not found. Are you in a Git repository?[/bold red]")
        raise typer.Exit(1)
        
    hook_path = os.path.join(hook_dir, "prepare-commit-msg")
    
    hook_content = f"""#!/bin/sh
# GitTrace-AI prepare-commit-msg hook
if [ -z "$2" ]; then
    echo "Hint: Use 'python gittrace.py commit' to auto-generate semantic commit messages with GitTrace-AI!"
fi
"""
    try:
        with open(hook_path, "w") as f:
            f.write(hook_content)
        
        if os.name == 'posix':
            os.chmod(hook_path, 0o755)
            
        console.print("[bold green]Hook installed successfully at .git/hooks/prepare-commit-msg![/bold green]")
    except Exception as e:
        console.print(f"[bold red]Failed to install hook:[/bold red] {e}")

if __name__ == "__main__":
    app()
