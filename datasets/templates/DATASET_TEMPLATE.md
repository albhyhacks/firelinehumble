# Dataset ID — official name

## Dataset identity

Record official or proposed name, unique ID, publisher, original publication/DOI, release date, verified version, geography, category, priority and verification scope. Distinguish provider documentation, manifest, file metadata and actual sample inspection.

## Purpose

State the available content and FIRELINE component. Identify training, pretraining, fine-tuning, independent validation, simulation, strategy or comparative use. Specify what the selected subset contributes.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial and temporal resolution | Report nominal spacing and actual observational support separately |
| Spatial grid dimensions and physical geographical extent | Use native values or state why variable |
| CRS and vertical datum | Inspect metadata |
| Sample and event/scenario counts | Distinguish windows, events and geography |
| Historical coverage | Use acquisition dates or scenario interval |
| Channel count, data types and units | Verify from manifest and representative file |
| File formats and compression | Distinguish encoding from packaging |
| Individual file size range and typical size | Distinguish published from measured bytes |
| Full dataset, smallest subset and extracted/processed size | Provide archive versus extracted size and calculation for any estimates |
| Recommended Python libraries | Tie to parser and transform |

Use “Not verified” where evidence is unavailable.

## Data structure

Describe directories, file names, extensions, columns, bands, array dimensions, units, missingness, QA, labels and target definition. Label any fabricated sample “Illustrative example — not original dataset data.”

## Dataset access

Record official repository, download, preview, user guide, publications, DOI, authentication, API and sample-first procedure. Document dataset-specific licence, attribution and restrictions separately from code terms.

## Requirement compatibility

Rate rows as Supported, Partial, Unsupported, Unverified or Not applicable, with a reason for each. Copy the full compatibility row set from an existing [profile](../common/era5.md) and adapt it to this dataset.

## Preprocessing strategy

Describe ingest and cleaning, coverage, georegistration, clipping, rasterization and resampling as applicable. Document timestamp joins, weather accumulation, units, features, fitting, event splits, QA and final data formats. Identify model assumptions and preserve native support.

## Training integration

Specify recommended architectures or physics/optimization use, model inputs and targets, tensor shapes, horizon, loss, metrics, cross-domain adaptation, native support and evaluation independence.

## Advantages and limitations

Record strengths, weaknesses, coverage and label uncertainty, source bias, leakage, missing requirements and distribution/access terms.

## Final selection decision

Choose one decision from the project’s defined set and justify the choice with evidence. See the [registry](../DATASET_REGISTRY.md) and [selection](../FINAL_SELECTION.md).

## Evidence and verification

| Claim | Supporting source | Exact URL | Section | Access date | Verification status |
| --- | --- | --- | --- | --- | --- |
| One testable claim per row | Official provider or cited author | Link to evidence | Page, table or manifest entry | Actual date, or undisclosed if inaccessible | Documentation, manifest, metadata, sample or unverified |

Record download or experimental results only after completing the relevant action.
