# Public checkpoint workflow

Every completed phase must be committed, annotated, pushed and independently verified. Use the existing [public AIRLOCK repository](https://github.com/bharat24082007-spec/AIRLOCK) only. Commands below illustrate Phase 8 from the repository root in PowerShell. Stop at unexpected ownership, visibility, history, authentication or scanner results. Treat credential and diagnostic outputs as private.

## Preflight

```powershell
git rev-parse --show-toplevel
git status --short --branch
git log --oneline --decorate
git tag --list "airlock-phase-*" --format="%(refname:short) %(objecttype) %(objectname) %(*objectname)"
git fsck --full
gh --version
gh auth status
gh repo view bharat24082007-spec/AIRLOCK --json nameWithOwner,url,visibility,isEmpty,viewerPermission
git remote -v
git fetch --no-tags origin
git ls-remote origin
```

If authentication is absent, the user completes `gh auth login`. If origin is absent, first verify the destination and use `git remote add origin https://github.com/bharat24082007-spec/AIRLOCK.git`. Do not silently repoint another repository. Prefer a scoped Git helper in a multi-account installation. The Phase 5 preflight used GitHub CLI 2.103.2 with a repository-account credential in an isolated process and Git's per-invocation `-c credential.helper= -c "credential.helper=!gh auth git-credential"`. No global account change is needed. Never print or store tokens in evidence, arguments or Git config.

## Privacy and acceptance

Run [acceptance](TESTING.md) and [security review](SECURITY.md). Inspect all blobs reachable from proposed refs, prior commits and tags, author and committer metadata, the index, untracked files, ignored output locations, dependency rights and screenshot contents and metadata. Review the complete diff and use explicit staging paths. Keep private files, profiles, databases, credentials, local logs and binaries out. A fresh public destination requires historical review even when the current tree is clean.

```powershell
git rev-list --objects main
git ls-files -s
git status --short --ignored
git diff --cached --stat
git diff --cached --check
git diff --check
$leaks = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\gitleaks-cli.exe"
& $leaks dir --redact=100 --no-banner .
& $leaks git --staged --redact=100 --no-banner .
& $leaks git --log-opts=main --redact=100 --no-banner .
```

Inspect findings by rule, path and provenance. Record nonfunctional fixtures and public keys without copying secret values. Stop publication on sensitive history, unresolved findings or security-critical failures. Do not suppress rules, override push protection, rewrite commits or force-push. See the [Phase 8 scanner record](evidence/phase8/gitleaks.txt). For a repository containing private ignored lab data, export the exact index with `git archive` of `git write-tree` into a new private directory, verify file count and run the directory scan there. Scan the generated extension separately. Repeat history scanning after commit.

## Checkpoint and verification

Use a privacy-reviewed author identity. Re-fetch before publication. On later phases confirm fast-forward ancestry and existing tag identity first. The initial empty destination also needs the five verified historical annotated tags. Publish only the reviewed refs.

```powershell
$tag = "airlock-phase-8"
git commit -m "airlock-phase-8 incomplete experimental checkpoint"
git tag -a $tag -m "AIRLOCK 0.8.0-dev AEGIS incomplete experimental checkpoint. Detection failed."
git diff --check airlock-phase-7 $tag
& $leaks git --log-opts=main --redact=100 --no-banner .
git fetch --no-tags origin
git ls-remote origin
git merge-base --is-ancestor origin/main main
# Stop if ancestry failed, prior tags changed or unexpected refs appeared.
git push --atomic -u origin refs/heads/main:refs/heads/main "refs/tags/$tag"
git ls-remote origin refs/heads/main "refs/tags/airlock-phase-*"
git rev-parse main $tag "$tag^{}"
gh api repos/bharat24082007-spec/AIRLOCK/commits/main --jq .sha
$object = gh api "repos/bharat24082007-spec/AIRLOCK/git/ref/tags/$tag" --jq .object.sha
gh api "repos/bharat24082007-spec/AIRLOCK/git/tags/$object" --jq .object.sha
git status --short --branch
```

Compare remote branch, annotated object and resolved commit to local IDs. Confirm historical objects match too. Subsequent pushes should normally include only main and the new tag. Report Phase 8 Gate E separately from local test results. A pre-push document cannot attest to its own remote commit. Report the verified SHA and tag after synchronization.
