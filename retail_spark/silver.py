"""Incrementally retain accepted Bronze revisions in Delta; current views are derived."""
import json
from pathlib import Path
from delta.tables import DeltaTable
from pyspark.sql import functions as F, Window, types as T

TYPES = {"string": T.StringType(), "integer": T.LongType(), "decimal": T.DecimalType(28,8),
         "date": T.DateType(), "timestamp": T.TimestampType(), "boolean": T.BooleanType()}

def path_for(root, name):
    return str(Path(root) / name)

def load_contracts(root):
    root = Path(root)
    specs = json.loads((root / "retail-v1.json").read_text())["sources"]
    evolved = json.loads((root / "products-v2.json").read_text())["sources"]["products"]
    specs["products"] = evolved
    return specs

def bronze_rows(spark, batch, name, spec):
    # Explicit envelope schema avoids unstable inference for empty and all-null files.
    envelope = T.StructType([
        T.StructField("record", T.MapType(T.StringType(), T.StringType())),
        T.StructField("batch_id", T.StringType()), T.StructField("source", T.StringType()),
        T.StructField("file", T.StringType()), T.StructField("version", T.IntegerType()),
        T.StructField("row_number", T.LongType())])
    paths = sorted(str(p) for p in (Path(batch) / "accepted").glob("*.jsonl"))
    raw = spark.read.schema(envelope).json(paths).where(F.col("source") == name)
    typed = raw.select(*[
        F.when(F.trim(F.col("record")[c["name"]]) != "", F.col("record")[c["name"]])
        .cast(TYPES[c["type"]]).alias(c["name"]) for c in spec["columns"]],
        *[F.col(c) for c in ("batch_id","file","version","row_number")],
        *([F.to_date(F.substring(F.col("record")["refunded_at"],1,10)).alias("refund_date")] if name=="refunds" else []))
    required = [c["name"] for c in spec["columns"] if not c["nullable"] and c["name"]!="brand"]
    bad = F.lit(False)
    for c in required: bad = bad | F.col(c).isNull()
    if typed.where(bad).limit(1).count():
        raise ValueError(f"Typed required fields failed: {name}")
    payload = [c["name"] for c in spec["columns"]] + (["refund_date"] if name=="refunds" else [])
    return (typed.withColumn("revision_id", F.sha2(F.to_json(F.struct(*[F.col(c) for c in payload]),
           {"ignoreNullFields":"false"}),256)).dropDuplicates(["revision_id"]))

def ingest_batch(spark, batch, silver_root, contracts="contracts"):
    for name,spec in load_contracts(contracts).items():
        incoming = bronze_rows(spark,batch,name,spec)
        path = path_for(silver_root,name)
        if DeltaTable.isDeltaTable(spark,path):
            (DeltaTable.forPath(spark,path).alias("t").merge(incoming.alias("s"),
                 "t.revision_id = s.revision_id").whenNotMatchedInsertAll().execute())
        else:
            incoming.write.format("delta").mode("errorifexists").save(path)

def current(spark, silver_root, name, spec):
    data = spark.read.format("delta").load(path_for(silver_root,name))
    keys=spec["primary_key"]
    ordering=[F.col(c).desc_nulls_last() for c in ("updated_at","arrived_at") if c in data.columns]
    if not ordering:
        # Reject conflicting versions for immutable sources rather than selecting arbitrary winners.
        if data.groupBy(*keys).count().where("count > 1").limit(1).count():
            raise ValueError(f"Ambiguous immutable key in {name}")
        return data
    # Same effective time and arrival with different payload is ambiguous.
    if data.groupBy(*keys,"updated_at","arrived_at").count().where("count > 1").limit(1).count():
        raise ValueError(f"Ambiguous revision ordering in {name}")
    w=Window.partitionBy(*keys).orderBy(*ordering,F.col("revision_id"))
    return data.withColumn("_rank",F.row_number().over(w)).where("_rank=1").drop("_rank")

def views(spark, silver_root, contracts="contracts"):
    specs=load_contracts(contracts)
    for name,spec in specs.items():
        current(spark,silver_root,name,spec).createOrReplaceTempView(name)
    for name in ("customers","products"):
        spark.read.format("delta").load(path_for(silver_root,name)).createOrReplaceTempView(name+"_history")
    # FK violations remain visible in an exception view; Gold rejects unresolved joins.
    for name,spec in specs.items():
        for c in spec["columns"]:
            ref=c.get("references")
            if ref:
                src=spark.table(name)
                target=spark.table(ref["source"]).select(F.col(ref["column"]).alias("_ref")).distinct()
                (src.where(F.col(c["name"]).isNotNull()).join(target,src[c["name"]]==target["_ref"],"left_anti")
                    .createOrReplaceTempView("dq_"+name+"_"+c["name"]))
    return specs
