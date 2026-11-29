# Big-Data-Analytics-for-Urban-Public-Transport-Optimisation
Analysing Congestion, Service Reliability, Route Efficiency and Temporal Transport Patterns

## How to run

### Requirements
- Docker Desktop (with Docker Compose v2)
- `gtfs-data.csv` in the `data/` folder (not committed; see `.gitignore`)

### Start the cluster
cd docker
docker compose up -d
docker ps   # namenode, datanode, datanode2, jupyter should be running


### Load the data into HDFS
docker compose cp ../data/gtfs-data.csv namenode:/tmp/
docker compose exec namenode hdfs dfs -mkdir -p /data/raw
docker compose exec namenode hdfs dfs -put -f /tmp/gtfs-data.csv /data/raw/
docker compose exec namenode hdfs dfs -ls /data/raw


### Open Jupyter and the HDFS UI
- Jupyter: http://localhost:8888 (token: `docker compose logs jupyter | grep token`)
- HDFS web UI: http://localhost:9870
- Notebooks are in `notebooks/`, mounted at `/home/jovyan/work`

### Stop the cluster
docker compose down        # keeps HDFS data
docker compose down -v     # also deletes HDFS volumes
