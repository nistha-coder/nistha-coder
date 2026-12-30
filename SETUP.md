# Publish your GitHub profile

1. At https://github.com/new create a **public** repository called `nistha-coder` under the account `nistha-coder`. The repository name must match your GitHub username exactly. If it already exists, use that repository instead and review changes first.
2. Extract this ZIP. Upload the contents (not an outer folder) to the repository root, keeping `README.md`, `data/stats.json`, `scripts/`, and `.github/workflows/refresh-profile.yml` intact. A local Git client is recommended because `.github` is a hidden directory.
3. In the repository, go to **Settings → Actions → General**. Make sure Actions are enabled and the workflow is allowed to write repository contents. The workflow explicitly requests `contents: write` for its own repository; no personal access token or secrets are needed.
4. Open **Actions → Refresh developer profile → Run workflow**. After it completes, reload https://github.com/nistha-coder and verify the values and per-platform dates.

## Using Git (alternative to uploading files)

In the extracted folder, for a new empty repository:

```bash
git init -b main
git add .
git commit -m "Create developer profile"
git remote add origin https://github.com/nistha-coder/nistha-coder.git
git push -u origin main
```

If you already initialized the repository with a README, clone it first and copy these files into the clone instead. Do not force-push.

## Maintenance

- The workflow runs daily at approximately 03:17 UTC (08:47 IST), with a manual run available. Scheduled runs can be delayed or disabled by GitHub after inactivity. The content is refreshed periodically, not on every page view.
- Codeforces and GitHub use their public APIs. LeetCode uses its public-facing, unofficial GraphQL endpoint; CodeChef and AtCoder use publicly visible profile HTML. Those endpoints and page structures can change or block automated traffic. Failed sources keep the previous snapshot and date. If all sources fail, the workflow reports a failure without overwriting anything.
- The initial values are snapshots, not fake live stats. Missing metrics are marked with a dash until retrieved successfully. Resume milestones do not imply a live total or a unique count across platforms.
- The type animation and social badges are externally hosted; the README remains readable if those images are unavailable.
- To edit the text, edit anything outside the `STATS` markers in `README.md`. To test the updater, run `python -m unittest discover -s scripts -p 'test_*.py'`. To regenerate from the local cache without a network connection, run `python scripts/update_profile.py --offline`.
- Support Router is listed without a repository link because its exact public repository URL was not established. You may link it when it becomes available.

## Coding activity

Run `python scripts/charts.py` to refresh the SVGs. The scheduled workflow runs at 03:17 UTC daily. Charts use public LeetCode calendars, Codeforces submissions, and contest history from all four profiles. A failed source keeps its previous cards. Current streaks include yesterday if today is still empty. The best streak covers the last 365 UTC days. Contest graphs use one point per rated contest.

Technology logos are from [Skill Icons](https://github.com/tandpfun/skill-icons).
