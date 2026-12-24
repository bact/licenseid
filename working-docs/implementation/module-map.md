---
Created: 2026-12-02
Last-Modified: 2026-12-24
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Module map

What each module of `src/licenseid/` holds, by area. Moved out of
`AGENTS.md` (2026-12-02), which keeps the rules; update this map when a
module is split, moved or given a new job.

- Detection: `detector` (the pipeline), `onebuild` (one build of the database
  for a call), `answercache` (the answers a detector keeps for texts met
  again, opt-in), `keptdetector` (`licenseid.detect()`,
  one detector per default database), `detectrequest` (checks of a call needing
  no database), `matchcontext` (the state of one call, from the input and its
  file name), `resolvefirst` (input `resolve()` reads whole; the cut of a short
  refused one), `shorttext` (Tier 0) and `nameindex` (what it reads from the
  names, once per database: `TableCache.name_index`), `namehits` (which name
  hits of Tier 0 stand: tied names), `namerules` (what beside one name doubts
  it) and `namegnu` (its rule of a GNU licence joined to the name), `retrieval`
  (Tier 1: one gram lookup a call, filters, markers and hints) with `gramselect`
  (which texts Tier 2 scores: filters first, none under 0.1, the first 3 and
  those within 0.05, at most 20; the bound on grams read; whole text first: the
  texts searched, the guard, one text found narrows to its group and three
  runner-ups, `ranking.under_found` leaves out one that scores as high),
  `textcandidates` (one candidate set an input for every reader of
  `wholetexts.found_texts`, unfiltered; a search an answer group; the texts it
  searches and scores; those it holds half of), `textcorpus` (word codes),
  `textstore` (the stored form and its checks: pure) and `textentries` (the
  entries read per candidate: `TextStore`, one per `TableCache` generation),
  `textgrams` (the tokens, the word 3-grams and their hashes, the critical
  words, the gram score) and `gramstore` (their postings: stored, checked, or
  built in memory), `textlocate` (5-gram votes, windows, count limits),
  `wholetexts` (key, overlap, spans kept), `exceptiontexts` (`EXCEPTIONS`: the
  same search over the exception texts, a corpus of their own,
  `ListTexts.exception_corpus`; one beside a licence text, the refusal of
  `firsttext`), `textdoubt` (look-alike doubt), `textmask` and `templatevars`
  (fit without template vars), `firsttext` (1st text: its floor, the refusal),
  `textties` (no answer where another licence's text fits a fragment as well),
  `textnames`, `idoptions` (`exclude`, `hint`: API only, free text only,
  case-folded, a bare deprecated ID stands for both twins, kept under
  `as-written`), `variants` and `variantstated` (the `variant` option: what a
  bare ID and a text answer, `variant_stated`, a trailing "only"), `similarity`
  (Tier 2 scores of the candidates, the fingerprint bonus; a long input against
  a licence's core too, the higher kept, coverage over the text that won) with
  `wordregion` (where a fragment sits in a text, by its words) and `regionalign`
  (its characters aligned there, walls at the cut ends), `coretext` (a template
  without its optional parts), `fingerprint` (maths) and `fingerprintstore` (its
  table), `ranking` (sort order, `-only`/`-or-later` tie-breaker), `markers` and
  `candidates` (its helpers), `gplheaders` (GNU notice headers, each licence
  once by its surest grant, `licence_grants`; a grant sentence, `granted`; a
  short input that is one: `sole_grant`; one half of a choice,
  `offers_a_choice`; a choice Tier 0 checks, `declares_a_choice`; a grant
  sentence with words after its version that no reader reads ("version 3
  or greater"), `unread_grants`; whether the text tiers get no answer,
  `leaves_no_answer`),
  `choicenotice` (a choice of licences stated in prose: its statements, one
  row per phrasing; whose choice it is), `choicelines` (the sentences,
  paragraphs and lines around it: where they start and end, and the lines
  that say nothing of its terms: a copyright line, a pointer, a heading of
  the licence; the text without its inner "Alternatively" paragraph,
  `without_alternative`), `choiceoffer` (the licences a statement offers, read
  by fixed shapes only, `offer_of`; any other sentence is one not read),
  `choicenames` (each name of an offer: the licence it reads, versions
  included, and the words no slot of a name holds), `choiceanswer` (its
  parties: the texts held whole, each one the offer names, and the GNU
  grants of the offer; two, every sentence read and no word left over
  answer `X OR Y`, else none) and
  `choicematch` (its result, as `detect_read` writes it; the texts held
  once an inner "Alternatively" is cut, `held_round_alternative`),
  `otherterms`
  (an exception or another licence in licence wording anywhere in an input),
  `mplheaders` (MPL notices; `mplblock`, whether an input is one alone),
  `noticegrants` (a text match a GNU notice contradicts), `markerfloor` (when a
  marker's floor speaks for a whole input; an MPL notice beside half of another
  licence's text), `classify` (prose "or later"), `grantsubject` (whose grant),
  `identifiers` (where a tag's expression ends), `idnormalize` (a tag's
  expression in canonical form), `exprparse` (the parser, its guard),
  `normalize`, `result` (public result, JSON and text lines), `types`.
- Reading an ID: `looseid` ("Apache2", "GPLv3"; `disambiguate_whole`),
  `bsdclauses` (BSD-N-Clause by its conditions), `deprecatedids`,
  `plusoperator`, `versionkey` (a bare major the List has another minor of names
  no row, `ambiguous_ids`; an "or later" grant exempts it), `quotes` (quote
  marks around a whole value, `「」` too), `dropguard` (what a loose reading must
  not drop), `hiddenchars` (control and format characters off the ends and
  beside white space, inside quotes too), `grantchain` (a tag whose grant an
  operator follows, read by `resolve()`).
- Resolver: `resolver` (value to expression and steps; types in
  `resolvertypes`), `resolveleaf` (one licence), `resolvecompound`,
  `resolvesemicolon` (`;`: listed, no operator), `resolveslash`,
  `resolvetrove` with `trovenames` (data; `trovefamilies` reads it and the
  family rows of `familyrows` for `family_of()` and `in_family()`, no
  database), `resolveprose` (`BSD 3-Clause License`), `resolvetitle` and
  `resolvealias` (data, read through `resolvetable`), `resolveurl` with
  `nugetpath` and `urlkey` (no third-party package; `urlkey` imports only
  `listlookup`),
  `ruleread` (whether a rewrite rule read a value, for the `EXACT` of a tag
  or field; the fields of a manifest, none when one holds a line break),
  `resolvereason` (refusal no reader explained), `resolverinfo`
  (resolver, parser and list blocks; a detection's `lists`), `exprcanon`,
  `exprtokens`, `exprflags` (OSI, FSF, List flags; `judged_id`).
- Lists: `listlookup` (a Protocol; `fold_case`; `ids_named`: the names in
  use, then those of the deprecated IDs, which `resolve()` reads as the ID;
  `NamesInUse`, the list without them, through which `detect()` resolves:
  `ruleread.detect_read`, never `resolve_with` in a detect path),
  `listindex` (the shipped
  bundle in memory), `listsource` (database or packaged), `listrules`
  (entries kept, deprecated targets).
- Data: `database`, `dbconnection`, `dbhandle` (the type `resolve(db=...)`
  names, base of `LicenseDatabase`; no database import), `dbcache`
  (whole-table reads; judges a rebuilt file again), `dbschema` (the one
  shape, its stamps, the retired tables), `dbverdict` (whether a file is
  ready: the `Refusal` of a connection), `dbcheck`
  (paths, files, both policies), `dbclear` (`clear-cache`), `datadir`,
  `records` (rows, and their insert), `spdxdata` (a release as data; no
  `requests`, `click` or `rapidfuzz`), `releasesource`, `spdx_source`,
  `textinput` (bytes to text), `manifest` (the `license` field of
  package.json, pyproject.toml, Cargo.toml, setup.cfg; a TOML basic string
  decoded, a literal one not).
- CLI: `clistart` (the console script: loads `cli`, Ctrl-C there exits 130),
  `cli` (group, `main`), `clicommands` (the command table, loaded at use),
  `cliinput` (one of file, value, `--text`, `--id`,
  `-`), `clidetect` (`detect`, `is-*`), `cliupdate` (`update`, `clear-cache`),
  `cliresolve`, `clicommon`, `output`, `console`, `usage`, `errors`, `warning`.

## Detail moved from AGENTS.md (2026-12-03)

`AGENTS.md` kept the rule; this is the detail it gave, as written.

### Diagnostics: warning.once()

- `warning.once()` is once per process only to a caller whose warnings
  filter does not ask for every warning: under the action `always` (`all`
  from Python 3.14) each call gives it. So a result kept between calls (a
  database opened, a list chosen, a detector) keeps the warnings of its
  making (`with warning.kept() as said, warning.once():`) and gives them at
  each later call (`warning.again(said)`), as `listsource` and
  `keptdetector` do: a cache that opens nothing must not lose a warning. A
  warning a filter raised or ignored was not given.
