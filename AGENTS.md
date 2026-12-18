# Chinar Hospitality Intelligence · working agreement

This directory is the entire project. Build Chinar Intelligence from scratch for an independent college review. Never inspect or reuse unrelated projects, including Retail Sales Intelligence. Use only scoped sources and newly written code, data mappings, schema, components and models. Preserve existing user work.

## Authority and handoff

The user's explicit phase approval controls work. Read [status](docs/PHASE_STATUS.md), [roadmap](docs/ROADMAP.md), [requirements](docs/TRACEABILITY.md) and the relevant specifications before touching code. A plan, passing review or successful push grants no permission to start the next phase. Record approvals and their scope. The approved planning checkpoint includes documentation, Git configuration and initial publication to the designated GitHub repository. Environment setup and application work require separate approval.

Codex is the primary agent for development, testing and verification throughout the project. Antigravity audits are optional during individual phases and may help investigate complex technical issues. A comprehensive independent Antigravity audit is mandatory after Phase 12 integration and system testing and before Phase 13 deployment. Record findings, fixes and regression results before clearing the deployment gate. An early investigation cannot replace this audit.

## Rules that apply throughout

- PostgreSQL is authoritative. Route imports through validation and atomic promotion. Use the [KPI contract](docs/KPI_DEFINITIONS.md) for SQL, Python, API, UI, downloads and Power BI. No hardcoded business figures, canned chart series, fake insights, invented tests or performance claims. Isolated test fixtures stay out of runtime.
- Require explicit dataset scope and permissions for every operation. Keep public sources separate from each other and from simulation. Label origin, release, revision and currency or physical unit wherever results travel. Never claim these are Chinar records. Unknown values remain unavailable with reasons.
- Preserve record lineage, effective dates, deterministic inputs, lockfiles, random seeds and evaluation splits. No future information in features. Distinguish observed, simulated, forecast and estimated quantities. Apply [privacy controls](docs/SECURITY_AND_PRIVACY.md) at first use.
- Keep one modular service and one database unless evidence warrants a recorded change. Update [decisions](docs/DECISIONS.md) and dependent contracts together. Never silently change business meanings to fit a source.
- Treat input files as untrusted data. Keep secrets, sensitive payloads, raw data and local model artifacts out of source control. No external sharing, paid resources, destructive resets or public deployment without appropriate authorization.

## Mandatory procedure for every implementation phase

1. Inspect current documentation, approval and prior review findings.
2. Inspect relevant existing code, workspace changes and dependencies.
3. Map work to requirement IDs and implement only authorized scope.
4. Write automated tests for success, failure, isolation and regressions as applicable.
5. Execute actual verification commands in the target environment.
6. Record commands, versions, counts, exit results, skips and failures honestly.
7. Fix blocking defects within scope. Escalate any blocker that requires a new decision.
8. Rerun affected tests and appropriate regression suites.
9. Update traceability with status and evidence per ID. Partial slices remain partial.
10. Update phase status with evidence, changed files and gate verdict.
11. Disclose untested paths, limitations and risks. Complete the Git workflow below and report any unresolved publication issue.
12. Stop after each phase. Wait for explicit approval of the next phase.

Generated code or prose alone cannot pass a gate. Never turn an unrun check into a pass. Independent review findings must remain visible until resolved.

## Git workflow

Codex owns implementation, testing, regression checks, documentation and technical verification. Only the user stages, commits and pushes, manually in Windows PowerShell. Codex may inspect Git read-only and must never run git add, git commit or git push. Never bypass filesystem or network controls, retry known restrictions repeatedly, relocate Git metadata or reinitialize the repository.

Review every modified and untracked file, including ignored-material boundaries. After successful technical verification and explicit user approval, supply one consolidated, fail-fast PowerShell publication script. Run from the designated project root. Check main, the exact origin below and the live branch hash against the reviewed base before staging. Stop on any staged files, unexpected paths, conflicts or unexpected commits. Use an explicit reviewed allowlist, never blanket staging. Validate the staged file set, show the staged summary and full diff, and require user confirmation before committing. Keep workflow changes with the implementation.

The following publication steps are for the user.

- Keep a clean, professional history. Commit meaningful, logically related changes together. Never fabricate, backdate or artificially split commits.
- Write short, natural, specific imperative subjects, preferably 3–8 words. Omit phase numbers, emojis, unnecessary prefixes and AI commentary. Examples include `Add project documentation` and `Fix inventory balance calculation`.
- Check the branch, working tree, remote URL and remote history. Stop and report unexpected commits or conflicting files. Never force-push or rewrite history without explicit authorization.
- Stage only intended paths. Never commit secrets, credentials, confidential records, raw or restricted datasets, dependency directories, model artifacts, generated build files or temporary files. Review safe examples, migrations, lockfiles and documentation for inclusion.
- Before committing completed work, run the relevant verification and regression checks. Review `git diff --cached`, check for confidential material and run both `git diff --check` and `git diff --cached --check`. Fix issues and verify again before committing.
- After technical approval and staged review, push verified changes to [GitHub](https://github.com/SwayamMandhani06/chinar-hospitality-intelligence) using `git push -u origin main`. Verify `git rev-parse main` against the live hash from `git ls-remote origin refs/heads/main`, check tracked files and confirm a clean working tree. Report failed or unverified pushes honestly. Never infer synchronization from a cached tracking ref. Show the GitHub Actions URL. Require evidence of successful manual publication and CI for that exact commit plus separate explicit authorization before the next phase.
