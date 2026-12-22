---
trigger: always_on
---
# Automatic GitHub Push Rule

Whenever you complete any build, feature, bug fix, or verified file change in this workspace:

1. Verify tests pass (`.\.venv\Scripts\python.exe -m pytest -v -W default`).
2. Stage the intended changes (`git add`) and create a conventional commit (`git commit -m "..."`).
3. Immediately push to `origin` (`https://github.com/Faysal-vibeCode/public-free-question-apis.git`) on the current branch (`$env:GIT_ASKPASS = ""; $env:VSCODE_GIT_ASKPASS_NODE = ""; $env:VSCODE_GIT_ASKPASS_MAIN = ""; git push -u origin HEAD`, or run `.\scripts\sync-github.ps1`).
4. Confirm the push succeeded and report the pushed commit hash.
