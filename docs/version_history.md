# Version History

## 4.9.1 ??

* Update pre-commit configuration.
* Minor style improvements.

## 4.9.0 2026-12-27

* The command-line utilities now ignore the case of the file suffix.
  So, for example, dtx_to_wif will convert foo.dtx, foo.DTX, foo.Dtx, etc.,
  to foo.wif. Note that if you have foo.DTX and foo.dtx in the same directory,
  dtx_to_wif will try to write the converted results for each to the same .wif file,
  with the result that only one file is actually converted.
* For patterns that contain both tieup and treadling, the liftplan (if present) checked.
  If it matches the tieup and treadling it is retained.
  Otherwise it is ignored with a warning, and the pattern has no liftplan.
* Patterns with invalid default colors can now always be read;
  the invalid values are changed to valid values, with a warning.
  Formerly such files were only read if the default color was not
  actually used in the cloth.
* Changes for users of the in-memory data structures:

    * Added `PatternData` methods `get_max_shaft`, `get_max_treadle`, `get_pick_rising_shafts`, and `get_pick_shafts`.
      Use these when possible, to reduce the need to know details about the tieup, treadling, and liftplan.
    * `make_liftplan` now optionally retains shaft 0.
    * Added `make_rising_liftplan` to get rising shafts, even for a sinking-shed pattern.
  
* Fixed issues found by Claude AI, with help from the same. Fixes include:

    * diff_patterns now correctly handles sinking shed patterns.
    * Files with the common Windows encoding can now be read.
    * Handles a wider variety of badly formed files.

* Expanded the unit tests.

## 4.8.1 2026-12-22

* Fixed an incompatibility with Python 3.15:
  the code used a private symbol from dataclasses, rather than the correct public symbol.
  Thanks to Joan for the bug report.
* Changed the `make_liftplan` function to retain picks that lift no shafts.
  This affects the `diff_weaving` command-line utility and the `diff_patterns` function:
  picks that lift no shafts are compared, rather than being ignored.

## 4.8.0 2026-12-15

* Add support for ProWeave WRK files, including command line utility `wrk_to_wif`.

## 4.7.1 2026-09-03

* Bug fix for reading FiberWorks dtx files: read the sinking shed indicator.
  Thanks to Barry Duncan of TempoWeave for the report.

## 4.7.0 2026-06-06

* Warning: this version requires Python 3.11 (it formerly required 3.10).
* Add support for TempoWeave twa files, including command line utility `twa_to_wif`.
* Add command-line utility `diff_weaving`.
* Add utility function `make_liftplan`.
* Improve the WIF reader and `PatternData` class to handle missing default values:

    * If warp or weft thickness or separation are specified but the corresponding
      default value is not, ignore the thickness or separation data with a warning.
    * Treat a missing default warp or weft color the same as a default color that is out of range:
      if the default value is used (because some ends or picks don't specify color),
      reject the data; otherwise warn and set the default to a valid value.

## 4.6.0 2026-05-22

* Add class BinaryFileReader to simplify code that reads binary weaving files, such as WeavePoint files.
* Update wpo_reader to use BinaryFileReader.
* Fix an error message in PatternData (two numbers were swapped).

## 4.5.2 2026-03-13

* Read .wifw files. These are standard WIF files with a nonstandard extension that may be written by WeaveIt.

## 4.5.1 2026-03-11

Be more flexible about malformed WIF files, specifically:

* Accept files that have values with no = after them.
* Accept duplicate entries.
* Ignore initial lines before the [WIF] section.

## 4.5 2026-02-04

Handle notes in dtx and WIF files, and private sections in WIF files:

* PatternData: add `notes` and `private_sections` attributes.
* read_dtx: read the Notes section.
* read_wif and write_wif: read and write NOTES and PRIVATE... sections.

## 4.4 2025-09-29

Tweak PatternData to permit the following error: if warp.color or weft.color is out of range,
but every warp or weft thread specifies a valid color (so the default color is never used),
warn and change warp.color or weft.color to a valid value.
This works around a bug in one WIF writer.

## 4.3.1 2025-06-03

Fix an incompatibility with Python older than 3.12.
Document 3.10 as the earliest supported version of Python. (3.9 does not work.)

## 4.3 2025-05-01

Add API documentation using MkAPI.

Change code documentation from numpy to google doc format.

## 4.2.1 2025-04-28

Add mkdocs documentation, including a version history.

Update github links to point to dtx_to_wif instead of dtx_to_wif_converter.

## 4.2 2025-04-18

Add `read_pattern_data` and `read_pattern_file` functions, which read any supported file format.
This is now the recommended way to read pattern files.

Fix reading WeavePoint files with multi-byte masks.

Improve WeavePoint test data.

At this point I consider WeavePoint .wpo files support to be release quality.
The code still cannot read thread thickness and separation, but adding that would require information from the WeavePoint folks that they have been reluctant to provide, or risky reverse-engineering.

## 4.1.1 2025-04-07

Fix color range when reading WeavePoint files

## 4.1 2025-04-03

Factor out common code between `run_dtx_to_wif` and `run_wpo_to_wif` into a new internal function.

## 4.0 2025-04-02

Add experimental support for reading WeavePoint .wpo files and converting them to WIF files.

## 3.2 2025-03-13

Update the ReadMe.

Move test data into the package and use standard packaging tools to read them.

Remove pytest as a requirement.

## 3.1.0 2025-03-13

Bug fix: read_wif failed on files with no value after the key

## 3.0.2 2025-01-27

ReadMe.md: clarify an instruction.

PatternData: fix a doc string.

Simplify the way the build system (pyproject.toml) finds non-Python files.

## 3.0.1 2024-12-07

Add py.typed file so that other software can see this package's type hints (e.g. when running mypy).

## 3.0 2024-11-25

Rename the `DrawdownData` class to `PatternData`, and generally use the term "pattern" or "weaving pattern" instead of "drawdown.
This should only affect software that uses `dtx_to_wif` as a library.

## 2.0 2024-09-23

* Make a pip-installable package.
* Add `read_wif` function to read WIF files.
* Rename the dtx reader to `read_dtx`.
* Rename the WIF writer to `write_wif`.
* Read file data into `DrawdownData`, a dataclass that is intended to model the WIF standard.
* Expand the unit tests.

## 1.2 2024-06-10

Unify color and separation handling:

* If all values are default, omit the relevant section.
* If any values are not default, list the value for every end or pick.

Add a unit test.

## 1.1 2024-06-10

Bug fix: only folders (not files) could be specified as input.

## 1.0 2024-06-08

First release
