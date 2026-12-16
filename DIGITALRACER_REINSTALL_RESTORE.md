# Restore DigitalRacer after reinstall

**Read-only startup, 16 December 2026.** GitHub holds the public handover on [`docs/digitalracer-continuity-2026-12-16`](https://github.com/famix23/digital-racer/tree/docs/digitalracer-continuity-2026-12-16). Production is `main`. Opening only production may present the older AGENTS file. The local backup provides private evidence, recovery documents and offline dependencies. Use both. No previous chat memory is necessary for this procedure.

## 1. Protect the existing PC data

Do not wipe the Windows user profile, the DigitalRacer working directories, the separate protected publication backup or the Documents backup when reinstalling. Keep existing credentials in their authorized stores. Never copy browser profiles, environment secrets, Codex auth files or customer information into Git. DigitalRacer data is separate from application installation files.

In PowerShell, locate the original directories. Substitute the owner's actual Documents folder if redirected.

```powershell
$store = Join-Path $env:LOCALAPPDATA 'DigitalRacer\Storefront'
$pub = Join-Path $env:LOCALAPPDATA 'DigitalRacer\Publishing'
$backup = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'DigitalRacer-Handover-Backup'
$docs = 'docs/digitalracer-continuity-2026-12-16'
Get-Item -LiteralPath $backup,$store,$pub -ErrorAction Continue
Get-ChildItem -LiteralPath $backup -Name
```

First read the backup's `START_HERE.md`, local operations supplement and verification receipt. Verify `SHA256SUMS.txt` with the supplied local verifier. Keep the encrypted archive and its separate recovery key private and intact. The default folder names are part of the recovery procedure. Never upload a private backup to the public repository.

## 2. Locate the real repository safely

**Existing checkout, preferred.** Check for local work before synchronization. Confirm that origin is the authorized `famix23/digital-racer` repository without printing embedded credentials.

```powershell
Set-Location -LiteralPath $store
git status --short --branch
git branch -avv
git log -1 --format="%H %s"
$origin = git remote get-url origin
if ($origin -notmatch 'github\.com[:/]famix23/digital-racer(?:\.git)?/?$') { throw 'Check origin before continuing' }
git fetch origin main "refs/heads/$($docs):refs/remotes/origin/$docs"
git rev-parse origin/main
git rev-parse "origin/$docs"
git diff --name-status "origin/main...origin/$docs"
```

Stop on a failed command. Fetch does not merge work. At the checkpoint, `catalog-dec5-reseller90` tracked the correct remote main. Local `main` was divergent. Do not check it out as if current, reset it, automatically stash, delete, rebase or force-push it. Preserve unpublished changes. Check the documentation commit against the private receipt. As of creation only five handover files plus an append to AGENTS should differ from their parent.

**To load the instructions automatically on a clean checkout**, after checking local status and confirming no unfinished operation, use `git switch --detach "origin/$docs"` and reopen that directory in Codex. A detached checkout is for reading only. Record your previous branch first. If the store is busy, dirty or you prefer to leave it unchanged, open the backup's `Knowledge` folder in Codex and read remote files with `git show "origin/$($docs):AGENTS.md"` from the store. Do not copy the documentation into the Worker asset tree for a release.

**Missing checkout only.** Install Git for Windows if needed. Use a new, absent directory. Do not clone over an existing folder. A full repository can be large. This public repository can be read without writing credentials to a URL.

```powershell
if (Test-Path -LiteralPath $store) { throw 'Use the existing checkout procedure instead' }
git clone --filter=blob:none --no-checkout https://github.com/famix23/digital-racer.git "$store"
Set-Location -LiteralPath $store
git switch --detach "origin/$docs"
git status --short --branch
```

If the branch is later removed, use the commit recorded on the backup receipt, the six local Markdown files and the current upstream repository. Never assume that the documentation snapshot is the newest storefront.

## 3. Start Codex in the correct context

Read `AGENTS.md` first. Then, in order, read [the master handover](DIGITALRACER_MASTER_HANDOVER.md), [current status](DIGITALRACER_CURRENT_STATUS.md), [work log](DIGITALRACER_WORK_LOG.md), [operating rules](DIGITALRACER_OPERATING_RULES.md) and this restore manual. Also read `scripts/CATALOG_PUBLISHING_POLICY.md`, `PRODUCT_TITLES.md`, `PRODUCT_DESCRIPTIONS.md`, `scripts/README.md` and private `Publishing/AGENTS.md`. Record gaps and check for newer owner instructions.

Use this opening request if memory is empty.

> Restore DigitalRacer context from AGENTS.md and all five handover files on docs/digitalracer-continuity-2026-12-16. Use the owner’s Documents backup and DigitalRacer private runbook. Compare current Git, live evidence, holds and open PRs with the last verified release. Report completed work, new changes, blockers and the next safe step. Read only. Do not start imports, redesign, deploy, modify checkout or SEO, or send anything.

Before actual development, return to the recorded previous clean branch or create a fresh task branch from the current verified `origin/main`. Keep the local knowledge copy open as the instruction source. Do not base storefront releases on the documentation commit. Re-read changed policies and check `git status` again. Never switch an occupied worktree or discard a change to make it clean.

## 4. Recover private operations only if needed

1. Preserve a healthy `Publishing` tree in place. Compare modification times, release records, expected routes and today's Git state. Do not replace a newer record with a backup. The dated release paths contain scripts, exact source evidence, OCR, image decisions and interrupted work.
2. The local companion identifies the archive format, recovery key, offline Python packages and exact verify/extract commands. Extract only to a new private directory and compare before restoring. Prefer the original working state. No extracted script should run as part of inspection.
3. Restore publication ledgers as a consistent set. Match canonical paths, supplier identities, exclusions, pending actions and remote platform receipts. The older separate DPAPI recovery requires the original Windows profile. Never initialize an empty ledger as a shortcut. Keep social publishing on hold until reconciliation is complete.
4. Restore the private DigitalRacer Agent via its authorized plugin installation if available. Compare version 0.1.1 and the four saved `SKILL.md` files. If unavailable, use the extracted skill directories as read-only instructions or install them through the supported local skills mechanism. Resolve conflicts in favor of current owner, privacy and repository policy. Never paste keys or revive stale grants.
5. The private automation snapshot is evidence only. Check whether the existing job and target thread survived. Do not duplicate, schedule, re-enable or run it from the snapshot. Check the publishing guard and durable records before any future authorized run.
6. Git clone does not restore local hooks. Inspect `.git/hooks/pre-push`, `git config --get core.hooksPath` and the saved hook. It points to a Codex-bundled Python that may disappear. Use the original if working. Otherwise review its paths, choose a tested interpreter and restore a guarded hook only in an authorized checkout. Preserve existing hooks. Never bypass a failed preflight.

## 5. Rebuild the toolchain and connections

- Use Windows x64, Git, Python 3.12 and Node. The latest captured system Node was 24.22.1 and GitHub checks specified Node 22. Preserve tested versions and any compatible local runtimes. Use the offline wheels and locked versions in the local companion for Pillow, lxml, OCR, QR, ONNX and recovery. Verify the new environment before repointing any script. Avoid a global installation over existing dependencies.
- Check `PrivacyVision` resolution, `PYTHONPATH`, the single-worker lock, checkpoint writes and exact evidence paths. A restored release script may hardcode the old Windows profile, branch, prior inventory count or runtime. Inspect and test on a private fixture first. No live acquisition or OCR is needed for restoration.
- Sign in with the authorized GitHub account or connector. Confirm repository, branch permissions and the exact PR state. In Cloudflare confirm the existing Worker project, deployment branch, version traffic, domains and bindings. Use secure provider sign-in. Do not change tokens, credentials, wallets or production state during restoration. Keep antivirus enabled.
- Recheck Search Console domain property through OpenSEO or the owner’s authorized console. Recheck GA4 access and actual tag traffic separately. Verify AdSense decisions in the account. Use Windsor discovery for Facebook and Instagram, Metricool only for approved reconciliation. Reconnect Instagram or X through official authorization if requested. Check Firecrawl credits before spending. Do not assume any previous session survived.

## 6. Prove continuity before continuing

Compare GitHub main with the working branch, open PRs, last deployment and current `inventory.json`, `p/index.json`, `assets/catalog-index.json` and `sitemap.xml`. Check counts, sampled prices and images, canonical routes, checkout links, noindex utility boundaries and the latest completed private archive. Verify that a missing response was not already committed, deployed and recorded. Compare `expected-release-routes.json` to live URLs before processing anything. A later legitimate release supersedes this snapshot.

For a read-only startup, stop after the comparison and summarize drift. Do not launch historical scripts, publish a draft, clear a lock, replay a queue, deploy code or message customers. For the next authorized task use the [gates](DIGITALRACER_OPERATING_RULES.md). Log the precise result and private evidence location. Refresh both handover copies after material changes and verify the new GitHub commit and local hashes again.

