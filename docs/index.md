# dtx_to_wif

This package supports three different tasks:

1. [Convert several kinds of weaving files to WIF](#converting-files-to-wif).

2. [Find differences between two weaving pattern files](#differencing-files).

3. [Read weaving files into memory](#reading-files-into-memory).

This package is meant to be used from the [terminal](#terminal-applications). If you are not comfortable using a terminal, this may not be the right package for you.

## Supported formats

dtx_to_wif can convert the following kinds of weaving design files to WIF 1.1 files:

* FiberWorks .dtx files.
* TempoWeave .twa files.
* WeavePoint .wpo files (partially: see [known limitations](#known-limitations)).
* ProWeave .WRK files, including files containing multiple patterns. Please see [known limitations](#known-limitations).

It can also read standard WIF files that have the .wif or .wifw extension.
This is useful for [differencing files](#differencing-files) or [reading them into memory](#reading-files-into-memory).
Note: .wifw files may be written by WeaveIt; they are standard WIF files with a non-standard file extension.

## Converting Files To WIF

First [install](installing.md) the software.
Pay careful attention to where the `dtx_to_wif`, etc. executables are installed.
The path will be long on Windows.

Run your [terminal application](#terminal-applications).

Type one of the following on macOS or unix:

```
dtx_to_wif path1 path2 ...
twa_to_wif path1 path2 ...
wpo_to_wif path1 path2 ...
wrk_to_wif path1 path2 ...
```
If the program is not found, specify the path to it, as described in [installing](installing.md).

On Windows type:

```
<...path...>\dtx_to_wif.exe path1 path2 ...
<...path...>\twa_to_wif.exe path1 path2 ...
<...path...>\wpo_to_wif.exe path1 path2 ...
<...path...>\wrk_to_wif.exe path1 path2 ...
```
where `<...path...>` is the path to the file, as shown when you [installed](installing.md) `dtx_to_wif`.

The path arguments can be files or directories.
All files in a directory are converted, as well as all subdirectories, sub-sub-directories, etc.

Each new WIF file is written to the same directory as the original file with the same file name but a ".wif" extension.
If a WIF file with that path already exists, the old file is left unchanged, with a warning.
To overwrite existing files, run the command with option `--overwrite`.

If you run the command with option `-h` you will see all available options.

## Differencing Files

The command line program `diff_weaving` will compare two weaving files and print any differences in threading, picks, or thread color:

```
diff_weaving file1 file2
```
If the program is not found, specify the path to it, as described in [installing](installing.md).

On Windows type:

```
<...path...>\diff_weaving.exe path1 path2
```
where `<...path...>` is the path to the file, as shown when you [installed](installing.md) `dtx_to_wif`.

For tieup, treadling, etc.: the utility compares the shafts raised for each pick,
rather than the details of how that is specified.
Thus, for example, a liftplan pattern may compare equal to a treadled pattern,
and a sinking shed pattern may compare equal to a rising shed pattern.

The program also ignores thread thickness, thread separation, notes, pattern name, and program-specific data (private sections). The reason it ignores thread thickness and separation is because those are difficult to compare in a way that produces the expected results: they are floating point values that are quantized differently by different weaving programs, and may be in units that cannot be directly compared.

## Reading Files Into Memory

dtx_to_wif can read [supported](#supported-formats) weaving pattern files into memory.

The following functions support all file formats except ProWeave .WRK
(because they assume the input file contains one pattern):

* [dtx_to_wif.read_pattern_file][dtx_to_wif.read_pattern_file] to read a file.
* [dtx_to_wif.read_pattern_data][dtx_to_wif.read_pattern_data] to read the data as a string.

The data is read into an instance of [dtx_to_wif.PatternData][dtx_to_wif.PatternData].
This is used by [base_loom_server](https://r-owen.github.io/base_loom_server) dobby loom control software.
It could also be used by pattern visualization software and weaving design software.

To read a .WRK file into memory, call [dtx_to_wif.read_wrk][dtx_to_wif.read_wrk].
This returns a list of 0 or more [dtx_to_wif.PatternData][dtx_to_wif.PatternData].

To write [dtx_to_wif.PatternData][dtx_to_wif.PatternData] to a WIF file, call [dtx_to_wif.write_wif][dtx_to_wif.write_wif].

## Terminal Applications

The standard terminal applications are `Terminal` for macOS, and `cmd.exe` for Windows. Other terminal applications are available, but the standard ones are fine.

## Links

* [PyPi](https://pypi.org/project/dtx-to-wif/)
* [Documentation](https://r-owen.github.io/dtx_to_wif/)
* [Source Code](https://github.com/r-owen/dtx_to_wif)
* [Issue Tracker](https://github.com/r-owen/dtx_to_wif/issues)

## Known Limitations

### FiberWorks

There are a few minor differences from the WIF files that FiberWorks writes:

* The date the dtx file was created is not written to the WIF file, since WIF has no standard location for this information.
  FiberWorks saves it as a comment in the [TEXT] section ("; Creation ...").
* The default colors and separations for warp and weft may not match.
  This is just an internal detail, as the resulting pattern is the same.
  I have not figured out the algorithm FiberWorks uses to choose default colors and separations.

### ProWeave

ProWeave's .WRK file format is unique among supported formats in that it can store multiple patterns. This has several consequences:

  * If a ProWeave .WRK file contains more than one pattern, `wrk_to_wif` writes a separate WIF file for each pattern and appends " 1", " 2", etc. to the WIF file name.
  Nothing is appended to the WIF file name if a .WRK file only contains a single pattern.

  * ProWeave .WRK files are not supported by command-line utility [diff_weaving](#differencing-files).
    Convert them to WIF files to compare them to other patterns.

  * ProWeave .WRK files are not supported by generic functions [dtx_to_wif.read_pattern_file][dtx_to_wif.read_pattern_file] and [dtx_to_wif.read_pattern_data][dtx_to_wif.read_pattern_data],
  because those functions only return a single pattern.
    To read a ProWeave .WRK file into memory, call [dtx_to_wif.read_wrk][dtx_to_wif.read_wrk], which returns a list of 0 or more patterns.

A pattern is read as a liftplan if, and only if, its tieup looks like a liftplan: treadle N tied only to shaft N for all treadles.
I ignore the liftplan flag in the .WRK file because it was not reliably set in the sample files I received.

The .WRK file format does not support fiber thickness, fiber spacing, nor the sinking shed flag.

The ProWeave .WRK support is less well tested than the others.
The file format specification was provided "as is" and is a bit vague in places.
Many thanks to Anni Brown for providing helpful test files that cleared up the issues.

### WeavePoint

The WeavePoint .wpo reader cannot read notes, thread thickness, nor thread separation,
because those parts of the file specification were not provided.

Due to this limitation I consider `wpo_to_wif` only marginally useful.
However, the WeavePoint support is sufficient to allow [base_loom_server](https://pypi.org/project/base-loom-server/) to work with WeavePoint files.

## License

This software is licensed under the MIT license. See [license.txt](https://github.com/r-owen/dtx_to_wif/blob/main/license.txt) for details.

## Acknowledgements

* FiberWorks for providing the .dtx file specification.
* TempoWeave for providing the .twa file specification, and making it public.
* WeavePoint for providing the essential parts of the .wpo file specification.
* ProWeave for providing the .WRK file specification.
* Anni Brown for providing ProWeave .WRK test files and WIF equivalents.
