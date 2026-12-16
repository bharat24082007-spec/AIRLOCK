# APEX experimental integration proposal

GitHub preflight confirmed the public `bharat24082007-spec/AIRLOCK` repository, its owner's invocation-scoped admin access, the default `main` and the unchanged open draft PR #1. Git and GitHub returned the following source refs on 2026-12-16. Local and remote historical annotated tag objects and peeled commits agreed.

| Ref | Verified revision |
| --- | --- |
| `main` · VAULT | `46c4dfe9896ae12213b5da28edeebc02901b2894` |
| Phase 11 · CONTROL | `a90fa17df42f16f15d7acfb313ffa383e733d9c6` |
| Phase 12 · FORTRESS | `fe4bbf47faf74d7b0bc3a09725ed2781b1394768` |
| Phase 13 · PROVING GROUND | `8f1e2de9fa6c4b54d65fa442f1f55f4ec0c9ad07` |
| Phase 14 · PRISM | `f2ca1e76b84aa06329529b7f84321696cf66c5f5` |
| Phase 15 · LAUNCHPAD | `2ed6651b0b7bdbc0d74480901fe258be7bd45589` |

Review a new APEX draft from `codex/phase-16-apex` into `main` after the source checkpoint passes publication checks. It carries the original Phase 11–15 ancestry and documents the installed and experimental scope. PR #1 remains an open historical Phase 13 proposal. A maintainer may mark it superseded after reviewing the new proposal. Preserve the earlier refs and experiment tags, including the pending Phase 11 and 12 completion dispositions. A source merge would make the latest experimental README discoverable on `main`. Distribution and production approvals stay separate. [Existing draft PR #1](https://github.com/bharat24082007-spec/AIRLOCK/pull/1)

On 2026-12-16 Git and the GitHub API independently returned `8f92691f1b080cc6539c8258f07f27efef84aa7d` after the first fast-forward publication of `codex/phase-16-apex`. GitHub CLI 2.103.2 used the repository owner's invocation-scoped credential. The initial preflight found the six previously reviewed historical matches. The reviewed implementation's exact tree retained those six, its staged changes were clean, and its committed reachable history introduced no new Gitleaks match. The final evidence commit and annotated tag require independent readback after publication. [Published implementation](https://github.com/bharat24082007-spec/AIRLOCK/commit/8f92691f1b080cc6539c8258f07f27efef84aa7d)

# Phase 11 and 12 checkpoint reconciliation

Verified Git and GitHub state on 2026-12-16 using GitHub CLI 2.103.2 and the repository owner's invocation-scoped credential. The repository is public and the owner credential reported admin access. Earlier tags 0–10 agreed with the local annotated objects and peeled commits. The active development ancestor was FORTRESS. Neither Phase 11 nor Phase 12 had a completion tag.

| Reference | Verified source | Disposition |
| --- | --- | --- |
| `main` | `46c4dfe9896ae12213b5da28edeebc02901b2894` | Phase 10 VAULT and its annotated tag. |
| `codex/phase-11-control` | `a90fa17df42f16f15d7acfb313ffa383e733d9c6` | Keep 0.11.0-dev as published development. Completion pending. |
| `codex/phase-12-fortress` | `fe4bbf47faf74d7b0bc3a09725ed2781b1394768` | Keep 0.12.0-dev as published development. Completion pending. |

| Outstanding criterion | Reconciliation |
| --- | --- |
| Phase 11 active clipboard connection reporting | FORTRESS later added version-bound v2 port observation. Controlled Chromium port and recovery checks passed in both FORTRESS evidence and the Phase 13 baseline replay. The original CONTROL revision retains its original status. |
| Edge release and selection timeouts | Phase 11 eventually passed the controlled receiver batches. Phase 12 changed terminal ordering and added stage codes. Later serial passes give current experimental scope. Earlier causes remain unresolved. |
| Chrome partial/ineligible expected input | Phase 12 serial retry passed after changes. The original failure produced no additional receiver request. Root cause remains unresolved. |
| Cross-workspace reliability and dependency loss | Later controller reuse and version-bound activation address specific failures. Capacity under mixed load, installed dependency loss and cross-session coexistence retain limited coverage. |
| Physical accessibility and independent usability | Requires consenting people and assistive-technology testing. Tk event dispatch and fixture approvals qualify only those test conditions. |
| Hard worker resource and package-state containment | Requires an authorized Windows guest. Per-role access denials, local inventories and cooperative launch admission have their own evidence. |
| Automatic detection and multilingual validation | Release gate failed. Requires a frozen, independently authored and annotated evaluation. |
| Signed distribution and recovery qualification | Phase 15 work. Requires trusted signing, recovery testing and a pristine Windows installation environment. |

Draft PR #1 is open against main for experimental integration review. Preserve the two development refs and keep the base branch at its verified checkpoint until maintainer review. Production approval requires its own evidence. [Draft PR](https://github.com/bharat24082007-spec/AIRLOCK/pull/1) · [Phase 11 acceptance](DESKTOP_TEST_REPORT.md) · [Phase 12 acceptance](FORTRESS.md)
