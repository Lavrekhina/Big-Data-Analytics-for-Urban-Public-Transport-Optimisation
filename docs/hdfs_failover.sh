#!/usr/bin/env bash
# HDFS fault-tolerance test: replication factor 2 on 2 datanodes.
# Stops one datanode, waits until the namenode declares it dead, reads the data
# with only one datanode alive, then restarts it and checks the cluster heals.
#
# Run from the repository root with the cluster up:
#   bash docs/hdfs_failover.sh | tee docs/hdfs_failover.txt
set -uo pipefail

DC="docker compose -f docker/docker-compose.yml"
NN="$DC exec -T namenode"
RAW=/data/raw/gtfs-data.csv
CLEAN=/data/clean/gtfs_clean

live_dead() { $NN hdfs dfsadmin -report 2>/dev/null | grep -E "^(Live|Dead) datanodes"; }
count_dead() { $NN hdfs dfsadmin -report -dead 2>/dev/null | grep -c "^Name:"; }
count_live() { $NN hdfs dfsadmin -report -live 2>/dev/null | grep -c "^Name:"; }
health() { $NN hdfs fsck /data 2>/dev/null | grep -E "Under-replicated blocks|Missing blocks|Corrupt blocks|Average block replication|The filesystem under path"; }

echo "== HDFS failover test, $(date -u '+%Y-%m-%d %H:%M:%S UTC') =="

echo
echo "== 1. Before: both datanodes live =="
live_dead
echo "Block locations of the raw CSV:"
$NN hdfs fsck $RAW -files -blocks -locations 2>/dev/null | grep -E "replication=|Live_repl" | sed -E 's/BP-[^:]+://'
health

echo
echo "== 2. Stop one datanode =="
$DC stop datanode
echo "Waiting for the namenode to declare it dead (about 1 minute with the heartbeat settings in docker-compose.yml)..."
SECONDS=0
until [ "$(count_dead)" -ge 1 ]; do
  if [ $SECONDS -gt 900 ]; then echo "Timed out after 15 minutes"; break; fi
  sleep 10
done
echo "Declared dead after ${SECONDS}s"
live_dead

echo
echo "== 3. Read the data with one datanode down =="
echo "Raw CSV line count (expected 66914 = 66913 rows + 1 header):"
$NN bash -c "hdfs dfs -cat $RAW 2>/dev/null | wc -l"
echo "Cleaned Parquet: bytes read back vs size stored:"
$NN bash -c "hdfs dfs -cat $CLEAN/part-* 2>/dev/null | wc -c"
$NN hdfs dfs -du -s $CLEAN 2>/dev/null
echo "Filesystem check with one node down (blocks now under-replicated, none missing):"
health

echo
echo "== 4. Restart the datanode =="
$DC start datanode
SECONDS=0
until [ "$(count_live)" -ge 2 ]; do
  if [ $SECONDS -gt 300 ]; then echo "Timed out after 5 minutes"; break; fi
  sleep 5
done
echo "Back online after ${SECONDS}s"
live_dead
sleep 10
echo "Filesystem check after recovery:"
health
