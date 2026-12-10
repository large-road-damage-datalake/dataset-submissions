# Submit a Dataset to LRDDB

Add your road damage dataset to the [Large Road Damage Database](https://lrddb.dev). You send a small package describing it (statistics, documents and a few sample images), not the dataset itself.

## Before You Start

- The dataset can be downloaded straight from a public link, with no request form or agreement.
- Its licence lets you share the sample images.
- It is not already on [lrddb.dev](https://lrddb.dev).

## 1. Build the Package

Follow the guide in [dataset-template](https://github.com/large-road-damage-datalake/dataset-template). Name the output folder exactly as your `dataset_id`. The run must end with `Submission checks passed`.

## 2. Open a Pull Request

1. Fork this repository and clone your fork.
2. Copy your package folder to `submissions/<dataset_id>/`.
3. Commit, push to your fork, and open a pull request.

Git leaves out the files that stay on your computer, such as `stats/stats.json`, so add files with git rather than the web upload.

## 3. Review

The checks run on your pull request. If they fail, open the run's summary to see what to fix, change your config, build again and push the new files. Do not edit the generated files by hand.

If a class name is not recognised, open an issue describing what it marks.

Once a maintainer merges the pull request, your dataset gets its own repository and appears on the website. To change it later, send another pull request here.

---

## For Maintainers

### Reviewing a Pull Request

Merge only when every changed file is under `submissions/` and the check passed: a pull request that edits `.github/` can fake a passing check. For a first-time contributor, GitHub waits for you to approve the run; look at the changed files first.

The checks do not have the dataset, so look at:

- the licence, against what the dataset owners state
- the download link: it works without a request or agreement
- the countries, camera and viewpoint
- the sample images: road damage, labels aligned, nothing private such as faces or number plates
- overlap with datasets already in LRDDB (set `reuses_images_from_other_datasets` for collections)
- that the counts match the dataset's paper or download page

### Publishing

Merging runs `Publish datasets`, which creates `large-road-damage-datalake/<dataset_id>` with the submitted package and the scripts of `dataset-template`. It only ever changes repositories it created itself. Run it again from the Actions tab after a failure.

### One-time Setup

1. Create a [fine-grained token](https://github.com/settings/personal-access-tokens/new): resource owner `large-road-damage-datalake`, access to all repositories, repository permissions **Administration: read and write** and **Contents: read and write**.
2. In this repository, under Settings, Environments, create `publish`, limit it to the `main` branch, and add the token as the environment secret `PUBLISH_TOKEN`.

The token can change or delete any repository of the organisation: keep it only in that secret, and renew it when it expires.
