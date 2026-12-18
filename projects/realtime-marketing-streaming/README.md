# Real-Time Marketing Event Streaming (Demo)

Synthetic streaming project that models click, impression, signup, and conversion events.

## Stack
- Apache Kafka
- Apache Spark Structured Streaming
- Python
- Docker
- Parquet

## Architecture
Synthetic event producer -> Kafka topic -> Spark Structured Streaming -> validation/deduplication -> partitioned Parquet output.

The project demonstrates event-time processing, schema handling, watermarking, deduplication, and streaming transformations. All data is synthetic and contains no company information.

## Streaming ETL with Kafka, Spark and Avro

[usage_stream.py](usage_stream.py) processes synthetic service usage in two independent Spark jobs.

| Stage | Input | Processing | Output |
| --- | --- | --- | --- |
| encode | usage-input (JSON) | Expand sample arrays, reject blank service names and invalid or negative samples | usage-avro (binary Avro) |
| aggregate | usage-avro | Decode with the shared schema and maintain totals by service | usage-metrics (JSON) |

### Run locally

Use a local Kafka broker on localhost:9092, Kafka CLI tools on PATH, and Spark 4.3.0 with Scala 2.13. Run from this folder. Use fresh demo topics for the expected totals.

```bash
for topic in usage-input usage-avro usage-metrics; do
  kafka-topics.sh --bootstrap-server localhost:9092 --create --topic "$topic" --partitions 3 --replication-factor 1
done
```

Start each command in its own terminal. Match both connector versions to your Spark and Scala installation.

```bash
spark-submit --master 'local[2]' --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.3.0,org.apache.spark:spark-avro_2.13:4.3.0 usage_stream.py encode
```
```bash
spark-submit --master 'local[2]' --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.3.0,org.apache.spark:spark-avro_2.13:4.3.0 usage_stream.py aggregate
```

Send a synthetic batch and inspect the result in a third terminal.

```bash
echo '{"service":"search","samples":[4,6,-1,2]}' | kafka-console-producer.sh --bootstrap-server localhost:9092 --topic usage-input
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic usage-metrics --from-beginning --property print.key=true
```

Expected latest value for key `search` is `{"total_units":12,"sample_count":3}`. The negative sample is excluded. Each output replaces the previous cumulative snapshot for that key. Stop with Ctrl+C.

Both jobs resume from separate local directories under `.usage-checkpoints`. Preserve them between runs and keep them out of version control. Kafka writes are at least once. Replaying input or retrying writes can duplicate samples. The demo assumes a bounded set of service names.
