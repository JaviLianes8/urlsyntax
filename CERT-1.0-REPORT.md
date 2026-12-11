# urlsyntax 1.0.0 certification report

Branch `release/1.0.0`, PR #4. Certified code at `0af94bc`; later commits change only this report and the CHANGELOG date.
Base: `c4c977c` (0.2.1, the release on PyPI).

## Scorecard (final, at `0af94bc`)

| # | Item | Verdict | Evidence |
| --- | --- | --- | --- |
| 1 | API reviewed for stability | PASS | Nine exported names, signatures, defaults, `HttpURL` fields and the eighteen `Reason` codes pinned by `test_contract_stable`; every behaviour change from 0.2.1 in CHANGELOG 1.0.0 and GUIDE |
| 2 | `__all__` exact | PASS | `test_contract` and `test_contract_stable` check `__all__` against every non-private attribute; docs import public names only |
| 3 | Docstrings with runnable examples | PASS | Every public name and the `Literal` aliases carry `>>>` examples; module doctests, README and GUIDE examples run in `test_docs` |
| 4 | Typed end to end | PASS | `mypy --strict src tests` clean; `py.typed` in the wheel; `test_typing` type-checks an external consumer against the installed wheel on every interpreter below |
| 5 | Typed, documented, safe errors | PASS | `InvalidURLError(ValueError)` with a `reason`; the message of each reason pinned word for word in `test_error_messages`; messages never repeat the input; CLI prints `invalid (<reason>)` only |
| 6 | Contract asserts the full promise | PASS | 573 tests; every raise site reached and pinned (below) |
| 7 | Real ground truth | PASS | RFC 3986, RFC 9110, RFC 5952, the WHATWG URL Standard at commit `a08ef58` and WPT `urltestdata.json`/`toascii.json` at `745b9bf`, all fetched and hash-checked against `tests/upstream/MANIFEST.json`; oracles: hand-translated RFC 3986 ABNF, `ipaddress`, `urllib.parse` |
| 8 | Real e2e incl. PyPI upgrade | PASS | `test_e2e_wheel` on every interpreter: wheel built, installed in a fresh venv, used with `-I` from an empty directory, console script and `python -m` driven by subprocess (arguments, stdin, check-only, usage errors), then PyPI 0.2.1 installed and upgraded in place |
| 9 | Seeded fuzz, no crash, hang or blow-up | PASS | 30,000 grammar-oracle URLs twice (seeds 9110, 3986), 20,000 IPv6 candidates, 5,000 resolution cases, seeded stdin streams, linear-time contracts on long paths, hosts and ports |
| 10 | Every interpreter on this PC | PASS | 573 passed, 0 skipped on each of eight builds (table below) |
| 11 | README | PASS | `twine check --strict` PASSED; examples executed; absolute links |
| 12 | CHANGELOG dated 1.0.0 | PASS | `## [1.0.0] - 2026-12-11`, the publish day |
| 13 | pyproject | PASS | 1.0.0, Production/Stable, Python 3.10 to 3.14, MIT, Homepage/Source/Issues/Changelog, keywords, no runtime dependencies |
| 14 | sdist and wheel contents | PASS | Inspected at `0af94bc` (below) |
| 15 | Gates exit 0 alone | PASS | On a clean clone of `0af94bc`: `ruff format --check .`, `ruff check .`, `mypy --strict src`, `pytest` each exit 0 (`pytest` alone: 561 passed, 12 skipped, the opt-in fetched-source and wheel tests) |
| 16 | Independent reviewer | PASS | Independent reviewer, 2026-12-11: items 1 to 16, 18 and 19 PASS on the certified code, nothing open |
| 17 | PR, trace guard | PASS | PR #4 from `release/1.0.0`, trace guard CLEAN, squash-merged into `main` as `1c547d5`, published to PyPI as 1.0.0 on 2026-12-11 |
| 18 | Mutation round | PASS | 27 mutations at `0af94bc`, all killed (table below); earlier rounds: 20 author and 13 lens E mutations, the 58 of the 2026-12-11 lens E round, every survivor closed by a contract |
| 19 | Five QA lenses | PASS | Independent lenses a to e on 2026-12-11: a and c failed the first round, both findings fixed in `0af94bc` and re-verified PASS; b, d and e PASS (below) |

## Validation coverage (items 5, 6, 7)

Every refusal the package can make is accounted for in `tests/test_reason_coverage.py`:

- The raise sites are read from the source with `ast`: 24 `raise InvalidURLError(...)`
  statements in `_parse.py`, `_host.py` and `_resolve.py`, which together raise exactly the
  eighteen `Reason` codes.
- One hand-written probe per site; the test checks, from the traceback, that each probe
  ends at its own `raise` line with its own reason, and that the probes reach every site.
  A new rule without a probe fails the test.
- 30,000 generated URLs (seed 3986) are run against the hand-translated RFC 3986 ABNF of
  `test_grammar_oracle.py`. RFC-valid text is refused only by the four documented rules
  stricter than the RFC (`port-out-of-range`, `unsupported-ip-literal`, `host-escape`,
  `ambiguous-ipv4`); each of the twelve other generated reasons is met at least 20 times,
  always on text the grammar itself refuses. `empty` and `userinfo-not-allowed` are not
  grammar rules and have their own contracts.
- `test_wpt.py` pins, at the WPT revision above, the reason behind every refusal: 269
  inputs the browser also refuses (all refused here, under twelve reasons) and 542 the
  browser repairs (spaces, backslashes, relative or non-http references, under nine).
  Every browser `href` made of URI characters is accepted, except three the RFC forbids.

Branch coverage of the whole suite (`coverage run --branch`, CPython 3.13.17): `_parse`,
`_host`, `_ipv6`, `_chars`, `_dots`, `_validate`, `_stdin`, `_text` and `_errors` at 100% of
lines and branches. Not reached in process: `__main__.py` and the `argv is None` branch of
`_cli.main`, both exercised through the subprocess tests, and the `scheme is None` branch of
`_recompose`, which cannot occur because a target always carries the http(s) scheme of its
base.

The WHATWG page is a living standard and changed after the first fetch, so the manifest now
points at the immutable commit snapshot
`https://url.spec.whatwg.org/commit-snapshots/a08ef586d5425254f5555838ab91ef80445b5843/`
(fetched 2026-12-11, 750,448 bytes; two downloads gave the same SHA-256). All six manifest
entries re-fetch and verify with `scripts/fetch_upstream.py`.

## Interpreters (items 8, 10)

Clean clone of `0af94bc`, fresh venv per interpreter, fetched sources enabled,
`URLSYNTAX_E2E=1 URLSYNTAX_E2E_PYPI=1`:

| Interpreter | Origin | Result |
| --- | --- | --- |
| CPython 3.10.19 | uv build | 573 passed, 0 skipped |
| CPython 3.11.9 | python.org, py launcher | 573 passed, 0 skipped |
| CPython 3.12.12 | uv build | 573 passed, 0 skipped |
| CPython 3.13.2 | `C:\Python313` | 573 passed, 0 skipped |
| CPython 3.13.17 | python.org, py launcher | 573 passed, 0 skipped |
| CPython 3.14.2 | uv build | 573 passed, 0 skipped |
| CPython 3.14.2t (free-threaded) | uv build | 573 passed, 0 skipped |
| CPython 3.14.4 | WSL Ubuntu `python3.14` | 573 passed, 0 skipped |

The four launcher entries that pointed into a deleted scratch folder were not used; the
same versions were run from the uv builds above.

## Archives (item 14)

Built from a clean clone of `0af94bc`; `twine check --strict` PASSED for both.

- Wheel `urlsyntax-1.0.0-py3-none-any.whl`, SHA-256
  `4dbcb759aadf406678bd4a3ce4b55bac9010720a81daa9cda58fc5bdb5da1f31`: fourteen modules,
  `py.typed`, entry point, metadata and `licenses/LICENSE`.
- Sdist `urlsyntax-1.0.0.tar.gz`, SHA-256
  `cc224752d9db6d1fe5c66d9fe0107171e3b69895b777b5e13542f18582fdae4d`: `src`, the tests,
  `tests/data/rfc_examples.json` (short example values with their RFC section),
  `tests/upstream/MANIFEST.json` (metadata only), the fetch script, README, GUIDE,
  CHANGELOG, LICENSE and pyproject. No fetched RFC, WHATWG or WPT text, no caches, scratch
  files or this report.

## Mutation round (item 18), at `0af94bc`

Each mutation applied alone to a fresh copy of the tree, bytecode writing off, the whole
suite run with `-x` and fetched sources present (CPython 3.13.17). Baseline green before
the round. 27 of 27 killed; none was caught by a timing test. U26 and U27 cover the
closed-pipe handling added after the 2026-12-11 lenses.

| Id | Mutation | File | Caught by |
| --- | --- | --- | --- |
| U01 | percent escape may end at the last character | `_chars.py` | `test_grammar_oracle::test_the_parser_matches_the_grammar_oracle` |
| U02 | hex case kept in escapes | `_chars.py` | `test_cli_stdin::test_stdin_preserves_reserved_percent_escapes` |
| U03 | tilde dropped from unreserved | `_chars.py` | `test_browser_cases::test_normal_form_matches_the_browser_href` |
| U04 | query may hold a literal `[` | `_chars.py` | `test_grammar_oracle::test_the_parser_matches_the_grammar_oracle` |
| U05 | dec-octet accepts 256 | `_ipv6.py` | `test_ipv6::test_refuses_what_the_grammar_refuses[::256.1.1.1]` |
| U06 | dec-octet accepts leading zeros | `_ipv6.py` | `test_ipv6::test_refuses_what_the_grammar_refuses[::1.2.3.04]` |
| U07 | embedded IPv4 pieces swapped | `_ipv6.py` | `test_ipv6::test_agrees_with_the_standard_library_on_generated_addresses` |
| U08 | `::` may stand for zero pieces | `_ipv6.py` | `test_ipv6::test_refuses_what_the_grammar_refuses[1:2:3:4:5:6:7:8::]` |
| U09 | IPv6 hex written upper case | `_ipv6.py` | `test_docs::test_every_readme_example_runs_and_prints_its_comment` |
| U10 | `/..` does not pop the parent | `_dots.py` | `test_browser_cases::test_normal_form_matches_the_browser_href` |
| U11 | trailing `/.` drops the slash | `_dots.py` | `test_dots::test_matches_the_two_buffer_method_on_generated_paths` |
| U12 | merge ignores an empty base path | `_resolve.py` | `test_resolve::test_merges_with_an_empty_base_path` |
| U13 | empty reference drops its own query | `_resolve.py` | `test_browser_cases::test_resolution_matches_the_browser` |
| U14 | network-path reference keeps dot segments | `_resolve.py` | `test_resolve::test_resolves_references` |
| U15 | userinfo split at the first `@` | `_parse.py` | `test_browser_cases::test_normal_form_matches_the_browser_href` |
| U16 | default https port 8443 | `_parse.py` | `test_browser_cases::test_normal_form_matches_the_browser_href` |
| U17 | port length checked before leading zeros are dropped | `_parse.py` | `test_parse::test_long_ports_are_refused_or_read_without_crashing` |
| U18 | fragment checked with the path set | `_parse.py` | `test_grammar_oracle::test_the_parser_matches_the_grammar_oracle` |
| U19 | empty path not written as `/` | `_parse.py` | `test_browser_cases::test_normal_form_matches_the_browser_href` |
| U20 | host ending in a dot not checked as a number | `_host.py` | `test_validate::test_rejects_invalid_or_non_http_urls[http://1.2.3.4./]` |
| U21 | `0x` prefix matched as `0X` | `_host.py` | `test_parse::test_each_rule_reports_its_reason[http://a.0x10/-ambiguous-ipv4]` |
| U22 | upper-case IPvFuture marker not recognised | `_host.py` | `test_grammar_oracle::test_the_parser_matches_the_grammar_oracle` |
| U23 | CLI status reset by a later valid URL | `_cli.py` | `test_cli::test_valid_url_after_invalid_url_retains_failure_status[arguments-normal]` |
| U24 | lone CR on stdin not a line end | `_stdin.py` | `test_cli_stdin_model::test_seeded_streams_match_the_documented_model[0]` |
| U25 | subclass contents read through an overridable `str()` | `_text.py` | `test_poison_strings::test_parsers_see_only_the_stored_text[True-RaisingStr]` |
| U26 | CLI output not flushed before returning | `_cli.py` | `test_cli_pipe::test_buffered_output_is_flushed_before_returning` |
| U27 | closed pipe EINVAL not recognised on Windows | `_cli.py` | `test_cli_pipe::test_a_closed_stdout_pipe_exits_one_without_any_message` |

## QA lens round of 2026-12-11 (on `bd03f0a`)

Lenses b, d and e passed (lens e: 58 of 58 mutations killed); lenses a and c failed on
two findings, both fixed in `0af94bc` and re-verified PASS by the same lenses:

- a: GUIDE named `main`, a private function, when describing the command line; it now
  says "the CLI's URL arguments".
- c: with its standard output closed early (`| head -c 10`) the CLI printed an `OSError`
  or `BrokenPipeError` traceback. It now flushes inside `main` and exits 1 quietly, with
  Windows `EINVAL` treated as a closed pipe, as in viaheader. Contracts in
  `tests/test_cli_pipe.py` (a real child process with its stdout closed, `EINVAL` on
  Windows only, the replaced `sys.stdout`, the final flush): all four failed on
  `bd03f0a` and pass on `0af94bc`. Documented in README, GUIDE and CHANGELOG 1.0.0.

## Earlier QA rounds

Five author-run lens rounds on 2026-11-01 reported 17 findings (A-01, B-01, C-01, C-02,
E-001 to E-013); each was fixed with a contract that failed first, and every reported
mutation was re-applied and killed. Fix commits: `37bddaa`, `2d6b2b3`, `17aaec8`, `5d0f84d`,
`67b0695`, then `8f4805c` (one string boundary and one stdin model, with family contracts).
