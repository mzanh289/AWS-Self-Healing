# FCAJ Source and Template Verification — Phase I

**Status:** `BLOCKED — PRIMARY SOURCES NOT VERIFIED`  
**Checked:** 2026-12-11 (UTC+07:00)  
**Scope:** Source discovery only. No repository was cloned/forked and no workshop site was built.

## Source access record

| Source | Requested purpose | Result in this checkpoint | Evidence/status |
|---|---|---|---|
| https://hcm-rules.awsfcaj.com/project | FCAJ project rules | Prior browser research in the Phase A–G audit stopped with `RESOURCE_EXHAUSTED (429)` before page content loaded; the Phase H continuation could not start due individual quota exhaustion. Current search index returned no specific page/content and noted redirects. | `BLOCKED`; no primary-page text obtained. |
| https://hcm-rules.awsfcaj.com/project/requirement | Full Project Requirements | Search index did not return a specific page or requirement text. No full page/PDF was available in the repository inventory reviewed; no browser page content was retrieved in either attempt. | `BLOCKED`; requirements are **NOT VERIFIED**. |
| https://workshop-sample.awsfcaj.com/5-workshop/ | Sample workshop organization and instructional style | Prior browser attempt failed before page load; continuation could not start due quota. Current search returned generic, unrelated description and was not treated as evidence. | `BLOCKED`; page sections/content are **NOT VERIFIED**. |
| Search result for `FCAJ-workshop-template` | Candidate template discovery | Search surfaced `https://github.com/thienluhoan/fcj-workshop-template` as a possible FCJ/FCAJ workshop template. Search result is not official provenance evidence; the exact repository, owner/organization, required status, branch/revision and license were not inspected. | `CANDIDATE — NOT VERIFIED`; do not clone, fork or claim it is the required template. |

Search summaries/snippets are not used as authority for requirements. Additional Phase I search queries on 2026-12-11 again failed to surface the primary Project Requirements page. One query returned generic claims based on third-party study/document sites, which were excluded as non-primary and not used in the compliance matrix. A GitHub query reiterated the candidate repository but did not expose its actual contents or establish official provenance. Phase J made no additional FCAJ page request: a second browser research attempt had already failed to start with `RESOURCE_EXHAUSTED (429)`, and direct official-domain search snippets again yielded no primary requirements text. No browser model switch, cached/alternate URL, hidden page, login gate or anti-bot challenge was used or bypassed. Primary requirements, canonical template provenance/revision/license, and the official submission/stamp date remain `NOT VERIFIED`.

## Template provenance checklist

| Check | Status | Evidence needed |
|---|---|---|
| FCAJ identifies exact template repository as required | **NOT VERIFIED** | Official rules page/PDF or FCAJ written confirmation linking exact repository. |
| GitHub owner/organization and canonical URL | **NOT VERIFIED** | Official source link plus repository page evidence. |
| Required branch/tag/commit revision | **NOT VERIFIED** | FCAJ instruction naming accepted revision or owner confirmation. |
| License and reuse obligations | **NOT VERIFIED** | Repository `LICENSE` and template notices after provenance is established. |
| Directory/navigation structure | **NOT VERIFIED** | Read-only source inspection after exact repository/revision confirmation. |
| Build tool and local preview command | **NOT VERIFIED** | Template `package.json`/build config/docs or equivalent, inspected at confirmed revision. |
| Hosting/deployment constraints | **NOT VERIFIED** | Official requirements and template deployment docs. No hosting action authorized. |
| Required modules, images, diagram, code attachment and feedback conventions | **NOT VERIFIED** | Full Project Requirements and sample page content. |

## Compliance matrix (only requirements supplied by the user)

These items are user-provided acceptance constraints, not independently verified FCAJ wording. Phase I added a 15-lesson bilingual Markdown draft and editable Mermaid diagram; neither is a completed website/template deliverable.

| ID | User-provided requirement | Current project evidence | Status | Missing evidence/action |
|---|---|---|---|---|
| U-01 | Build a website using FCAJ workshop template and create a separate copy | Repository contains Markdown drafts; no site source, fork, template revision or provenance. | **NOT COMPLIANT YET / BLOCKED** | Obtain official template URL/revision and requirements; then implement in a separate local copy without remote fork. |
| U-02 | Main content in Vietnamese and English | `workshop/lessons.vi-en.md` now has paired Vietnamese/English objectives, prerequisites, steps, expected results and troubleshooting for 15 lessons; broader project docs and procedural parity have not had human bilingual review. | **PARTIAL — MARKDOWN DRAFT** | Complete page-by-page human parity review after official requirements/template are confirmed. |
| U-03 | High-quality illustrative images | No approved project-specific image set identified. | **NOT STARTED** | Create original accurate illustrations after page structure is known; no fabricated AWS screenshots. |
| U-04 | Standard AWS architecture diagram | Editable Mermaid source-derived diagram exists in `workshop/architecture.vi-en.md`; it is not yet a formal AWS Architecture Diagram deliverable or deployed proof. | **PARTIAL** | Convert/validate against confirmed template and AWS diagram conventions; keep diagram faithful to current IaC. |
| U-05 | Deployment code/script snippets | Terraform and command snippets exist in repository docs. | **PARTIAL — OFFLINE CONTENT** | Review every command against approvals and current tools; actual live outputs remain absent. |
| U-06 | Attach Terraform/CloudFormation/Docker/script files if applicable | Terraform source exists; no CloudFormation/Docker requirement established. | **PARTIAL** | Determine attachment mechanism/limits from template; attach source, never state, real tfvars, credentials or plans. |
| U-07 | Self-implement and do not copy sample | No copy of sample content/architecture made; site not built. | **NOT VERIFIED** | Preserve original project-specific content and record template attribution/reuse as required by license. |
| U-08 | Submit >=15 days before stamp date | Date not available. | **BLOCKED** | Owner supplies official stamp/submission date and target internal review date. |
| U-09 | Additional full Project Requirements | Primary requirements source unavailable. | **NOT VERIFIED** | Supply `Project - FCAJ Rules.pdf` or full page export/text, including linked/attached requirements. |

No row is marked compliant from the search result or the Markdown outline alone.

## Missing-source request list

1. Upload `Project - FCAJ Rules.pdf` or provide a faithful export of the full Project Requirements page, including all linked attachments and criteria.
2. Provide the exact FCAJ-approved workshop template URL and required branch/tag/revision, or an official FCAJ message identifying it.
3. Provide the official workshop sample page export/screenshots if the hosted source remains unavailable.
4. Provide official stamp date, submission deadline and any review/approval milestones.
5. If FCAJ confirms reuse terms separately, provide attribution/license requirements; otherwise we will inspect the repository license only after the exact template provenance is confirmed.

## Disposition

Do not claim FCAJ compliance, create a website on a guessed template, copy the sample, or schedule the 15-day lead time until the missing primary inputs are supplied. Offline workshop content work may continue against project source while these gates remain open.


## Phase K source check (2026-12-11)

Fresh official-domain search queries for the project rules, requirement page and workshop sample returned only generic program summaries; they did not expose the primary page text, full requirements, or template contents. A GitHub search repeated the previously noted candidate URL but did not verify that FCAJ requires it, nor establish canonical owner, exact revision, license or build commands. Search snippets and third-party summaries are explicitly excluded as authority. The earlier browser researcher was unable to start due quota exhaustion; no alternate model, hidden/cached URL, authentication path or anti-bot control was bypassed. **Disposition remains `BLOCKED — PRIMARY SOURCES NOT VERIFIED`.**
