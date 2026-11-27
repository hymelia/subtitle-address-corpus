# Method and quality notes

## Corpus and evidence

The [OPUS corpus API](https://opus.nlpl.eu/opusapi/?source=en&target=zh_CN&corpus=OpenSubtitles&version=v2024&preprocessing=moses) identified OpenSubtitles v2024, en–zh_CN, Moses format. Match each English line by its one-based ordinal to the Chinese member of the same archive. The archive's ZIP directory and member headers were inspected before reading the bytes for each language. The pinned ETag, compressed byte ranges, SHA-256 and pair hashes appear in the manifest. OPUS archive LICENSE states that OPUS does not own the extracted texts and offers files it believes it can redistribute. This build supplies derived observations and source locators. Its private mode reconstructs and loads both unchanged sides locally. Source labels never assert production direction. Synthetic display examples are absent.

## Eligibility and counts

The sampling frame is the first 200,000 aligned rows of the pinned release. It is a contiguous frame for bounded acquisition. The final sample is random within the eligible frame. Prefix ordering can concentrate older works and near-duplicate subtitle releases; this release slice does not support population-wide rates.

To qualify, the English side must have a selected comma-delimited initial or final address. English titles without a clearly detached position, mid-sentence vocatives, and most other terms fall outside the rule. Reject multiple or unstable turns, insufficient text, markup, contamination, apparent third-person title references, recorded alignment failures, and normalized duplicate pairs. Independent bilingual dialogue anchors outside the English address are required. Generic negation alone cannot qualify. Ambiguities also include ordinary pronouns where a Chinese honorific pronoun could simply translate an existing English subject or object. Rule-based correspondence still requires student verification and may miss name-only targets, dialogue-boundary errors and semantic mismatches.

| Stage | Count |
|---|---:|
| Aligned frame | 200,000 |
| Address-pattern candidates | 4,157 |
| Passed initial cleaning and deduplication | 3,207 |
| Feasibility holdout | 100 |
| Eligible after revised screening and audit | 609 |
| Seeded formal sample | 550 |
| Eligible but not sampled | 59 |

3,548 candidates are excluded, including the 100 pilot rows. See the manifest and rejection ledger for counts by reason. Seed 2026 draws the initial 550 from sorted row IDs without replacement. A fixed reserve order (202603) tops up the draw after final audit exclusions. The initial review draw uses 2027, with 202704 to fill excluded review slots from the final sample. No quota is set by strategy. The result contains 341 named-title, 142 standalone-honorific, 60 endearment and seven familiar-address records. The final draw contains no dude row. Rare cases serve as qualitative illustrations.

## Feasibility screen and codebook pilot

The first seed, 20261119, drew 100 of the 3,207 provisional edge candidates. Codex inspected the original paired lines and provisionally screened 45 as same-class counterparts, five as omission, one as replacement, 11 as misaligned or referential, eight as text contamination and 30 as unclear. The priority was to establish the existence of variation and find failure modes, not estimate proportions from those preliminary decisions. The recipe then uses the seed 2028 draw of 25 from those 100 as the recorded comparison of baseline, inspection and revised rules. The 100 rows stay out of the main corpus. Student checking uses a separate fixed seed 2027.

| Earlier behavior | Observed problem | Revision |
|---|---|---|
| Any missing dictionary hit implied omission | Some paired lines are about different actions or speakers | Require an independent bilingual dialogue anchor and reject ambiguous address or contaminated target |
| Only commas indicated Chinese boundaries | Natural subtitle whitespace also separates vocatives | Allow whitespace and punctuation; check the title component and reject joined turns |
| Mr could match the first two letters of Mrs | Equivalent marital titles appeared as substitutions | Require a full title token with a word boundary |
| Unknown target automatically meant absence | Name-only and loosely attached ambiguous evidence cannot be reliably resolved from a single row | Require extra evidence or exclude unresolved cases; disclose residual error |

The main codes adapt [Pedersen's subtitling strategy taxonomy](https://doi.org/10.1075/btl.98) and the treatment of [vocatives as interpersonal cues by Bruti and Perego](https://arts.units.it/handle/11368/1688214). Retention includes same-class functional counterparts, and the code for substitution can include explicit recasting where independently evidenced. The observed substitution cases are lexical/title changes. No separate rewrite rate is claimed. The study's four classes and priority rules are operational decisions. They do not constitute evidence about intention, politeness loss, actual subtitle constraints or a source-to-target production direction.

## Follow-up AI review

The follow-up review added 18 documented exclusions to the prior release and adjudicated two previously miscoded rows. A bare surname can carry the address even when its title disappears (141276). An occupational address can replace sir (73324). A mixed or unrelated target segment was excluded when it could not be coded independently. The final 50-row student worksheet has been checked against the pinned source by Codex. The student confirmation count is recorded in the manifest. The row IDs, adjudications and exclusions are in the manifest.

## AI use and student status

Codex supported source access, rule writing, inspection, scripts, data checks and drafting. The first omission and title parsing errors are described in the revision table. Example prompt, paraphrased: test whether the paired subtitles support the research question before rebuilding the site. Codex drafted the review notes from the archive and the student worksheet. Final definitions and personal reflection require the student's own work.

## Student review and boundary revisions

The student raised two coding questions. Row 87097 lacks an independent Chinese vocative, while the possessive 你的 separately refers to the listener. Row 35278 uses the rank-based honorific 長官, coded as same-class address for sir with the rank wording recorded separately. The four strategy codes and their counts were retained. Among the 50 seeded review items, one has a change of address type. It provides limited verification evidence for the rare category (11 of 550 in the full sample).
