# bamMeta

**bamMeta** is a Python package for processing CUT&Tag data from filtered BAM
files.  It automates the full journey from raw alignments to publication-ready
metagene profile plots:

```
filtered BAMs
    │
    ├── deeptools bamCoverage ──► per-sample BedGraph  ──► SEACR (stringent) ──► per-sample peaks
    │                                                                              │
    │                                                                              └── merge all peaks
    │                                                                                       │
    └── deeptools bamCoverage ──► per-sample BigWig ────────────────────────────────────────┤
                                                                                            │
                                                               deeptools computeMatrix ◄────┘
                                                                        │
                                                               deeptools plotProfile
                                                                        │
                                                               metagene_profile.png
```

---

## Requirements

| Tool | Install |
|------|---------|
| Python ≥ 3.9 | — |
| [deeptools](https://deeptools.readthedocs.io/) | `conda install -c bioconda deeptools` |
| [SEACR](https://github.com/FredHutch/SEACR) | see SEACR README; `SEACR.sh` must be on `PATH` |
| [bedtools](https://bedtools.readthedocs.io/) | `conda install -c bioconda bedtools` |

---

## Installation

```bash
# Clone and install in editable mode
git clone https://github.com/Yuling-Zhao/bamMeta.git
cd bamMeta
pip install -e .

# Or install directly from GitHub
pip install git+https://github.com/Yuling-Zhao/bamMeta.git
```

---

## Quick start

### Command-line interface

```bash
# Minimal run (all defaults, mm10 effective genome size)
bammeta run cond1_rep1.filtered.bam cond1_rep2.filtered.bam \
            cond2_rep1.filtered.bam cond2_rep2.filtered.bam

# Full options
bammeta run cond1_rep1.filtered.bam cond1_rep2.filtered.bam \
            cond2_rep1.filtered.bam cond2_rep2.filtered.bam \
    --output-dir results/bamMeta \
    --labels cond1_r1 cond1_r2 cond2_r1 cond2_r2 \
    --normalization RPGC \
    --effective-genome-size 2407883318 \
    --seacr-mode stringent \
    --seacr-threshold 0.01 \
    --matrix-mode reference-point \
    --reference-point center \
    --before 3000 --after 3000 \
    --plot-type lines \
    --colors "#E64B35" "#4DBBD5" "#00A087" "#3C5488" \
    --threads 8

bammeta run --help   # full option reference
```

### Python API

```python
from bammeta import run_pipeline
from bammeta.config import BamMetaConfig

cfg = BamMetaConfig(
    normalization="RPGC",
    effective_genome_size=2407883318,  # mm10
    seacr_mode="stringent",
    seacr_threshold=0.01,
    matrix_mode="reference-point",
    reference_point="center",
    before_region=3000,
    after_region=3000,
    plot_type="lines",
    colors=["#E64B35", "#4DBBD5"],
    output_dir="results/bamMeta",
    number_of_processors=8,
)

result = run_pipeline(
    bam_files=[
        "cond1_rep1.filtered.bam",
        "cond1_rep2.filtered.bam",
        "cond2_rep1.filtered.bam",
        "cond2_rep2.filtered.bam",
    ],
    config=cfg,
    sample_labels=["cond1_r1", "cond1_r2", "cond2_r1", "cond2_r2"],
)

print(result["plot"])          # Path to metagene_profile.png
print(result["unified_peaks"]) # Path to merged peak BED
```

---

## Output directory structure

```
bamMeta_output/
├── bedgraphs/
│   ├── sample1.bedgraph
│   └── ...
├── bigwigs/
│   ├── sample1.bw
│   └── ...
├── peaks/
│   ├── sample1.stringent.bed
│   └── ...
├── unified_peaks/
│   └── unified_peaks.bed       ← merged peaks across all conditions
├── matrix/
│   └── bamMeta_matrix.mat.gz
└── plots/
    ├── metagene_profile.png     ← final figure
    └── metagene_profile.tab     ← underlying data table
```

---

## Configuration reference

All options are exposed via `BamMetaConfig` (see
[bammeta/config.py](bammeta/config.py)):

| Parameter | Default | Description |
|-----------|---------|-------------|
| `normalization` | `"RPGC"` | bamCoverage normalisation |
| `effective_genome_size` | `2407883318` | mm10; change for other genomes |
| `bin_size` | `10` | bamCoverage bin size (bp) |
| `seacr_threshold` | `0.01` | SEACR numeric FDR |
| `seacr_mode` | `"stringent"` | SEACR mode |
| `seacr_control` | `"non"` | No IgG control |
| `matrix_mode` | `"reference-point"` | computeMatrix mode |
| `reference_point` | `"center"` | Peak centre as anchor |
| `before_region` | `3000` | bp upstream |
| `after_region` | `3000` | bp downstream |
| `bin_size_matrix` | `50` | computeMatrix bin (bp) |
| `number_of_processors` | `8` | CPU threads |
| `plot_type` | `"lines"` | plotProfile style |
| `colors` | four hex colours | One per sample |
| `per_group` | `False` | `--perGroup` in plotProfile |
| `output_dir` | `"bamMeta_output"` | Root output folder |

---

## Development

```bash
pip install -e ".[dev]"
pytest          # run test suite
```

---

## Citation / acknowledgements

If you use bamMeta in your work, please cite the underlying tools:

- **SEACR**: Meers *et al.* 2019, *eLife* — https://doi.org/10.7554/eLife.46314
- **deeptools**: Ramírez *et al.* 2016, *Nucleic Acids Research* — https://doi.org/10.1093/nar/gkw257
- **bedtools**: Quinlan & Hall 2010, *Bioinformatics* — https://doi.org/10.1093/bioinformatics/btq033

---

## License

[MIT](LICENSE)
