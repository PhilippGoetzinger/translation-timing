# When the same WordPress language pack changes

[Release 1.0.0](https://github.com/PhilippGoetzinger/translation-timing/releases/tag/v1.0.0) · [Original archive · 10.5281/zenodo.25570544](https://doi.org/10.5281/zenodo.25570544)

A plugin can keep its version number while translators keep working. If you download the right version months later, can you still tell how much of the interface was translated a week after release?

**About one in five apparent improvements disappeared** when we checked the language pack available at the time. This held in two separate samples of WordPress plugins.

![Each dot is a release and locale with a positive gain on later download. Nine of 44 in sample A and 16 of 82 in sample B showed no positive gain in the dated archive.](figures/gains.svg)

Each comparison uses the same source strings and the same release dates. A gain means that more of those strings had translations on day seven than on the day before release. Only the copy of the translation catalog changes.

| Sample | Plugins | Gains absent at the cutoff | Share | 95% bootstrap interval |
| --- | ---: | ---: | ---: | ---: |
| [A · one locale per plugin](replication/data/gains_A.csv) | 138 | 9 of 44 | 20.5% | 9.3% to 33.3% |
| [B · two locales per plugin](replication/data/gains_B.csv) | 119 | 16 of 82 | 19.5% | 10.3% to 30.2% |

The denominator counts release and locale pairs that show a gain in the later download. The samples use different selection rules, so the two shares describe their respective samples. The archive records what was available. Individual sites may have installed a different file.

## Try it with two strings

The [worked example](replication/example.py) starts with translations for “Save” alone. A later copy also covers “Export”. Using that copy to reconstruct the first week gives the plugin credit for a translation that arrived later.

Use Python 3.12 from the repository root. Once NumPy is installed, both checks run offline.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r replication/requirements.txt
python replication/example.py
python replication/reproduce.py
```

The two-plugin example prints a 25 percentage point change using later downloads and zero using dated copies. The second command checks the archived files, recomputes both rows above with 9,999 bootstrap draws per sample and ends with `All checks passed.`

## Inspect the evidence

[Methods](replication/METHODS.md) · [Data dictionary](replication/DATA.md) · [Source extraction example](replication/README.md#run-the-checks) · [Verification workflow](.github/workflows/verify.yml)

The archive contains aggregate counts and code. You can reconstruct the gain classifications and check the reported interval endpoints. The original plugins, translated files and contributor records stay outside this repository.

## Cite the archived dataset

Philipp Goetzinger (2026). *Replication data and code for “How Later Downloads Change Measured Translation Gains in WordPress Plugins”*. Version 1. Zenodo. [doi.org/10.5281/zenodo.25570544](https://doi.org/10.5281/zenodo.25570544)

The [replication directory](replication/) contains the 40 files from the original archive, unchanged. The figure, introduction and automated checks sit outside that directory. The deposited material is available under [CC BY 4.0](LICENSE.md).
