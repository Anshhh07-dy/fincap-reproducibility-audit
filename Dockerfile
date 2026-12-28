FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=UTC \
    PYTHONHASHSEED=42 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1

WORKDIR /workspace

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Runs the 7 core stages (Projects A & B, 192k benchmark, figures, and 72-test pytest suite).
# Does not run the separate confirmatory/ second exploratory pilot (see README.md Section 4).
CMD ["bash", "-c", "python3 src/audit_1008_statistics.py && python3 src/generate_synthetic_sx5e.py && python3 src/estimators.py && python3 src/run_all_experiments.py && python3 src/benchmark_storage.py && python3 src/generate_figures.py && pytest -q"]
