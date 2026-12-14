# Releasing

Each release is a GitHub release with exactly one zip attached. The zip contains the
configuration as it is in the repository at the release commit (`scenarios.xml`,
`scenarios_zugferd1.xml`, `Schema/`, `resources/`, `README.md`, `LICENSE`), without a
top-level folder. Repository tooling (`.github/`, `.gitattributes`, this file, `BACKLOG.md`,
`CHANGELOG.md`) is left out via `export-ignore` in `.gitattributes`. The same list is
fixed in `.github/scripts/release_check.py` (`TOOLING_*`); keep both in step.

## Naming

| Item  | Pattern                                                          | Example                                                     |
|-------|------------------------------------------------------------------|-------------------------------------------------------------|
| Tag   | `validation-configuration-zugferd-<version>`                     | `validation-configuration-zugferd-2.6`                      |
| Title | `Validator Configuration <valid-from> compatible with ZUGFeRD <version>` | `Validator Configuration 2027-01-04 compatible with ZUGFeRD 2.6` |
| Zip   | `validation-configuration-zugferd-<version>-<valid-from>.zip`    | `validation-configuration-zugferd-2.6-2027-01-04.zip`       |

`<version>` is the ZUGFeRD version. `<valid-from>` is the date from which the
ZUGFeRD / Factur-X version applies (not the publishing date).

## Steps

1. Merge the update pull request into `main`. The release commit must contain
   - `<name>Validator Configuration ZUGFeRD <version></name>` in `scenarios.xml`,
   - "to validate ZUGFeRD `<version>` / ..." in `README.md`,
   - the schemas and `Schema/Factur-X-*.xslt` wrappers of the new version, without files
     of the previous version.
2. In GitHub open **Actions → Release → Run workflow** (run it from `main`) and enter
   - `version`: ZUGFeRD version, e.g. `2.6`
   - `valid_from`: e.g. `2027-01-04`
   - `ref`: `main` (a branch; its current head is released). Other commits are not
     supported: pushing the tag can fail when the commit carries a workflow revision that is
     no longer at a branch head.
   - `draft`: tick it to review the release before publishing.
3. The workflow
   - checks the inputs and that neither the tag nor a release or draft for it exists,
   - builds the zip with `git archive` and checks it with
     `.github/scripts/release_check.py` (taken from the workflow revision, not from `ref`):
     same files as the commit, byte for byte, nothing else; `scenarios.xml` and `README.md`
     name the version; every `<location>` points to a file inside the zip,
   - pushes the tag at the checked commit; the step fails unless the push created a new
     tag,
   - creates a draft release with title, generated notes and the zip, downloads the zip
     again and checks that it is identical,
   - publishes the release and marks it as latest (unless `draft` was ticked).
4. If `draft` was ticked: review the release on GitHub and publish it there.

Do not upload or replace the zip by hand.

## If the workflow fails

- Failed in "Check inputs" or "Build and check zip": nothing was created. Fix the cause
  (for an existing tag: choose the right version, never delete an existing release) and
  run it again.
- Failed in "Create tag": the tag was not created by this run. Delete nothing; find out
  who created the tag and why.
- Failed after "Create tag" (its log ends with the notice "created tag ... at ..."): this
  run created the tag and possibly a draft release. Delete only that draft and that tag,
  then run the workflow again.
