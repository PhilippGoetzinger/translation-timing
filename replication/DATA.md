# Data dictionary

All tables are UTF-8 CSV files with a header. A means one locale per plugin and B means two. They are distinct samples. The unit counts for target packs refer to plugin, release and locale combinations. An assignment means one file at one dated cutoff. Loading the same URL at two cutoffs counts twice. The two samples never share a plugin.

## Replication inputs

- **gain_cells** stores joint frequencies of counts per resampling unit, with no row order or identities from the original sample. For each combination of analysis and threshold, each frequency counts units with the indicated numbers of target offers, positive dated gains, positive download gains, positive download gains without a positive dated match and positive dated gains missed by the download. The last two columns before frequency are named unmatched and missed. Multiplying the columns by frequency and summing yields the marginals. A zero threshold means strictly positive. Positive thresholds are inclusive percentage-point cutoffs.
- **sums** reports counts of plugins, locales per plugin, key-locale opportunities, target offers and numbers of covered keys at baseline and endpoint. The two sum fields are sums of plugin coverage fractions before multiplication by 100. Subtract the baseline sum from the endpoint sum and multiply by 100 divided by the plugin count. This gives the equally weighted mean gain within a window. Use pooled hit counts and key-locale opportunities instead for key weighting.
- **resamples** gives the frequency distribution of aggregate bootstrap means for the later-minus-earlier difference. Divide bin by bins_per_point to recover the rounded mean in percentage points. Rounding contributes at most 0.00005 points to either linearly interpolated percentile. Only the shifts are included for sensitivity analyses.
- **settings** contains the seed, number of bootstrap draws, percentile probabilities and histogram scale.

## Estimates and diagnostics

- **gains** reports the marginals of gain_cells and the percentile limits in percent for 100 times unmatched divided by download. Undefined means bootstrap draws with a zero denominator. target_only_errors and screen_errors count disagreements with dated classifications in either direction when dated files are used only for target offers or only where the log indicates a dated read. Units refers to clusters for the profile variant and plugins elsewhere.
- **estimates** reports mean gains by window, the later-minus-earlier contrast and its percentile interval in percentage points. Dated and download are separate measurement sources. Shift is their difference, download minus dated. The two residuals subtract the all-dated result from the partial reconstruction. The primary rows include plugin-window-locale cases with no matching offer, each with a zero gain.
- **direction** cross-tabulates signed gains for dated and downloaded catalogs among actual matching offers. Each sign is −1, 0 or 1. Counts refer to releases in a locale.
- **influence** reports plugin counts by sign of the individual shift, mean absolute shift in points and extreme means over all single-plugin omissions.
- **roles** classifies assignments by window and baseline or target role. **audit** classifies the same assignments by log screening result. In both, po_changes and mo_changes count unequal text and compiled file hashes respectively. content_changes counts differences in decoded catalog mappings, ignoring metadata. coverage_set_changes counts differences in the subset of qualifying target keys. The label later indicates evidence of a change after the cutoff, unknown requests a precautionary read and reuse keeps the later download. **history** gives the common upper revision for the translation logs and request status counts.
- **frame** reports sample size, number of distinct locales, assignments, distinct addresses, addresses with multiple dated text hashes, plugins with matching compiled files for every assignment, linked plugin count and profile cluster sizes. The input digest covers a whole cohort and includes file fingerprints, revisions and screening decisions. It cannot recover an individual file.
- **days** counts matching offers and the subset sharing their first archive date with the program tag. **selection** reports source counts, exclusions and the complete-case denominators. **missing** documents the bounds for the original dated change in A. **versions** gives the analysis environment. The compiler used to generate the archived binaries was GNU gettext-tools 0.21.

## Analysis variants

Primary uses the complete sample and all literal keys. Single_revision retains plugins with one revision in each of the two target tag directories. At_least_20 requires 20 keys in both versions. Common uses only keys in both versions. Key_weighted pools hits within each window. By_profile holds all releases with the same linked author profile together when resampling. See METHODS.md for limitations.

In the settings table, weighted_seed applies to the pooled-key sensitivity only. All other analyses use seed.
