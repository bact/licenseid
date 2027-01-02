---
Created: 2026-12-02
Last-Modified: 2027-01-02
SPDX-FileContributor: Arthit Suriyawongkul
SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
SPDX-FileType: DOCUMENTATION
SPDX-License-Identifier: Apache-2.0
---

# Module map

What each module of `src/licenseid/` holds, by area: every module is named
once, in alphabetical order within its area. `AGENTS.md` keeps the rules
("Modules"); update this map when a module is added, split, moved or given
a new job. Each module's docstring says more.

`__init__` is the public API: its `_HOME` table names the module of each
public name and loads it at first use.

## Detection: the call and its tiers

- `acceptedlicenses`: an input without the lists of licences accepted in
  dependencies (liccheck, licensecheck, pip-licenses).
- `addedclause`: the one reader of a named Commons Clause, which leaves the
  free text of an input no answer, and of its whole text (`CLAUSES`, and
  `clause` of a run of `compare()`).
- `answercache`: the answers a detector keeps for texts met again (opt-in,
  `keep_answers=N`).
- `detector`: the pipeline (`LicenseDetector`): a whole input `resolve()`
  reads, markers (Tier 0.5), IDs and names (Tier 0), word-gram recall
  (Tier 1), scoring (Tier 2).
- `detectrequest`: the checks of a call that need no database (its options,
  its one input).
- `heldclauses`: `licenseid.clauses()`, which needs no database.
- `keptdetector`: `licenseid.detect()`, `texts()` and `exceptions()`: one
  detector per default database.
- `matchcontext`: the state of one call, from the input and its file name.
- `onebuild`: one build of the database for one call.
- `ranking`: the sort key and the `-only`/`-or-later` tie-breaker.
- `resolvefirst`: an input `resolve()` reads whole; the cut of a short
  refused one (`too_short`); `is_exact`.
- `result`: the public result (`public_result`), its JSON and text lines.
- `types`: the public types.
- `variants`: the `variant` option: what a bare ID answers, its warnings,
  and what a result states.
- `variantsettle`: the variant a text or a name match answers.
- `variantstated`: the words of a declared value that state its variant
  (`variant_stated`); a trailing "only".

## Detection: names (Tier 0)

- `idoptions`: `exclude` and `hint` (API only, free text only, case-folded;
  a bare deprecated ID stands for both twins, kept under `as-written`).
- `namegnu`: the rule of `namerules` for a GNU licence joined to the name.
- `namehits`: which name hits stand: tied names.
- `nameindex`: what Tier 0 reads from the names, once per database
  (`TableCache.name_index`).
- `namerules`: what beside one name doubts it.
- `shorttext`: Tier 0: exact and fuzzy matching of a bare ID or name.

## Detection: markers, notices and stated choices

- `bsdclauses`: BSD-N-Clause by its numbered conditions.
- `candidates`: helpers for the candidates a marker reader gives.
- `choiceanswer`: the answer of a stated choice: its parties (the texts
  held whole, each one the offer names, the GNU grants of the offer, a name
  that is one licence whole); two,
  every sentence read and no word left over answer `X OR Y`, else none.
- `choicecode`: the header of a source file apart from its code, and whether
  that code states terms of its own.
- `choiceended`: whether a sentence outside the statement ends the choice
  ("no longer dual-licensed", "As of version 2.0, foo is licensed under").
- `choicelines`: the sentences, paragraphs and lines around a stated choice,
  and the lines that say nothing of its terms; the text without its inner
  "Alternatively" paragraph (`without_alternative`).
- `choicelinks`: a README's choice as prose: names written as links, Rust's
  list; badges and Rust's sentence on contributions left out.
- `choicematch`: the result of a stated choice, as `detect_read` writes it;
  the texts held once an inner "Alternatively" is cut; that of a short input
  (`short_choice`, before Tier 0's names).
- `choicenames`: each name of an offer: the licence it reads, versions
  included, and the words no slot of a name holds.
- `choicenotice`: where an input states a choice of licences in prose: its
  statements, one row per phrasing; whose choice it is.
- `choiceoffer`: the licences a statement offers, read by fixed shapes only
  (`offer_of`).
- `choicework`: whether a statement's subject is the work a README is about:
  its title, or "the library" below the heading of the licence.
- `classify`: what kind of input this is; the prose "or later" phrase
  (`OR_LATER_PHRASE`) and the gap before a grant.
- `denied`: whether a text denies the licence it names, or names it for the
  past; `mentions`, `namehits` and `gplheaders` ask it.
- `gplheaders`: GNU notice headers: each licence once by its surest grant;
  a grant sentence; a short input that is one; one half of a choice; a
  grant with words after its version that no reader reads; whether the text
  tiers get no answer.
- `grantsubject`: whose grant an "or later" phrase is.
- `markerfloor`: when a marker's floor speaks for a whole input; an MPL
  notice beside half of another licence's text.
- `markers`: tags and structured fields, and the candidates of every
  marker (`MarkerDetector`).
- `mentions`: a licence named in prose: under a heading, in a sentence, on
  the first line.
- `mplblock`: whether an input is an MPL notice alone.
- `mplheaders`: MPL notices (Exhibit A of each version).
- `noticegrants`: a text match that a GNU notice of the input contradicts.
- `otherterms`: an exception or another licence in licence wording anywhere
  in an input that holds a GNU notice.

## Detection: texts (Tier 1, Tier 2, `TEXTS`)

- `comparetypes`: the result of `compare()`.
- `coretext`: a template without its optional parts.
- `exceptiontexts`: `EXCEPTIONS`: the whole-text search over the exception
  texts, a corpus of their own; one beside a licence text.
- `fingerprint`: n-gram and IDF maths of the fingerprint bonus.
- `fingerprintstore`: the fingerprint table (the SQL side).
- `firsttext`: a text answer stands only when its text comes first: its
  floor, the refusal.
- `gramselect`: which texts Tier 2 scores (filters first, none under 0.1,
  the first 3 and those within 0.05, at most 20); the bound on grams read;
  whole text first.
- `gramstore`: the word 3-gram postings: stored, checked, or built in
  memory.
- `htmltags`: which `<...>` are HTML tags, for `compare()`.
- `fittedtext`: a List text without the optional parts one input lacks.
- `normalize`: text normalisation by the SPDX matching guidelines.
- `optionalparts`: where the optional parts of a template sit in its text.
- `regionalign`: a fragment's characters aligned on its region, walls at
  the cut ends.
- `retrieval`: Tier 1: one gram lookup a call, filters, markers and hints.
- `similarity`: Tier 2 scores, the fingerprint bonus; a long input against
  a licence's core too.
- `templatevars`: where the variable parts of a template sit in its text.
- `textcandidates`: one candidate set an input for every reader of
  `wholetexts.found_texts`; the texts it searches and scores.
- `textcompare`: `LicenseDetector.compare()`: where one licence stands in a
  text, its optional words, the runs as the caller sees them.
- `textcorpus`: the List texts as word codes.
- `textdiff`: the two sides of the word diff of `detect --diff`.
- `textdoubt`: whether a look-alike casts doubt on a hit of the whole-text
  search.
- `textentries`: the coded texts read per candidate (`TextStore`, one per
  `TableCache` generation).
- `textgrams`: tokens, word 3-grams and their hashes, the critical words,
  the gram score.
- `textlocate`: where a text may sit in an input: 5-gram votes, windows,
  count limits.
- `textmask`: the fit of a text with its template's variable parts left
  out.
- `textnames`: `TEXTS` of a result: the List texts the input holds whole.
- `textruns`: the runs of words in which a file differs from a List text.
- `textstore`: the stored form of the coded texts and its checks (pure).
- `textties`: no answer where another licence's text fits a fragment as
  well.
- `wholetexts`: the whole-text search: key, overlap, spans kept.
- `wordoffsets`: where each normalised word stands in the text as given.
- `wordregion`: where a fragment sits in a text, by its words.

## Reading an ID or an expression

- `deprecatedids`: the deprecated IDs read by a table of our own (data).
- `dropguard`: the characters a loose reading must not drop.
- `exprcanon`: a compound: its leaves, its parse, the canonical order.
- `exprflags`: OSI, FSF and List flags of an expression; `judged_id`.
- `exprparse`: the guarded call of the `py_spdx_license` parser.
- `exprtokens`: the words of an expression: operators, IDs, references.
- `grantchain`: a tag whose grant an operator follows, read as `resolve()`
  reads it.
- `hiddenchars`: control and format characters at the ends of a value and
  beside its white space, inside quotes too.
- `identifiers`: where a tag's expression ends (`leading_expression`), the
  grant after it, whether it names one licence (`is_simple_expression`).
- `idnormalize`: a tag's ID or expression in canonical form.
- `looseid`: an ID written loosely ("Apache2", "GPLv3");
  `disambiguate_whole`.
- `choicealias`: whether an "or" joins two names of one licence ("New or Revised
  BSD"), which is no choice.
- `plusoperator`: the one reader of the "+" operator.
- `questions`: the one reader of a question mark about a licence (`MIT?`).
- `quotes`: quote marks around a whole value, `「」` too.
- `versionkey`: one key for each way of writing an ID; a bare major the
  List has another minor of names no row (`ambiguous_ids`).

## Resolver (`resolve()`)

- `nugetpath`: the expression in the path of a `licenses.nuget.org` URL.
- `resolvealias`: other names of a licence (data).
- `resolvecompound`: the operands of a value and a compound of them.
- `resolvefound`: what a reading decided (`Found`), and its refusals.
- `resolvegrant`: a value of one licence and its "or later" grant.
- `resolveid`: the listed ID a text names, and its deprecation.
- `resolveleaf`: one value, one licence, with its "+" and its exception.
- `resolveprose`: the prose form of one ID (rules P1 to P3:
  `BSD 3-Clause License`).
- `resolver`: a value to an expression and its steps.
- `resolvereason`: the reason of a refusal no reader explained; which
  refusals bar a text match.
- `resolverinfo`: the resolver, parser and list blocks of an answer; a
  detection's `lists`.
- `resolvertypes`: the result types and the fixed vocabularies.
- `resolvesemicolon`: `;` between licences: listed, no operator.
- `resolveslash`: `/` between List IDs, read as `OR`.
- `resolvetable`: the one reader of the title and alias tables.
- `resolvetitle`: the title a licence's own text gives itself (data).
- `resolvetrove`: a value read by the name it carries (rules T1 to T3).
- `resolveurl`: a licence URL read as its licence.
- `ruleread`: what `resolve()` reads of a value for `detect()`
  (`detect_read`), and whether by a rewrite rule (for `EXACT`); the fields
  of a manifest, none when one holds a line break.
- `urlkey`: one key for each spelling of a licence URL (imports only
  `listlookup`).

## Lists and families

- `familyrows`: the licence families, as data.
- `listindex`: the shipped bundle in memory, for `resolve()` with no
  database.
- `listlookup`: the reads the resolver makes of a List (a Protocol);
  `fold_case`; `ids_named`; `NamesInUse`, through which `detect()` resolves.
- `listrules`: the rules of the List itself: entries in use, kept,
  deprecated targets.
- `listsource`: which List `resolve()` reads: the database or the packaged
  bundle.
- `trovefamilies`: `family_of()` and `in_family()`, from `trovenames` and
  `familyrows`, no database.
- `trovenames`: the `License ::` trove classifiers, as data.

## Data: database, sources, input

- `database`: `LicenseDatabase`: opening, update and the query methods.
- `datadir`: the default data directory.
- `dbcache`: whole-table reads kept until a rebuild (`TableCache`).
- `dbcheck`: whether a database is ready, before anything opens it: files,
  what is stored, both policies.
- `dbclear`: `clear-cache`.
- `dbconnection`: SQLite connections (`Connections`).
- `dbhandle`: the type `resolve(db=...)` names, base of `LicenseDatabase`;
  no database import.
- `dbpath`: what a path or `file:` URI names (`os_file`, `named_file`), and
  the URI SQLite opens to read (`open_uri`).
- `dbreads`: what the matching tiers read of a `LicenseDatabase`.
- `dbschema`: the one shape: tables, indexes, stamps, the retired tables.
- `dbverdict`: what the contents of an open file call for (the `Refusal`
  of a connection; what `update` rebuilds).
- `manifest`: the `license` field of package.json, pyproject.toml,
  Cargo.toml and setup.cfg.
- `records`: the rows of the tables, built from one `SpdxData`, and their
  insert.
- `releasesource`: the source chain of `update` (`compact`, `upstream`,
  `packaged`).
- `spdx_source`: fetching and caching the List and the popularity data.
- `spdxdata`: a release as data, from a bundle or a tarball (no `requests`,
  `click` or `rapidfuzz`).
- `textinput`: how input bytes become text.

## CLI and diagnostics

- `cli`: the group and `main`.
- `clicommands`: the command table, loaded at use.
- `clicommon`: what the commands share (usage exit, value checks, the
  printer of library warnings).
- `clidetect`: `detect` and `is-*`.
- `cliinput`: one of a file, a value, `--text`, `--id`, `-`.
- `cliresolve`: `resolve`.
- `clistart`: the console script: loads `cli`; Ctrl-C there exits 130.
- `cliupdate`: `update` and `clear-cache`.
- `console`: diagnostics on standard error (`emit`, the one writer).
- `errors`: the exceptions and the detail helpers of a diagnostic.
- `output`: results and help on standard output.
- `usage`: click's usage errors in the diagnostic grammar.
- `warning`: the warnings licenseid gives (`LicenseIdWarning`, `warn`,
  `once`, `kept`, `again`).

## Rules that bind

The rule of `warning.once()` and kept warnings:
[agent-rules.md](agent-rules.md#diagnostics-warningonce).
