# GitTrace-AI

GitTrace-AI is a command-line helper for Git. It uses Groq to analyze your changes and generate:

- Conventional Commit messages from staged changes, with options to edit, regenerate, accept, or cancel.
- Markdown pull request descriptions from the diff between your current branch and a base branch.

## Setup

Requirements: Python, Git, and a Groq API key.

1. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Create a `.env` file in the project root and add your API key:

   ```text
   GROQ_API_KEY=your_groq_api_key
   ```

## Usage

Run commands from the project directory:

```bash
python gittrace.py commit
```

Stages changes with `git add` first. GitTrace-AI generates a message and lets you accept it to create the commit, edit or regenerate it, or cancel.

Generate a pull request description against `main`:

```bash
python gittrace.py pr
```

Choose a different base branch with `--base`:

```bash
python gittrace.py pr --base develop
```

Install the optional Git hook hint:

```bash
python gittrace.py install-hook
```

The hook displays a reminder to use the `commit` command; it does not generate commit messages automatically.
