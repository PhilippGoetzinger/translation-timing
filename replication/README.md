# How Later Downloads Change Measured Translation Gains in WordPress Plugins

Replication data and code · Philipp Goetzinger · December 2026  
Zenodo DOI reserved for this record · 10.5281/zenodo.25570544

The question is whether a later download for the right plugin version and locale gives the same answer as the catalog at the reporting date. The source keys and the dates at which packs appeared are identical in the two reconstructions. The study treats the dated catalog as a reference for measurement. It does not infer what any website installed.

## Run the checks

Use an isolated Python environment with Python 3.12 and NumPy 2.x. The analysis host used Python 3.12.3 and NumPy 2.5.5. No web service, account or plugin installation is needed for these checks.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 reproduce.py
python3 example.py
```

The optional extraction example uses the PHP command line with its tokenizer and GNU gettext's msgfmt on the search path.

```sh
python3 extract.py
python3 guard.py
```

The examples use invented strings and mock change histories. The programs read source as text and never run a plugin. SHA256SUMS covers the supplied files apart from itself. The first check stops on a checksum mismatch. Keep an unmodified copy to verify results before making changes.

## What can be reproduced

- From the joint count frequencies, reproduce every positive-gain count, matched and unmatched observations, and the complete plugin-level percentile bootstrap for those proportions. This includes the one-point and five-point variants. Cases without a matching offer are retained in the resampling frame.
- From sums of coverage fractions, reconstruct the means in Table 1 and both paired shifts. From aggregate bootstrap histograms, recalculate the displayed continuous interval endpoints. These histograms preserve the distribution of resampled means to 0.0001 percentage points. They do not reconstruct individual plugin contributions or allow arbitrary new weighting schemes.
- Cross-check the signed gain tables, target counts, number of dated reads and differences in file content. The recorded file comparison uses an inventory frozen in December 2026. A later request to a download address is a new observation.
- Use estimates.py, guard.py, extract.py and literals.php to apply the core rules to other inputs. See METHODS.md for the sampling, measurement, uncertainty and provenance details. DATA.md documents the tables.

The full extraction is restricted to the research environment. This record excludes names and identifiers of individual plugins, contributor profiles, complete source and translation files, and any row-level crosswalk. The public aggregates cannot restore the original archives or reproduce the initial selection of individual plugins. The input snapshots may have changed since collection. No messages, customer sites, user sessions or installation records enter the analysis.

## Check values

For one locale per plugin, 9 of 44 download gains have no positive dated counterpart, or 20.5%. For two locales per plugin, the fraction is 16 of 82, or 19.5%. The paired shifts in the change between periods are 1.84 and 0.55 percentage points. The signs in the two samples refer to different sets of plugins. Do not pool the samples as a random draw from the directory.

All data in this record describe public software artifacts at an aggregate level. The release includes the analysis routines and fixtures for this measurement exercise. No third-party plugin or translation is redistributed.
