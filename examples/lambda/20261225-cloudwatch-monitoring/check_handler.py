"""Offline handler tests. Replace the AWS client before invoking the handler."""

import json
import os
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import Mock, patch

import pyarrow.parquet as pq

import lambda_function as app
from event_demo import event

SILVER = "pritamdalal-data-lake-silver"
SAMPLE = Path(__file__).with_name("example.csv").read_bytes()


class HandlerTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, SILVER_BUCKET=SILVER))
        self.client = self.enterContext(patch.object(app, "create_s3_client"))
        self.s3 = self.client.return_value
        self.s3.get_object.side_effect = lambda **kwargs: {"Body": BytesIO(SAMPLE)}
        self.logs = self.enterContext(redirect_stdout(StringIO()))

    def test_both_keys_and_overwrite(self):
        upload = deepcopy(event)
        sample = deepcopy(upload["Records"][0])
        sample["s3"]["object"]["key"] = "fred%2Fevent-test%2Fexample.csv"
        upload["Records"].extend([sample, sample])
        record = upload["Records"][0]
        record["eventTime"] = "2026-12-24T20:15:00Z"
        record["s3"]["object"].update(sequencer="A1", versionId="v1")
        app.lambda_handler(upload, Mock(aws_request_id="test-transform"))
        logs = [json.loads(line) for line in self.logs.getvalue().splitlines()]
        self.assertEqual(len(logs), 3)
        self.assertEqual(logs[0]["sequencer"], "A1")
        self.assertEqual(logs[0]["version_id"], "v1")
        self.assertEqual(logs[0]["event_time"], record["eventTime"])
        self.assertIsNone(logs[1]["version_id"])
        self.assertEqual(self.s3.put_object.call_count, 3)
        for i, name in enumerate(["DGS10", "example", "example"]):
            log = logs[i]
            self.assertEqual(log["event"], "transformation_completed")
            self.assertEqual(log["request_id"], "test-transform")
            self.assertEqual(log["is_sample"], name == "example")
            for field in ("s3_download_ms", "pandas_ms", "parquet_ms", "s3_upload_ms"):
                self.assertTrue(0 <= log[field] <= log["duration_ms"])
            key = f"fred/event-test/{name}"
            self.assertEqual(self.s3.get_object.call_args_list[i].kwargs,
                             {"Bucket": app.BRONZE, "Key": key + ".csv"})
            write = self.s3.put_object.call_args_list[i].kwargs
            self.assertEqual(write["Bucket"], SILVER)
            self.assertEqual(write["Key"], key + ".parquet")
            table = pq.ParquetFile(BytesIO(write["Body"])).read(use_threads=False)
            self.assertEqual(table["yield_percent"].to_pylist(), [4.25, 4.27, 4.31])
            self.assertEqual((logs[i]["rows_in"], logs[i]["rows_out"]), (4, 3))
            self.assertEqual(logs[i]["bytes_out"], len(write["Body"]))

    def test_skip_unexpected_inputs(self):
        app.lambda_handler({"Event": "s3:TestEvent"}, None)
        upload = deepcopy(event)
        record = upload["Records"][0]
        record["s3"]["bucket"]["name"] = SILVER
        app.lambda_handler(upload, None)
        record["s3"]["bucket"]["name"] = app.BRONZE
        for key in ["fred/event-test/DGS2.csv", "elsewhere/example.csv"]:
            record["s3"]["object"]["key"] = key
            app.lambda_handler(upload, None)
        self.client.assert_not_called()

    def test_configuration(self):
        for target in ["", app.BRONZE, "s3://" + SILVER]:
            os.environ["SILVER_BUCKET"] = target
            with self.assertRaises(ValueError):
                app.lambda_handler(event, None)
        self.client.assert_not_called()

    def test_layer_check(self):
        self.assertTrue(app.lambda_handler({"check_layers": True}, None)["parquet"]["verified"])
        self.client.assert_not_called()

    def test_failures_propagate(self):
        self.s3.get_object.side_effect = PermissionError()
        with self.assertRaises(PermissionError):
            app.lambda_handler(event, None)
        self.s3.get_object.side_effect = [{"Body": BytesIO(b"date,DGS10\n2026-12-22,bad\n")},
                                          {"Body": BytesIO(SAMPLE)}]
        with self.assertRaises(ValueError):
            app.lambda_handler(event, None)
        self.s3.put_object.assert_not_called()
        self.s3.put_object.side_effect = PermissionError()
        with self.assertRaises(PermissionError):
            app.lambda_handler(event, None)
        self.assertEqual(self.logs.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
