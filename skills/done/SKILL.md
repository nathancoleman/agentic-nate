---
name: done
description: Finish this Code session - close its PR if it isn't merged, delete its worktree and branch, then archive the session. Use when the user types /done or asks to wrap up and archive this session.
disable-model-invocation: true
---

# /done

Wrap up the current desktop Code session in this order. Stop and ask the user at any point marked **ask**.

## 1. Look up the session

- `mcp__ccd_session_mgmt__get_session` with `"self"`: note the worktree path and branch.
- `mcp__ccd_pr__get_status` with `"self"`: note the bound PR, if any.
- If no PR is bound, look one up by branch: `gh pr list --head <branch> --state open --json number,url,state`.

## 2. Check for unsaved work

Run `git -C <worktree> status --porcelain` and `git -C <worktree> log @{u}..HEAD --oneline 2>/dev/null` (commits never pushed).

**Ask** before going on if either shows anything: list the files and commits and say they will be lost. Continue only on a clear yes.

## 3. Close the PR

- Merged or already closed: leave it.
- Open: `gh pr close <number> --repo <owner/repo>`. Don't use `--delete-branch` unless the user asks; the remote branch is left in place so the PR can be reopened.
- Stacked PRs: if other open PRs use this branch as their base (`gh pr list --base <branch>`), **ask** first, since closing this one strands them.

## 4. Delete the worktree and branch

Skip this step if the session has no worktree (it runs in the main checkout). Never remove the main checkout.

Run from the main checkout, not from inside the worktree:

```bash
main=$(git -C <worktree> rev-parse --path-format=absolute --git-common-dir | sed 's#/\.git$##')
git -C "$main" worktree remove --force <worktree>
git -C "$main" branch -D <branch>
git -C "$main" worktree prune
```

## 5. Archive

A session with an active Remote Control client can't be archived, so turn it off first. If `get_session` showed `remoteControlState` as "on" or "connecting", call `mcp__ccd_session_mgmt__set_remote_control` with `session_id: "self"` and `enabled: false`. If `startedViaRemoteControl` is true, the switch is locked: skip the call, and if archiving then fails, tell the user to archive the session from the sidebar.

Report in one or two lines what was closed and deleted, then call `mcp__ccd_session_mgmt__archive_session` with `session_id: "self"` and a short `reason` (e.g. "Closed PR #123, removed worktree"). The conversation ends after this call, so report first.
