"""Two-stage Kafka pipeline for synthetic service usage events."""
import argparse
import os
from pathlib import Path

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.avro.functions import from_avro, to_avro

BROKER = os.getenv("KAFKA_BROKERS", "localhost:9092")
INPUT = "service STRING, samples ARRAY<LONG>"
AVRO = """{"type":"record","name":"Usage","fields":[
    {"name":"service","type":["string","null"]},
    {"name":"units","type":["long","null"]}
]}"""


def encode(stream):
    batches = stream.select(F.from_json(F.col("value").cast("string"), INPUT).alias("batch"))
    rows = batches.select(F.trim("batch.service").alias("service"),
                          F.explode("batch.samples").alias("units"))
    return rows.where((F.length("service") > 0) & (F.col("units") >= 0)).select(
        F.col("service").alias("key"),
        to_avro(F.struct("service", "units"), AVRO).alias("value"),
    )


def aggregate(stream):
    decoded = stream.select(from_avro("value", AVRO).alias("event")).select("event.*")
    totals = decoded.groupBy("service").agg(
        F.sum("units").alias("total_units"), F.count("*").alias("sample_count")
    )
    return totals.select(F.col("service").alias("key"),
                         F.to_json(F.struct("total_units", "sample_count")).alias("value"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["encode", "aggregate"])
    args = parser.parse_args()
    source, target, transform, mode = {
        "encode": ("usage-input", "usage-avro", encode, "append"),
        "aggregate": ("usage-avro", "usage-metrics", aggregate, "update"),
    }[args.stage]
    spark = SparkSession.builder.appName("usage-" + args.stage).getOrCreate()
    checkpoint = Path(".usage-checkpoints", args.stage).resolve().as_uri()
    try:
        stream = (spark.readStream.format("kafka")
                  .option("kafka.bootstrap.servers", BROKER)
                  .option("subscribe", source).option("startingOffsets", "earliest").load())
        query = (transform(stream).writeStream.format("kafka")
                 .option("kafka.bootstrap.servers", BROKER).option("topic", target)
                 .option("checkpointLocation", checkpoint).outputMode(mode).start())
        query.awaitTermination()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
