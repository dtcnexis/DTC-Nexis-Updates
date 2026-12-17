# GitLab verified; server enforcement still blocked — 17 December 2026

This checkpoint supersedes the older GitLab tool/access blockers. Read the [actual access and activation report](reviews/infrastructure-20261217/ACTIVATION_STATUS_AR.md) and [sanitized API evidence](reviews/infrastructure-20261217/ACCESS_VERIFICATION.json). The prior implementation and recovery evidence remain valid; no code was rebuilt.

- GitLab tools now work: `jamilsy` (45047548), private `waves4it/dtc` (89676666), Maintainer (40). Main is `1ccc2acfea678469ae041c1d285b7d6be277a3e2`, protected, but the account can push directly. Reconnection is not required.
- The four historical design/feature tags exist but all return `protected=false` on GitLab. Required successful pipeline before merge is false. No main pipeline exists in the visible listing (total 0), no root `.gitlab-ci.yml` at this SHA, and no custom CI path. This does not disprove external Deploy Panel auto-deployment; webhook/protected-rule administration is not exposed by the connector. No GitLab settings or refs changed.
- GitHub account role is admin, but its managed integration excludes Administration access. Fresh branch metadata reports **both main and experimental/cloud-library unprotected**, with protection disabled and status-check enforcement off. Prior denied protection/rulesets/billing calls were not repeated. The integration permission issue and prior private-repository feature/plan issue remain separate.
- GitHub collaborator inventory still lists only jamilsy. GitLab also has human Maintainer `omarkara` and Owner `waves4it`, plus a project bot. No independent review/approval of dd74ff0 is established by membership; no new account access, messages or review requests were made.
- Website remains clean at **dd74ff0dafb378f4b4728e52759d7fa4ad05a729**, tree **6b4fa5bcd96144b1736238a07a67466dfac6323f**; original `.githooks` remains active. Actual GitHub review branch is still **217939f5d0ee77f2b1036f277cbddf8cf7ecc507**. This report save does not save the website code. Existing Drive recovery is unchanged.
- No repeated 111 tests, new backup, website-code change, V4 activation, bypass push, production-data change or deployment. Server rejection testing and GitHub Actions on dd74ff0 remain **not run**, because no formally approved independently enforced transition is active. A protected GitLab branch permitting direct Maintainer writes is not proof of release admission.
- GitLab project metadata unexpectedly included a runner-registration credential that appeared in tool output. Its value is omitted from all persisted evidence. Review/reset of that credential is an outstanding security follow-up; no credential mutation was attempted.

**Remaining requirements:** authorized GitHub Administration access limited to Web and confirmation of private-repository protection availability; actual independent final-head approval; an externally controlled pinned verifier/attestor and enforceable GitHub/GitLab write restrictions. GitLab role expansion is not established as necessary. Exact read/write settings and approval boundaries are detailed in the report. Protection remains **proposed / unapproved / inactive**. Do not retry connection setup or bypass the existing gate.

---

# GitLab connection confirmed; project tools unavailable — 17 December 2026

This checkpoint supersedes the older statements that GitLab is uninstalled or unconnected. The plugin directory now reports **GitLab (Beta): installed=true, ENABLED**. The connection inspector confirms a Primary connection with recorded `api`, `write_repository`, and `openid` scopes. No credential values were requested, read, copied or recorded. ChatGPT's plugin permission remains read actions allowed, changes require confirmation; no setting was changed.

- **Tool availability remains blocked:** this conversation's callable tool inventory exposes no GitLab methods. Installation and recorded scopes do not prove the connected GitLab identity, project access, Maintainer role, protection settings or deployment linkage. No GitLab API request was possible; no denied request was repeated. Do not ask the owner to reconnect again solely because the tools are absent.
- **Source unchanged:** local Web HEAD is still `dd74ff0dafb378f4b4728e52759d7fa4ad05a729` on `experimental/cloud-library`, with a clean worktree. No redevelopment, test rerun, new backup, Web push, GitLab write, production data change or deployment in this phase. Existing recovery bundles and prior test evidence remain the references.
- **GitHub administrative UI remains unavailable:** the last attempt to expose the shared desktop returned `Desktop viewer unavailable for this turn`. A mobile browser sign-in does not authenticate the Cloud browser. Existing GitHub integration access does not establish administrative protection access; prior distinct integration/plan errors remain unresolved and were not retried.
- **Protection remains proposed / unapproved / inactive.** No independent approval or actual GitHub Actions run on dd74ff0 is claimed. Existing independent-review and external enforcement requirements remain mandatory. This documentation save is not a website-code save or activation.

Next step: make the already connected GitLab tools available to this conversation, then perform read-only identity/project/protection/member checks. Refreshing or reopening the conversation may refresh tool availability but is not a verified fix. Do not uninstall/reconnect, broaden scopes, create credentials, recreate code or bypass hooks. Preserve this Cloud workspace and dd74ff0. GitHub administrative enforcement availability and independent final-head review remain separate unresolved prerequisites.

---

# Recovery secured; administrative handoff pending — 17 December 2026

Reference: **DTC-NEXIS-INFRASTRUCTURE-MASTER-20261217**. Current source remains **dd74ff0dafb378f4b4728e52759d7fa4ad05a729** with clean tree `6b4fa5bcd96144b1736238a07a67466dfac6323f`. No code changes or repeat of the 111-test suite in this phase. This section supersedes earlier statements that dd74ff0 has no off-machine recovery package.

- **Actual code preservation completed:** [DTC-NEXIS-dd74ff0-from-3b0ede4.bundle](https://drive.google.com/file/d/1NAQJxN8HCZShDGZo72Vd8ZHhafe6KHnT/view?usp=drivesdk), **24000 bytes**, SHA-256 **2ddf51b4bccc312b1e8c249457085de7ef36a9b6df2da1bf58f9f241a803d85c**, in the existing private project backup folder. Drive metadata confirms the same digest, size, parent and unshared state. Only the specifically authorized incremental bundle was created; the original 3b0ede4 bundle remains untouched.
- Required base: **3b0ede4a77481d93f8f9f1f789db1befd6678175**. Reach it using GitHub base **217939f5d0ee77f2b1036f277cbddf8cf7ecc507** plus the [existing 15568-byte bundle](https://drive.google.com/file/d/1V7_LDawH_o5wmCnRms_iHLv3FoBiGV1K/view). The 6c56fcc/a349602/3b0ede4 ancestry was checked and retained.
- Bundle verification and isolated restoration passed. The restore checkout **did not contain dd74ff0 before importing the bundle**; afterward HEAD/tree matched, worktree was clean and full git fsck passed. This was an isolated copy on the same Cloud machine, **not an independent second Cloud environment**. Original hooks were enabled, never bypassed.
- [Recovery receipt and operational instructions](reviews/infrastructure-20261217/RECOVERY_DD74FF0_AR.md) and [machine-readable evidence](reviews/infrastructure-20261217/recovery-dd74ff0.json) are the current recovery addendum. The older note inside Web OPERATING_MODEL at dd74ff0 predates this backup and is superseded by this checkpoint; no unnecessary website commit/bundle was created for a wording change.
- **Web GitHub still at 217939f**, verified by remote read. Drive preservation is real code backup, but is not a website GitHub push or activation of safe-save. No GitHub Actions run evidence exists for dd74ff0, and no server rejection/second-machine resume/approved Windows visual result is claimed.
- **Existing reviewer inventory checked:** GitHub CLI paginated all Web collaborators and returned only `jamilsy`, admin. The current creator account cannot be its own independent reviewer. No other qualified Web account was found; GitLab membership is still unverified, not assumed empty. No invitations, review requests or permission changes.
- GitHub CLI identity is jamilsy/74399489; its authorization metadata contains no recorded OAuth scopes establishing broader administration access. The connector rejected the collaborators URL as unsupported (400); CLI successfully read the actual list. Previously denied protection/rulesets/billing calls were not repeated with the same authority.
- **Requested GitHub UI inspection is blocked at sign-in:** settings displayed signed-out 404, then the official GitHub sign-in page. The tab is handed off for owner sign-in within Cloud Browser; no credentials were entered/read, no settings changed. This does not establish feature availability or repository nonexistence.
- **GitLab connection requested explicitly:** the available connector still reports unconnected; the secure connect action was offered. Await completion through the service, not passwords/PATs in chat. No account access expansion or purchase. Owner-supplied Maintainer/main-protection information remains recorded but not independently read back.
- Transition remains **proposed / unapproved / inactive**. No independent approval URL; no change to GitLab/main, hosting, production data or live site; no deployment. Existing V1–V3, 112 files, history and V4 review-only status remain intact.

Owner actions needed once: complete GitLab connection with the existing account; sign in to GitHub in the handed-off Cloud Browser and tell the assistant to continue; provide an actual independent reviewer (none found among existing Web collaborators). Any necessary addition of reviewer access or change to protected-main permissions must be proposed concretely for approval first. No server-owner involvement is currently established as necessary. Do not retry failed API requests or bypass hooks while waiting.

---

# Implemented infrastructure repair — 17 December 2026

Reference: **DTC-NEXIS-INFRASTRUCTURE-MASTER-20261217**. The owner's latest instruction authorizes implementing the reviewed defects; it does not waive independent approval, activate V4, authorize bypassing old hooks, or authorize production deployment. This section is the current resume point.

- **Local Web HEAD: `dd74ff0dafb378f4b4728e52759d7fa4ad05a729`**, on `experimental/cloud-library`. Preserves 217939f → 6c56fcc → a349602 → 3b0ede4 → dd74ff0. Clean worktree. Original pre-commit guard passed with all 112 protected files intact. No card, runtime UI, data, old approval, tag, lockfile or hook changes.
- **Actual Web remote HEAD remains `217939f5d0ee77f2b1036f277cbddf8cf7ecc507`.** New source is local only. Do not equate this Updates report save with saving the website code to GitHub. No website push/API workaround, GitLab push, main/website-data change, merge, production workflow, deployment or new backup.
- Fixed the Website/Web mismatch, added immutable V1–V3 site verification from Git objects, current-run/current-head API validation, native Git ref checks and explicit remote-state validation. Review CI now covers every file on its allowed branches, pins setup/upload action commits and uses Node22; it retains all existing tests.
- Added read-only development preflight, complete new-object/history scanning with redacted credential findings, an outside-checkout pinned-policy loader, and API-based release admission requiring independent exact-head review, owner decision and attestations from a dedicated trusted application. **These are implemented/tested candidates, not an installed trusted service or active server enforcement.** Generic Actions status cannot itself authorize a release.
- **Node22.24.0 verification: 111/111 passed, 0 failures, 0 skips**, including rejection cases and the existing 22 portable website checks. Earlier affected infrastructure suite: 87/87 on Node24. Actual Node22 smoke test served HTTP200 on non-loopback IP at 0.0.0.0:3000; RSS 56752 KiB, not evidence of remote container-limit enforcement. Build syntax check passed for 32 modules. No redundant browser/card rerun; runtime was unchanged.
- Exact committed candidate scan: **64 new Git objects / 4 unpublished commits**; no known credential-pattern findings. Immutable reader verified 112 protected files and all four remote tag objects. Full external archive and approved Windows visual checks remain unverified. Pattern scanning does not guarantee discovery of every encoded secret.
- Deployment contract: `.nvmrc`=22; build/start and lockfile preserved. Deploy Panel must supply PORT=3000 and HOST=0.0.0.0 and enforce 1 GB. Added db:deploy no-op for the currently schema-free website; it refuses a newly introduced schema without an approved migration runner. No PostgreSQL/Redis connection or invented migration, and no custom Dockerfile.
- Details, real test log and hashes: [implementation report](reviews/infrastructure-20261217/IMPLEMENTATION_AR.md), [111-test Node22 log](reviews/infrastructure-20261217/node22-tests.tap), [exact manifest](reviews/infrastructure-20261217/implementation-manifest.json). Web's existing OPERATING_MODEL.md was updated in dd74ff0.
- **GitLab owner-supplied update:** jamilsy is Maintainer; protected main at 1ccc2acf; Maintainer push/merge enabled, force-push disabled, no protected tags or mirroring. This supersedes “owner permissions unknown,” but has not been independently read in this session: GitLab connector remains uninstalled/unconnected. No extra access or server-owner intervention was requested by assumption. Direct Maintainer pushes would remain an alternate production route until actually constrained by an approved policy.
- **New access evidence:** classic GitHub `branches/main/protection` GET returned 403 `Resource not accessible by integration`. This is distinct from the earlier Rulesets feature/plan 403. Neither proves which alternative the private repository can enforce. No repeat of denied Rulesets/billing/runner requests, subscription purchase, visibility or permission change.
- **Recovery limitation:** existing Drive bundle remains verified and unchanged at **3b0ede4**, 15568 bytes, SHA-256 `be63ac2f30fcd59e3a9a56cf3c42aeb8398594b08df25445c8b1a001f1926586`. It does **not** contain dd74ff0. The latest repair is preserved as a local Cloud Git commit, not an off-machine backup. Do not reset it or regenerate old work. No new bundle was authorized/created.

Remaining activation requirements: authenticated GitLab project read access in this task using the existing Maintainer identity; an administrative source for actual available GitHub protection settings; independent final-head review and externally installed/pinned verifier/attestor with non-bypassable write restrictions; approved visual/archive/release evidence. No request for passwords/tokens in chat. No live Actions run exists for this unpublished head. The real save → Actions → independent cloud resume → enforced release rejection cycle is **not complete**. Transition remains **proposed, unapproved and inactive**; release remains blocked.

---

# Technical review checkpoint — 17 December 2026

Reference: **DTC-NEXIS-INFRASTRUCTURE-MASTER-20261217**. This section supersedes earlier instructions to activate the candidate merely after naming a reviewer.

**Decision: NOT APPROVED FOR ACTIVATION. Transition remains proposed and inactive; no production authorization.** See the [technical review, evidence, activation requirements and rollback procedure](reviews/infrastructure-20261217/REVIEW_AR.md) and [exact candidate manifest](reviews/infrastructure-20261217/candidate-manifest.json). These are engineering findings, not an independent approval record.

- Identity verified through GitHub: `jamilsy` (account ID 74399489), repository permission `admin`. Codex contributed to this candidate and cannot independently approve its own work or record a human approval. Independent reviewer and approval URL remain absent. The owner's review assignment does not waive independence.
- Website candidate remains **3b0ede4a77481d93f8f9f1f789db1befd6678175**, tree `0d253fc8def11b56c9858167a2fd0c76b3321757`, retaining 6c56fcc and a349602. All 15 changed files were inspected and hashed. The website worktree is clean; no candidate code, hook, old approval, visual baseline, data or tag was changed in this review.
- GitHub Web `experimental/cloud-library` still points to **217939f5d0ee77f2b1036f277cbddf8cf7ecc507**. This documentation save in Updates does **not** satisfy the required website code save. No website push was attempted through a bypass. No GitLab/main/website-data write, PR #31 merge or deployment.
- Existing Drive bundle verified: **15568 bytes**, SHA-256 **be63ac2f30fcd59e3a9a56cf3c42aeb8398594b08df25445c8b1a001f1926586**, `git bundle verify` passed; prerequisite 217939f and HEAD 3b0ede4. [Existing recovery bundle](https://drive.google.com/file/d/1V7_LDawH_o5wmCnRms_iHLv3FoBiGV1K/view). No new bundle, old full archive restoration or card redevelopment.
- Current `npm run check:cloud` passed. The 112 protected files have no delta from the candidate base. V1–V3 and their policy files remain unchanged; four pre-import byte differences are still reported, not hidden. Archive verification remains independent and mandatory for the existing release gate; missing originals are not certified as intact.
- New targeted probes found **three invalid Git refs accepted by the proposed classifier**. Existing server gate targets **DTC-Nexis-Website**, not Web, and pins its historical V1 reference; therefore it is not an active Web enforcement mechanism. The new classifier has no trusted external evidence adapter, real ancestry/remote enforcement or secret scan. Review workflow path filters omit protected/operational files. See the report for exact paths and remediation requirements; none of these defects has been silently patched into the frozen candidate.
- Current Web rulesets read returned **403**, with `Upgrade to GitHub Pro or make this repository public to enable this feature.` No plan or visibility change, and no inferred subscription. The earlier denied billing/runner reads were not repeated. Active remote protection has not been demonstrated.
- GitHub Actions query for exact candidate SHA returned **total_count=0**. There is no Actions run link. Prior 22/22 website, 23/23 classifier and 8/8 related browser results are reused as prior local evidence, not rerun or relabeled as remote evidence. The earlier clean clone was on the same machine, not a separately provisioned cloud environment.
- Approved Windows/Chrome 157.0.8103.52 visual comparison is unavailable. The report specifies the matching isolated Windows runner requirements and a nonactivated dual-renderer comparison procedure if an alternative becomes necessary; **no equivalence result or visual approval is claimed**.
- GitLab reading remains unavailable; publishing branch, pipeline/webhook and live-site mapping are unverified. No repeat of the same failed credential probe. Release readiness remains separate from development preservation.
- Operational addendum and rollback requirements are in the review report. Web `docs/development/OPERATING_MODEL.md` remains part of frozen 3b0ede4; changing it or candidate code requires a new exact-head review before activation. Do not treat its classifier descriptions as proof of server enforcement.

Required interventions are collected once in the report: an actual independent technical reviewer; an authorized, supported private-repository enforcement mechanism; GitLab project read access and administrative Actions/usage/runner visibility; and the approved visual environment or independently evidenced/approved alternative. Never ask for passwords or tokens in chat. Do not continue by bypassing old hooks, accepting candidate-supplied approval JSON, buying services, or making the repository public.

The system has **not** passed save → Actions → independent approval → isolated cloud resume → enforced release rejection. It is not fixed or release-ready. Existing code remains recoverable from the already verified bundle.

---

# Current architecture checkpoint — DTC NEXIS

This section supersedes earlier unknown-platform and local-only-preservation notes.

## Fixed platform ownership and source

- Owner-designated: GitHub for development/code/data/status, GitHub Actions for tests, GitLab `https://gitlab.com/waves4it/dtc.git` for approved releases only, Google Drive for backup/archive. Live URL `https://dtc.waves4it.com/`.
- Website candidate: **3b0ede4a77481d93f8f9f1f789db1befd6678175**, local `experimental/cloud-library`. Retains a349602 and 6c56fcc without redevelopment. Remote website remains 217939f; the new commits are not on GitHub because the existing pre-push gate has not been bypassed. Candidate source is now preserved off-machine in the verified Drive bundle below.
- Implemented in Web: `.github/workflows/cloud-review.yml`, `playwright.cloud-review.config.mjs`, `qa/transition/lifecycle.mjs`, its rejection tests and `docs/development/OPERATING_MODEL.md`.
- The new workflow is a read-only, non-deploying review workflow with branch/path filters, superseded-run cancellation, 15-minute timeout, two workers, no retries and 7-day report retention. It reuses existing tests. No GitHub Actions run has occurred yet: source has not been pushed. Local validation is not Actions evidence.
- The lifecycle classifier rejects non-development destinations/refs, tags, deletes, non-fast-forward saves; release checks reject inactive/unanchored transitions, self/stale reviews, skipped/failed/untrusted/wrong-head checks, wrong renderer, absent owner approval and missing restore verification. It is a pure candidate validator, not a push command or approval service; inputs must eventually come from a trusted control-plane verifier, never candidate-supplied JSON.
- **Formal transition remains INACTIVE pending the named technical partner's independent exact-candidate review.** Reviewer identity was requested; none supplied. Existing hooks, V1–V3 approvals, 112-file guard, protected baseline hashes and V4 review status remain untouched. No policy-root change, hook override, --no-verify, alternate API source push, production-data activation or PR #31 merge.

## Verification and economy

- 23/23 lifecycle rejection tests passed. Reused the prior 20/20 full functional results because card/runtime code did not change in this phase.
- Clean checkout at `/workspace/scratch/cloud-resume-review`, installed from lockfile with npm ci, enabled existing hooks: check:cloud passed, portable suite 22/22 passed, lifecycle23/23 passed. New browser config discovered all 20 existing cases; executed the eight relevant AR/EN/SV/no-car bearing cases on desktop/touch phone: 8/8 passed. No snapshots were refreshed.
- This was a fresh clone on the current cloud machine, not a second independently provisioned cloud environment. Approved Windows pixel checks and the real full save→Actions→review→GitLab cycle have NOT completed. Do not mark the architecture fixed or release-ready.
- Local Git packs: Web ~189.02 MiB plus loose objects; Updates ~59.10 MiB plus loose objects. Web reports one 4 KiB worktree-metadata `refs` garbage entry; no cleanup/destructive Git maintenance was attempted. Existing history and 259 tracked image/archive files were not duplicated or rewritten.
- Plan read returned null. Organization billing usage and repository runner-list APIs both returned **403 Resource not accessible by integration**. The account tier, remaining minutes/storage and runner availability are unverified. Do not infer free/paid limits, repeatedly retry these endpoints or buy services.
- Live URL GET succeeded: HTTP200, 13004 bytes, SHA-256 `56f80bb3ae6ba1d6663ed9cf3841f004232166faa6555feb998512b3b6915333`. This proves availability only, not its release SHA or GitLab pipeline linkage. GitLab `ls-remote` failed because no HTTPS username/credential was available; no ref/pipeline/hosting change attempted. GitLab connector connection was suggested to obtain project/pipeline read access; it has not been confirmed connected.

## Permanent recovery of unpublished work

Exactly one new small incremental bundle, not another full backup:
[Drive DTC-NEXIS-3b0ede4-review.bundle](https://drive.google.com/file/d/1V7_LDawH_o5wmCnRms_iHLv3FoBiGV1K/view)

- Parent: existing private owner-controlled DTC-NEXIS-BACKUP folder. No duplicate found before upload. Initial automatic review rejected the upload because folder ownership was unestablished; full metadata then confirmed sole owner and not shared, and the same upload succeeded without changing destination or sharing.
- Bytes **15568**; SHA-256 **be63ac2f30fcd59e3a9a56cf3c42aeb8398594b08df25445c8b1a001f1926586**. Both size and digest matched Drive metadata after upload.
- Contains HEAD **3b0ede4a77481d93f8f9f1f789db1befd6678175** and requires base **217939f5d0ee77f2b1036f277cbddf8cf7ecc507**, already on GitHub. `git bundle verify` passed from the clean checkout. Full backups created earlier remain unchanged.
- Recover in a new cloud checkout: clone Web from GitHub with full history/tags, download the Drive bundle and verify its SHA-256, run `git bundle verify /path/to/bundle`, then `git fetch /path/to/bundle HEAD` and `git switch -c review/recovered-lifecycle FETCH_HEAD`. Verify HEAD equals the full candidate SHA, enable `.githooks`, run npm ci and documented checks. Never substitute main or rebuild cards. An archive is not release authorization.

## Exact remaining interventions

1. Identify the independent technical partner/account to review the candidate policy transition before activation; existing protected hooks remain in force.
2. Connect GitLab with access to waves4it/dtc to verify its publishing branch/pipeline and existing live mapping. No need to create hosting or a new platform.
3. An organization administrator must provide/read GitHub billing usage and Actions runner availability; current integration lacks those read permissions. No permission increase was made.
4. Provide the already approved Windows website renderer or independently approve a formal renderer migration that preserves old baselines. Do not label Linux functional checks as pixel acceptance.
5. PR #31 and technical data still require their existing independent exact-head approvals; production channel remains unchanged.

Central status is saved on the existing Updates review branch only. Deployment: **NOT PERFORMED**. Safe-save/protection transition: **PREPARED AND LOCALLY TESTED, NOT ACTIVATED**. Latest source is preserved in Drive for recovery even if this cloud session ends.

---

# Current execution status — DTC-NEXIS-MASTER-LIBRARY-20261217

This section supersedes earlier next-step instructions; historical audit follows below.

## Verified source and progress

- Web local head: **a349602eb19dd5391e506b4b143740a5551a6ec4** on `experimental/cloud-library`, based on retained `6c56fcc279aecbb7939ca4079f49f128d5f79061`. Worktree `/workspace/DTC-Nexis-Web`. Local commits are not on GitHub: the remote remains `217939f5d0ee77f2b1036f277cbddf8cf7ecc507`. No missing local changes were found and no December archives were reapplied.
- Added vehicle/position-scoped spare-part search to the standalone bearing card using the existing thansen.se search helper. Keeps Google/YouTube/PDF, four positions, all three languages, original nested guides and no-VIN behavior. Missing vehicle identity produces no part search. No guessed OE number or compatibility claim.
- Final full functional run: **20/20 passed**, desktop 1672x941 and touch phone 390x844, including AR/EN/SV, no-car, reload, edit/clear, wheel/door/cover and supplier-reference tests. Linux Chromium functional evidence only; result `/workspace/bearing-functional-results.json`. This supersedes the earlier interrupted partial test run.
- Added `test:website-scope`: **22/22 passed**. Website runtime has no references to the original archive paths. Historical inventory consists of 70 Web_Trial files and 316 RC/archive files. The portable suite fixes Windows path parsing in the copied website asset test, retains the other website unit behavior, and verifies current/index UI protection plus immutable Git source evidence. Four historical byte differences remain reported honestly. Added `test:archive -- ORIGINALS_ROOT`: separate real-byte validation of all 386 historical originals; missing originals remain an error.
- **The website/archive split is a tested proposal, not activated in the enforced gate.** V2 pins `qa/unit.test.mjs`; V3 pins `qa/ui-lock-core.mjs` and `qa/headlight-transition-policy.json`. An attempted narrow migration was rejected by the existing hashes. Those three files were restored byte-for-byte; no V1–V3 approvals, tags, hooks, gate commands, workflows, protected assets or V4 proposals were changed. See Web `qa/WEBSITE_SCOPE.md`. Adopting the split requires a separately reviewed/anchored protection-policy transition; do not delete checks, edit old approval hashes, or treat a green auxiliary suite as permission to push.
- Build32, staged `check:cloud`, and the existing pre-commit guard passed. No repeat push was attempted after the known unchanged gate blocker. Website code remains local. The approved visual tests explicitly require win32/Chrome157.0.8103.52; they test the website, not the retired Windows product. No approved pixel comparison or deployment has been completed.

## Data and PR #31

- Read-back: PR #31 remains open/unmerged at `17c735254440c95532995b2b40275f548669c6b1`, mergeable=true, **zero submitted reviews**. Its 1969-record content is byte-identical in the review branch. Publisher `ci/authorize_website.py` requires an independent write-authorized approval at the exact head; current owner publication authorization does not supply that missing GitHub review. No self-approval or merge was performed.
- Published data remains `97235fc6134a6bce14b978927b5c12b1f45f7771`: all 13 channel sections empty. Existing review snapshot already fills all 13 with 2055 records: DTC1969, engines44, models13, years12, makes3, can-bus2, fuel-types2, fuses-relays2, obd2=2, sensors-multimeter2, transmissions2, trailer-7-pin1, trailer-13-pin1. No need to regenerate or duplicate this content. Nonempty is not equivalent to independent technical approval.
- 3 publisher tests passed; master integrity passed with 9589 records/53 files/12 diagnostic notes. Existing ECU39 and DTC2141 website data remain unchanged. Candidate content SHA-256 stays `4aa163d01a5ba7917320d1ce3971d96587923beaa1182eeef978a4bfd790e9f7`.
- Remaining technical gaps: independent source/translation review, vehicle-specific torque/timing/pinouts and Opel workshop evidence. No values were invented to fill a checklist. These records must remain review-only until their source and approvals are sufficient.

## Deployment and prerequisites

- GitHub metadata: Web and Website both have `has_pages=false`, no homepage URL. The older Website repository description says experimental/no deployment. Web has validation workflows, not an identified website publisher. Central data publication is confirmed in Updates main -> website-data, consumed by `central-library.mjs`; this does not establish the website hosting target.
- Requested the actual live URL and publishing repository/branch from the owner, plus access to the already approved Windows website renderer and an independent reviewer for #31. No answers received yet. No platform, hosting, permissions, GitLab, main or website-data changes were made.
- The user now authorizes a restorable backup before a gated publication; the prior no-new-backups instruction is superseded. Development/data Git bundles were created and independently restored successfully under `/workspace/backups/DTC-NEXIS-MASTER-LIBRARY-20261217`; `MANIFEST.json` records SHA-256, branch, commit and tree IDs; both temporary restore clones passed `git fsck --full`. Website backup head is `a349602eb19dd5391e506b4b143740a5551a6ec4`; data backup head is `470b4965e93292033ad6e3443d299b62d848a769` (before the documentation-only status update). `RESTORE.md` contains recovery commands. They are **not a backup of an unidentified live host**. Live-site backup and live behavior verification remain blocked until the target is established.
- Next action: resolve the concrete protection-policy transition, approved website renderer, independent data review and deployment target. Continue from the local Web head above, not from main or an old archive. Publication status: **NOT DEPLOYED; NOT RELEASE-READY**.

---

# DTC NEXIS — cloud continuation

Reference: DTC-NEXIS-MASTER-LIBRARY-20261216. Session: 2026-12-17.

## Confirmed remote revisions

- Website `dtcnexis/DTC-Nexis-Web/main`: `1ccc2acfea678469ae041c1d285b7d6be277a3e2` (approved V3 clock). Clean checkout; no website edits in this session.
- Website `feature/oil-service`: `4587a0f`; this is an older divergent feature branch, not the latest complete website. Its common ancestor with main is `0e172f6`; its remaining change is in `dist/app.mjs`. Do not replace main with this branch. Home selection and localized return are already in the common history.
- Updates main: `1fc1a9bd78e3a180321c290183cd9d1aeb07b299`.
- PR #31 reviewed content head: `ba189b7aa511bcb8cdae33f75cb373d6776f5067`, branch `release/first-1969-dtc`. Open, unmerged at inspection. This status file is documentation added after that content head.
- Published data branch: `97235fc6134a6bce14b978927b5c12b1f45f7771`.

## Executed verification

- `python -m unittest discover -s ci -p test_website_library.py`: 3 passed.
- `node ci/verify_master_data.cjs`: passed, 9,589 archive records in 53 source files, 12 enhanced notes; source paths and original fingerprints preserved.
- Built PR #31 with `ci/website_library.py` against the actual `website-data:current.json`: passed. 1,969 unique IDs with nonempty EN/AR/SV/source fields; changed content file only `website-library/sections/dtc/first-1969.json`. Section content SHA-256: `0ca9ff1a5e94d32ef7b2c7addb04e39e8641cb1a201d78183f68d2bcaf474431`.
- Confirmed published channel has 13 empty sections. Candidate fills only `dtc`; remaining empty: can-bus, engines, fuel-types, fuses-relays, makes, models, obd2, sensors-multimeter, trailer-13-pin, trailer-7-pin, transmissions, years. These are channel counts, not a claim that the website's bundled library is empty.
- Website bundled data retains 39 ECU records, 2,141 DTC definitions and 37 engine variants. Website data validation passed for all nine datasets.
- Website `npm run test:premerge` was actually attempted. After resolving proxy access for lazy Git objects: feature-policy 7/7 passed; UI lock verified 112 protected files and fixed tag; syntax passed for 26 modules; unit tests 18/19 passed.

## Blocking issue and test limits

The remaining unit test (`qa/unit.test.mjs`, original external-source integrity) reads absolute paths from `evidence/source-before.json`, including `C:\Users\Jamil Arkawi\Documents\ChatGPT\DTC_Nexis_Web_Trial\dist\app.mjs`. Those original-machine files are absent on this Linux cloud workspace. The gate failed with ENOENT. No test was skipped, weakened, or rewritten; no substitute original was fabricated. Subsequent premerge stages and browser/visual tests did not run. Existing visual policy also requires the approved Windows/Chrome renderer. Retiring the Windows product does not by itself migrate this test dependency.

Website pushes/merge/deployment remain blocked pending an approved portable integrity-verification solution or access to the existing approved verification environment. Do not follow the older commit message suggesting skipping the Windows pre-push check. No claim of full desktop/mobile/AR/EN/SV acceptance is made for this session.

## Remaining work and next step

1. Resolve the external-original integrity gate without removing its coverage or changing approved baselines. Preserve V1–V3 and any V4 material; do not activate unapproved V4.
2. Continue from current website main; review only the outstanding Oil Service delta if needed, rather than replaying shared history.
3. Use existing gap inventory on `review/website-library-gaps-20261125` (`bd96bc6`, `reviews/website-library-20261125/`) and existing review batches. Do not regenerate the archive. Source and scope each technical addition before activating any of the twelve remaining channel sections; retain shared vehicle/engine identifiers.
4. PR #31 requires independent final-head approval plus the owner's final publication authorization. Its publisher automatically advances the live data channel after an authorized merge. Do not merge as a mere save operation.
5. Complete technical cards and vehicle-specific references incrementally after the verification blocker is resolved. No new specifications were invented. Opel camera case remains pending a located authoritative case reference; a narrow search of the Opel brand archive did not establish it.

## Save and deployment policy

This document is saved on the existing Updates review branch `release/first-1969-dtc`, not main or website-data. The reviewed workflow publishes only from main, so a push here is a review save, not publication. Confirm its commit with `git ls-remote origin refs/heads/release/first-1969-dtc`; the commit containing this file is the continuation checkpoint.

No website runtime, design, data-channel content, GitLab deployment, hosting, permissions, or Google Drive archives changed. The live website was not revalidated and no deployment is claimed. No backups were downloaded or modified. Repository checkouts are working copies, not new archive copies.

## Cloud continuation after 17c7352

Continue on Updates `review/technical-library-20261216` (forked from the verified #31 checkpoint 17c7352) and Web `experimental/cloud-library` (based on 1ccc2ac). This keeps the separate library review out of PR #31. The previous note about saving on the release branch applies only to the initial audit. No merge or publication.

Web commit 6c3e0744a57c7fe2cc4cd1577cace93642157425 verified on GitHub. `npm run check:cloud` passed including the index, fixed UI guard, V1 evidence and all 70 original website Git blobs. 66 pre-import hashes matched. The remaining 4 differences at import are listed in qa/CLOUD_INTEGRITY.md. Relocation test passed and rejected missing, changed, linked and escaping files. Full external rehash requires the original tree via --originals. The unchanged premerge gate still fails in the protected unit test at the missing Windows path. Cloud review saves are authorized, release is blocked.

The December 15 and 16 review files are absent from Web main. Verified both small incremental archives against their original SHA-256 files and checked their CRC and all 48 + 19 manifest entries. Reuse scoped content only. Protected visual and server changes and V4 proposals remain outside this branch. Next step is to validate the 72 recovered review records and integrate matching into approved card slots.

## Technical data review

Previous remote checkpoint ec582bf. The twelve non-DTC sections now have 86 review records, preserving all 72 December identifiers. Added 7 distinct XC70 engine variants, the model and two 2016 manual year records, plus CAN termination, OBD lamp, lambda supply and CA fuse notes. Completed the V70 M66 fluid and shared oil grade cells. Review-only changes are confined to the twelve JSON arrays. Keep them separate from release/first-1969-dtc.

Checked the linked Volvo V70/XC70 2016 specification tables (LB) and UK oil table including merged cells. UK oil quantities include the filter. LB transmission volumes are reference volumes only. M66 and TG-81SC volumes depend on cylinder count or fuel and stay unset. The Canadian fuse position note requires a matching market. EPA PDF page 387, Kvaser termination and HELLA heater test support the general checks. No generic pin or meter values inferred. Audi erWin and VW pages were reachable. Full independent row-level approval is pending. No verified Insignia case found.

Channel builder passed against #31 with 2,055 records, 13 nonempty candidate sections and SHA-256 4aa163d01a5ba7917320d1ce3971d96587923beaa1182eeef978a4bfd790e9f7. Three publisher tests and master integrity passed. Website decoder and merge verified 5,907 DTC texts, all 2,141 definitions, unchanged ECU data, 44 engine variants and 12 model year rows. Next step is browser integration on the review branch. No release or publication.

## Latest cloud handoff

The active working branches are Web `experimental/cloud-library` and Updates `review/technical-library-20261216`. Confirmed remote Web commits 257dae4a51b48148e4e7e5defe6ab014f827e8fe and dcb1f5cb62823e436c13c9b8645719126dc932c8. Confirmed remote data bc78e2da5a109dc40668e176aef6d2220057c8f4. The commit containing this note is the next documentation checkpoint. Do not copy these changes onto the older feature branch.

- Restored the December review's scoped engine, transmission and oil matching logic into existing dialogs. Added optional vehicle details, component and position search, electrical and sensor topics under wiring, lighting and multimedia under vehicle systems, ECU guidance and a bearing guide inside each wheel position. The original four part buttons, card covers, images, renderer, server and V1–V3 policy are unchanged. No V4 activation. An unavailable NTN link and its press-in instructions were omitted. The two linked Timken PDFs opened successfully.
- Functional testing used Linux Chromium 156.0.8078.79, Playwright 1.65.1 and the isolated review snapshot. Passed 6 browser scenarios in qa/cloud-library.cjs (1672×941 and touch 390×844, AR/EN/SV) covering save, reload, edit, clear, hidden panels, scoped values, links, doors, four wheel positions and 39 ECUs. All 12 functional tests across wheel-cards, wheel-search, wheel-cover and system-card-ui passed using a temporary Chromium configuration. After dcb1f5c's query change, verified 9 P0401 links per language and viewport (54), including fuel and gearbox code without VIN. No external search results were certified as fitting the vehicle.
- Eleven matching and query tests passed. Build checked 31 modules and test:data passed for 9 datasets. check:cloud passed on the staged changes. Mandatory test:premerge verified 112 locked files, passed feature policy and 18 of 19 unit tests, then stopped at the original absolute path. No approved Windows/Chrome pixel comparison ran. For portable verification see Web qa/CLOUD_INTEGRITY.md. Rehashing all 386 external originals needs the full read-only reference tree. The protected V2 unit and V3 gate remain intact.
- To reproduce the browser check, build the snapshot with the Updates ci/website_library.py script using the data commit and the prior website-data current.json. Write the candidate as current.json in an isolated cache outside both repositories. Start Web server.mjs with HOST=127.0.0.1, PORT=8847, DTC_LIBRARY_TEST_OFFLINE=1 and DTC_LIBRARY_CACHE pointing at that directory. Run node qa/cloud-library.cjs with DTC_CHROMIUM set to the Chromium executable. This command checks functionality only.
- Pending work includes independent technical review, vehicle-specific diagrams, missing market/code evidence, the unverified Opel Insignia camera case, and the original release gate. Web main remains 1ccc2ac, PR #31 remains open at 17c7352, the published channel remains 97235fc. No deployment, merge, publishing workflow, hosting change or backup write.

## Phase-one card audit — latest continuation

This section supersedes earlier next-step notes. Current branches remain Web experimental/cloud-library and Updates review/technical-library-20261216. Remotely confirmed starting heads dcb1f5c and 8f4c282, with bc78e2d an ancestor of the data head. No newer remote edits were present.

Confirmed saved Web head 445d9833661252a4ec9ffb7c66121da97414f9f2. It adds 24 wiring-system topics, engine/transmission/fuse/key/timing/torque/service menus, scoped supplier searches, English fuel aliases, optional market context and PDF/YouTube for the original 39 ECU units. Protected artwork, CSS, renderer, workflow and lock files are unchanged. Wiring searches use Google/PDF only. The original source records remain at bc78e2d.

Results and the ordered card table are in reviews/phase1-20261217/REVIEW_AR.md. The 86-record audit is record-audit.json. Web evidence/phase1/cards.json contains six ordered browser runs. Six related vehicle and component scenarios also passed, along with 11 matching tests, 2 topic tests, 32 syntax checks and the nine-dataset check. check:cloud passed. test:premerge still fails on the protected original-machine path after passing the current lock and 18/19 unit tests. No Windows visual approval is claimed.

Live read-only comparison showed the same 16-card order including visible Vehicle Info and Systems Overview. The command describes Vehicle Info as hidden. A clarification is pending, so the existing visibility was retained. The supplemental relay and full workshop-PDF references remain intact. Do not silently hide or reactivate any card.

The old 386-file reference set is not fully available. Reconstructing line endings is not an accepted replacement for the originals. No large archives or binaries were restored. Insignia camera source remains absent after repository and authorized Drive searches, and its pending notice was tested. PR #31 stays open at 17c7352 with no recorded reviews. The data publishing ref and production website were not changed.

Next steps require resolution of the visibility discrepancy, independent technical approval, authorized access to missing original evidence and the approved Windows renderer. Keep production and GitLab untouched. Resume from the commit containing this note and Web 445d983.

## Phase-one closure — current checkpoint (supersedes earlier pending visibility)

Owner's 2026-12-17 follow-up explicitly authorized hiding Vehicle Info, Systems Overview, the supplemental relay card and workshop-PDF card in the guide only. This decision is implemented; do not ask again. No protected design/reference/policy changed and no V4 activation.

- Web `experimental/cloud-library`: **217939f5d0ee77f2b1036f277cbddf8cf7ecc507**, pushed and verified by ls-remote; main remains 1ccc2ac. One runtime file changed: dist/library-dialog.mjs. Original catalogue/routes retained, overview/lighting/multimedia moved into wiring (Google/PDF only), original full-manual search retained in Maintenance, identical StartMyCar reference remains in Fuse & Relay. Main vehicle selection, four home cards, saved vehicle and video toolbar unchanged.
- Actual inventory: guide 16 cards retained, 12 visible and 4 hidden; service 7 visible in its existing section; total 23 cards, 19 visible in their sections/4 hidden. Six technical topics, overview note, bearing guide and guide-video toolbar are nested features, not extra standalone cards. REVIEW_AR.md now gives every card and nested feature its own row and before/after route.
- New checks: six closure browser scenarios and six related save/reload/edit/clear/component scenarios passed in AR/EN/SV on desktop/touch phone. Eleven matching tests passed. check:cloud passed (112 protected files). Mandatory premerge ran: data9, feature-policy7, syntax32 and unit18/19 passed; original absolute Windows-path test failed ENOENT. Remaining gate stages and approved Windows visual checks did not run. Earlier cards.json and unaffected wheel/door tests remain previous evidence, not rerun claims. New evidence is Web evidence/phase1/closure.json.
- Original source inventory: 386 entries, 86 raw SHA-256 matches recovered read-only into /workspace/scratch/originals, 228 missing and 72 different candidates. Exact per-file fingerprints/sources in Web evidence/phase1/external-originals.json. --originals correctly rejected the partial tree with 300 errors. No newline reconstruction or reference changes. Recovery used Git plus 20 matching existing artwork files. Only a small Drive metadata index was fetched; it established no new missing originals. Large archives untouched.
- Required release environment remains win32 Chrome157.0.8103.52, Arial, DPR1, en-US, Europe/Stockholm, approved dimensions and zero-tolerance screenshots. Current Cloud is Linux. Runner availability outside this session could not be queried through the connector. Do not start a new hosting service or weaken the gate. Obtain exact remaining files plus access to the already approved Windows verification environment before rerunning full release checks.
- Data remains byte-identical to bc78e2d. 86 review materials/44 engine records/39 ECUs/2141 DTC definitions/13 nonempty candidate sections preserved. record-audit.json adds developer source review of 13 Volvo oil records and 5 transmission code references, electrical scope and a short independent-review queue. These are not independent approvals. PR #31 head17c7352 remains open, mergeable=true, no reviews; branch unchanged. Opel camera notice remains pending and is tested at its new multimedia location; need original year/equipment/symptoms/diagnostics/repair/outcome record. No repeated Opel search without new evidence.
- This commit saves only the two existing audit files and this status file in Updates review/technical-library-20261216. Confirm the commit containing this section remotely. No push to GitLab/main/website-data and no deployment, channel activation, Drive write, or Smart Archive work. Website-data remains 97235fc. Next steps are human technical approval, Opel source, and the 300 remaining original-file requirements plus approved renderer; the review version is saved, **not release-ready**.


## Standalone wheel-bearing card — current local implementation

Resumed from the explicitly requested Web `217939f5d0ee77f2b1036f277cbddf8cf7ecc507` and Updates `2db462f369db379b9f7d9d900a7e48956c9ac2b7`. No December archive was reapplied. The owner explicitly requested a standalone bearing card and prohibited bypassing protection, publication and new backups.

- Implemented Web local commit **6c56fcc279aecbb7939ca4079f49f128d5f79061**, branch `experimental/cloud-library`, working copy `/workspace/DTC-Nexis-Web`. **This commit is local only: the normal Git push was rejected by the existing pre-push gate.** Remote Web remains 217939f; do not describe the card as saved remotely.
- Added `wheel-2` after suspension with AR/EN/SV labels, a bearing icon and the existing unmodified top-view vehicle illustration. The independent dialog offers all four wheel positions, the existing sourced general guidance and two Timken references, and vehicle/position-scoped Google/YouTube/PDF searches excluding VIN. No torque values, fitment assertions or new workshop procedures were invented. Without vehicle selection, sourced guidance remains available and vehicle searches are absent. Existing nested guides and brake/suspension part buttons are retained.
- Guide inventory is now 17 cards, 13 visible and 4 hidden. Service remains 7, so combined inventory is 24/20 visible/4 hidden. Existing cards keep their relative order. No protected renderer, CSS, asset, baseline, tag, policy, hook, workflow, server or production data changed. V4 remains inactive.
- Final standalone suite: 8/8 passed (AR/EN/SV and no-car scenario on 1672x941 desktop and 390x844 touch phone). Covered position changes, references, VIN exclusion, reset on reopening, reload, editing to Opel, clearing and language switching. Initial harness issues were fixed: scroll the lazy cover into view and wait for the current image across asynchronous catalogue rerenders. No product assertion was removed. Final raw result: `/workspace/bearing-functional-results.json`; tests in `qa/bearing-card.spec.mjs`.
- Existing wheel/door/cover/reference regression suites: all 12 passed in the first run. That run also passed four desktop bearing scenarios, then its phone bearing scenario was interrupted at the lazy-image wait and three bearing cases did not run. The separate final 8/8 bearing run above supersedes that incomplete bearing result. The 12 regression results are not represented as a second full-suite run.
- `qa/closure-cards.cjs`: 6/6 passed with the updated 17-card order; `evidence/phase1/closure.json` regenerated and committed locally. `qa/cloud-library.cjs`: 6/6 passed against an isolated 2055-record/13-section review snapshot; content hash remained `4aa163d01a5ba7917320d1ce3971d96587923beaa1182eeef978a4bfd790e9f7`. No data-channel write.
- Build: 32 modules. Matching/topic/cloud-integrity tests: 14/14. Feature/headlight/clock-V3 policy tests: 28/28. `check:cloud` passed on the staged candidate; unchanged pre-commit guard passed with 112 protected files.
- The actual normal push ran the mandatory gate: data9, feature-policy7, lock112, syntax32 and 18/19 units passed. `qa/unit.test.mjs:23` failed ENOENT on the recorded Windows `DTC_Nexis_Web_Trial/dist/app.mjs`. Remaining gate stages did not run. No `--no-verify`, alternate API upload or guard change was used. Linux functional tests do not satisfy Windows pixel approval.
- Only this status and the existing review report are saved to Updates `review/technical-library-20261216`. Website code remains local. The audit commit is not a workaround for saving code past the website gate. Missing originals and the approved Windows renderer remain required; do not repeat failed gate runs until prerequisites change. Independent technical review and the Opel source remain pending as recorded above. No publishing workflow, merge, deployment, backup or Drive archive write.
