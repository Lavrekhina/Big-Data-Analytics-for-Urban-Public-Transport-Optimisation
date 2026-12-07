# Big-Data-Analytics-for-Urban-Public-Transport-Optimisation
Analysing Congestion, Service Reliability, Route Efficiency and Temporal Transport Patterns
(CPS6005 Big Data Analytics, Assessment 2: TerraFlow Analytics case study)

An end-to-end big data pipeline on a GTFS-derived bus segment dataset (Pune, PMPML):
HDFS storage in Docker, PySpark cleaning (DataFrames, RDDs, Spark SQL), Spark MLlib models,
statistical and Bayesian analysis, a Dash dashboard, a Bokeh chart and D3.js visualisations.

## Repository structure
| Path | Contents |
|---|---|
| `docker/docker-compose.yml` | HDFS namenode, 2 datanodes, Jupyter (PySpark 3.5) |
| `notebooks/01_data_cleaning.ipynb` | Ingest from HDFS, type casting, `trip_id` parsing, missing-value removal, 3–120 km/h speed filter, `time_window` from arrival time, Parquet output |
| `notebooks/02_eda.ipynb` | EDA, RDD step (segments per route), Spark SQL queries, charts, delay time series (delay vs segment median in 5-minute bins) |
| `notebooks/03_model.ipynb` | MLlib congestion classifier (RF tuned with grouped 3-fold CrossValidator vs logistic regression vs majority baseline, class weights, per-class F1) and speed regression (RF vs linear vs baseline), on a train/test split grouped by segment, confusion matrix heatmap |
| `notebooks/04_stats.ipynb` | Kruskal-Wallis, chi-square, post-hoc Mann-Whitney per route with Holm correction, Spearman correlations (seaborn heatmap), Bayesian Beta-Binomial models |
| `notebooks/05_export.ipynb` | Aggregates for the dashboard and D3, time-window partitioned Parquet, timing of caching and partition pruning |
| `notebooks/06_python_stack.ipynb` | Dask parallel ingest, seaborn charts, scikit-learn baseline |
| `notebooks/07_bokeh.ipynb` | Bokeh interactive chart: route speed vs median SRI per time window (dropdown, hover, zoom), saved to `notebooks/figures/bokeh_route_windows.html` |
| `notebooks/figures/` | Saved figures used in the report |
| `notebooks/dashboard_data/` | Small CSV aggregates exported from Spark (median SRI per route, route x hour and segment) |
| `dashboard/app.py` | Dash dashboard (hotspot heatmap, route efficiency, hourly congestion mix) |
| `d3/index.html`, `d3/network.html` | D3.js route efficiency bubble chart and congestion network map |
| `docs/` | HDFS evidence: `fsck` report, failover test script and its output; `container_versions.txt` (library versions inside the Jupyter container) |

## Requirements
- Docker Desktop with Docker Compose v2 (allocate at least 4 GB memory; 6 GB or more recommended)
- Python 3.11+ on the host for the dashboard (`pip install -r requirements.txt`, versions pinned)
- Notebook libraries come from the `jupyter/pyspark-notebook:spark-3.5.0` image; exact versions are in `docs/container_versions.txt`
- `gtfs-data.csv` in `data/` (not committed; see `.gitignore`)

## How to run

### 1. Start the cluster
```
cd docker
docker compose up -d
docker ps   # namenode, datanode, datanode2, jupyter should be running
```

### 2. Load the raw data into HDFS (replication 2)
```
docker compose cp ../data/gtfs-data.csv namenode:/tmp/
docker compose exec namenode hdfs dfs -mkdir -p /data/raw
docker compose exec namenode hdfs dfs -put -f /tmp/gtfs-data.csv /data/raw/
docker compose exec namenode hdfs dfs -setrep -w 2 /data/raw/gtfs-data.csv
# let the Jupyter user (jovyan) write the cleaned data under /data
docker compose exec namenode hdfs dfs -chown -R jovyan /data
```
For notebook 06 (Dask), also copy the CSV where Jupyter can see it:
```
mkdir -p ../notebooks/data && cp ../data/gtfs-data.csv ../notebooks/data/
```

### 3. Run the notebooks in order
Open Jupyter at http://localhost:8888 (token: `docker compose logs jupyter | grep token`).
Notebooks are mounted at `/home/jovyan/work`. Run `01` to `07` in order with
**Kernel → Restart Kernel and Run All Cells**. Notebook 01 writes the cleaned Parquet to
`hdfs://namenode:9000/data/clean/gtfs_clean`, which the others read.
HDFS web UI: http://localhost:9870

### 4. Dashboard (Dash)
From the project root, on the host:
```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python dashboard/app.py      # http://127.0.0.1:8050
```

### 5. D3.js visualisations
From the project root:
```
python3 -m http.server 8000
```
- Route efficiency bubble chart: http://localhost:8000/d3/
- Congestion network map: http://localhost:8000/d3/network.html

### 6. Check HDFS health and fault tolerance
```
docker compose exec namenode hdfs dfsadmin -report
docker compose exec namenode hdfs fsck /data
```
Spark writes with replication 2 (`spark.hadoop.dfs.replication` in notebooks 01 and 05). Parquet written before that setting can be fixed with:
```
docker compose exec namenode hdfs dfs -setrep -w 2 /data
```
Failover test (stops one datanode, waits until it is declared dead, reads the data, restarts it), from the project root:
```
bash docs/hdfs_failover.sh | tee docs/hdfs_failover.txt
```

### Stop the cluster
```
docker compose down        # keeps HDFS data
docker compose down -v     # also deletes HDFS volumes
```

## Key results
- Cleaning: 66,913 rows in; 32 self-loops, 449 rows with missing values and 1,789 infinite or implausible speeds removed; 64,643 remain
- Classifier (tuned RF, class-weighted, no SRI/speed leakage, split grouped by segment): accuracy 0.343, weighted F1 0.352, macro F1 0.326 vs majority baseline accuracy 0.368, macro F1 0.134. A random row split gives 0.408 accuracy, so segment leakage inflates scores
- Regression (RF, speed, grouped split): RMSE 15.76 km/h vs 16.12 baseline, R² 0.044
- Route effect on SRI (Kruskal-Wallis ε² = 0.087) is about 7x the time-window effect on speed (ε² ≈ 0.012)
- Post-hoc (each route vs the rest, Mann-Whitney, Holm-corrected): 41 of 169 routes significantly more congested, 43 less; route 111 has the largest effect (rank-biserial 0.43)
- Route 111: P(heavy congestion) = 41% [95% CrI 37–45%], the highest of all routes

## Notes
- The dataset has no stop coordinates, so the D3 network map is topological, not geographic.
