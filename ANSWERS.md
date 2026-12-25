# Lab S3 and S4: answers

## Lab S3

**Q1. Which files does `dvc init` create, and why commit them?**
`dvc init` creates the `.dvc/` folder and a `.dvcignore` file:
- `.dvc/config` holds the project's DVC settings, including the default remote (`localremote` at first, `b2` since Task 4).
- `.dvc/.gitignore` keeps the cache, temp files and `config.local` out of Git.
- `.dvcignore` lists files DVC must not track. It works like `.gitignore`.

They go into Git so everyone who clones the repo gets the same DVC setup and remote. Without them, `dvc pull` would not know where the data lives.

**Q2. What's inside `dataset.csv.dvc`, and why does Git ignore the CSV?**
It's a small text "pointer" file:
```yaml
outs:
- md5: 9dae48e301923a1577850b70e5a1d682   # fingerprint of the file's exact content
  size: 20605
  hash: md5
  path: dataset.csv
```
`dvc add` writes `dataset.csv` into `data/.gitignore`, so Git only versions the pointer. Big or frequently changing data would make the Git history heavy and slow, and Git can't diff binary or large files well. A new version of the data changes only the md5 line, so each Git commit or tag points to one exact version of the data.

**Q3. Where is the content stored?**
- **DVC cache:** `.dvc/cache/files/md5/<first 2 characters of the md5>/<the rest>`. Every version is stored once, named by its md5. Here that is `.dvc/cache/files/md5/9d/ae48e3…` for v1.0.
- **Remote:** `dvc push` copies the same files into the remote. Our first remote was a local folder outside the repo, `../dvc-storage/mlops-pipeline/files/md5/…`. Since Task 4 the default one is online. `dvc pull` (or `dvc.api.read(..., rev="v1.1")` in the app) brings a version back from the cache or the remote.

**Q4. Why is the code in Git but the data in DVC?**
They are different kinds of files:
- Code is small text that people edit line by line, so Git's diffs, branches and reviews suit it.
- Data is large, often binary, and replaced as a whole. In Git it would bloat every clone forever.

DVC keeps the heavy files in a cache or remote, and Git keeps the small pointers. So one Git commit (or tag such as `v1.2`) still pins both the exact code and the exact data. That is what makes an experiment reproducible.

### Task 4: remote storage
Azure for Students did not accept our university email, so we used **Backblaze B2**. The idea is the same: a private online storage that DVC uses as a remote.

**Storage account, container, blob?**

| Azure | Backblaze B2 | Like |
|---|---|---|
| Storage account: the top level, with a unique name, a region and keys | Account | a hard disk |
| Container: a group of blobs | Bucket (`heart-dvc-2026-4817`) | a folder |
| Blob: one stored object | File | a file |

**What was written in `.dvc/config`?** The name and the address of the remote, but no password:
```ini
[core]
    remote = b2
['remote "b2"']
    url = s3://heart-dvc-2026-4817/heart
    endpointurl = https://s3.eu-central-003.backblazeb2.com
    region = eu-central-003
```
The key is in `.dvc/config.local`, which Git ignores.

**What do you see in the bucket?** Not `dataset.csv`, but files named by their md5, one for each data version (for example `heart/files/md5/9d/ae48e3…` for v1.0), plus the files made by the pipeline. A plain `dvc push` sends only the current version. To send the old ones we used `dvc push --all-tags`.

## Lab S4

### Task 1: the secret
**Why can't the workflow use `.dvc/config.local`?** Git ignores this file, so it exists only on our PC. The runner is a new machine that gets only what is on GitHub. The file must stay out of Git because it holds the key. So the key is saved as two GitHub secrets, `B2_KEY_ID` and `B2_APPLICATION_KEY`. It is a second key that can only read.

### Task 3: push and watch
- **Did a run start?** Yes, on the push to `main`. The [first run](https://github.com/FAROUK-debug/mlops-pipeline/actions/runs/51779672253) failed because the secrets were pasted with an extra line break. We made the workflow remove it, and the [second run](https://github.com/FAROUK-debug/mlops-pipeline/actions/runs/51779825445) passed.
- **Which data version did the runner download?** v1.3. The log prints `dataset.csv.dvc`, and its md5 `ca37dcb1…` is the one of tag v1.3 (`git show v1.3:data/dataset.csv.dvc`).
- **What accuracy was printed?** 0.8361, the same as on our PC. After we improved the model, it became [0.8525](https://github.com/FAROUK-debug/mlops-pipeline/actions/runs/51780710974).

**Break it on purpose.** On a test branch we changed the data and did `git push` without `dvc push`. The step "Pull data" [failed](https://github.com/FAROUK-debug/mlops-pipeline/actions/runs/51780025824/attempts/1) with "Missing cache files", and the training did not start: GitHub had the md5, but the file was not in the bucket. After `dvc push`, the same run [passed](https://github.com/FAROUK-debug/mlops-pipeline/actions/runs/51780025824) (263 rows, accuracy 0.8113). So `dvc push` must come before `git push`.

### Task 4: other triggers
**A. Manual run** (`workflow_dispatch`). The **Run workflow** button is in the Actions tab, on the page of the `train` workflow. It appears only when the file is on the default branch. Only people with write access to the repo can click it. [Example](https://github.com/FAROUK-debug/mlops-pipeline/actions/runs/51780502763).

**B. Train only when needed** (`paths`).
- Push of `README.md` and `ANSWERS.md` only: no run, because no changed file is in the `paths` list.
- Push of a new data version: [a run started](https://github.com/FAROUK-debug/mlops-pipeline/actions/runs/51780869325), because `data/dataset.csv.dvc` changed. The CSV itself is not in Git.
- The list also has `src/data/`, `src/train.py` and `params.yaml`, because our training code is there.

**C. Every night at 02:00** (`schedule`). The five fields are minute, hour, day of the month, month and day of the week. GitHub reads the time in UTC and Tunis is UTC+1, so 02:00 is `0 1 * * *`. GitHub can start it late, and it stops the schedule of a public repo after 60 days without activity.
