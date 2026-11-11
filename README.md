# Brainbreak

Get a short article or video while Claude Code or Codex works. Pick your interests once, then use your reading queue during coding breaks.

## Install

You need Python 3.9 or later and access to this private GitHub repo. Run the command for your agent in a terminal.

**Claude Code**

```sh
claude plugin install brainbreak --marketplace MuhammadYM/brainbreak
```

**Codex**

```sh
codex plugin marketplace add MuhammadYM/brainbreak && codex plugin add brainbreak@brainbreak
```

## Start using Brainbreak

Open a new session and send a coding prompt. In the Codex CLI, trust the Brainbreak hooks with `/hooks` first. Brainbreak starts with all topics and weekly updates off.

## Pick your interests

Type `brainbreak interests` in chat. Brainbreak creates `~/.config/brainbreak/interests.txt` and shows the path. Open it in your editor and keep one topic per line. For example:

```text
coding
math
```

Choose from `coding`, `design`, `science`, and `math`. Both agents use your edits on the next card. Type `brainbreak next` to try it. Clear or delete the file to return to your saved topics.

| Type in chat | What it does |
| --- | --- |
| `brainbreak --help` | Show all commands. |
| `brainbreak interests` | Find your interests file. |
| `brainbreak setup` | See your settings or change your nickname and weekly updates. |
| `brainbreak done <id>` | Mark a card finished. Find its ID on the card. |
| `brainbreak leaderboard` | See your weekly progress and estimated scroll time replaced. |

Brainbreak stores your settings and progress on your device. If you enable weekly updates, Brainbreak checks public feeds in the background. It uses the cached queue during coding prompts.

<details>
<summary>Install from a local checkout or ZIP</summary>

Open a terminal in the Brainbreak folder. Run `python3 install.py claude` or `python3 install.py codex` to install and answer the setup questions in the terminal. Add `--defaults` to skip the questions. Then open a new agent session.

To try a card without installing the plugin, run `python3 brainbreak.py next` in the same folder.

</details>
