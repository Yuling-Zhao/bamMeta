# Detailed usage guide

## 1. Prepare your BAM files

Each BAM file must be:
- Filtered (duplicates removed, multi-mappers excluded)
- Sorted and indexed (`.bai` in same directory)

Example filtering with samtools + picard:
```bash
# Remove duplicates and low-MAPQ reads
samtools view -b -q 20 sample.bam \
    | samtools sort -o sample.filtered.bam
samtools index sample.filtered.bam
```

## 2. SEACR installation

bamMeta calls `SEACR.sh` as an external command.  Install from the
[SEACR GitHub repo](https://github.com/FredHutch/SEACR) and add it to `PATH`:

```bash
git clone https://github.com/FredHutch/SEACR.git
export PATH="$PATH:/path/to/SEACR"
```

## 3. Adjust genome-specific parameters

| Genome | Effective genome size |
|--------|-----------------------|
| mm10   | 2,407,883,318         |
| hg38   | 2,913,022,398         |
| hg19   | 2,864,785,220         |
| dm6    | 142,573,017           |

Pass the correct value via `--effective-genome-size` (CLI) or
`BamMetaConfig(effective_genome_size=...)` (Python API).

## 4. Multi-condition experiments

Supply BAMs **in the order** you want them to appear in the legend.  Use
`--labels` (CLI) or `sample_labels=` (API) to assign human-readable names:

```bash
bammeta run \
  KO_rep1.bam KO_rep2.bam WT_rep1.bam WT_rep2.bam \
  --labels KO_r1 KO_r2 WT_r1 WT_r2
```

## 5. Custom colours

Provide one hex colour (or matplotlib named colour) per sample:

```bash
--colors "#E64B35" "#E64B35" "#4DBBD5" "#4DBBD5"
```

## 6. Using the Python API in a notebook

```python
from bammeta import run_pipeline
from bammeta.config import BamMetaConfig
import glob

bams = sorted(glob.glob("filtered_bam/*.bam"))
labels = [Path(b).stem for b in bams]

result = run_pipeline(
    bam_files=bams,
    sample_labels=labels,
    config=BamMetaConfig(output_dir="notebook_output"),
)

# Display the plot inline
from IPython.display import Image
Image(str(result["plot"]))
```
