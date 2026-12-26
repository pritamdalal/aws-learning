"""Extend the saved Console dashboard. Run without arguments for an offline preview."""

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

NAME = "data-lake"
REGION = "us-east-1"
FUNCTIONS = ["fred-download-test", "fred-download-layer-test", "fred-transform-layer-test"]


OLD_FILTER = 'filter event = "transformation_completed" and is_sample = false'
TRANSFORM_QUERY = """fields @timestamp, latest_observation, rows_in, rows_out, blank_yields, bytes_out, duration_ms
| filter ispresent(rows_out) and source like "DGS10.csv"
| sort @timestamp desc
| limit 10"""


def check_query():
    """Check the two known Dec 25 runs independently of the dashboard time picker."""
    def run(*args):
        command = ["aws", "logs", *args, "--region", REGION, "--output", "json", "--no-cli-pager"]
        return json.loads(subprocess.check_output(command, text=True))

    start = datetime(2026, 12, 25, 19, 40, tzinfo=timezone.utc)
    seconds = int(start.timestamp())
    query = run("start-query", "--log-group-name", f"/aws/lambda/{FUNCTIONS[2]}",
                "--start-time", str(seconds), "--end-time", str(seconds + 360),
                "--query-string", TRANSFORM_QUERY)
    for _ in range(30):
        result = run("get-query-results", "--query-id", query["queryId"])
        if result["status"] == "Complete":
            print("Dec 25 query rows:", len(result["results"]),
                  "events scanned:", result.get("statistics", {}).get("recordsScanned"))
            for row in result["results"]:
                print({item["field"]: item["value"] for item in row if item["field"] != "@ptr"})
            return
        if result["status"] not in ("Running", "Scheduled"):
            raise SystemExit("Query status: " + result["status"])
        time.sleep(1)
    raise SystemExit("Query still pending after 30 seconds.")


def graph(metric, statistic, title):
    return {
        "type": "metric",
        "properties": {
            "title": title,
            "region": REGION,
            "view": "timeSeries",
            "period": 3600,
            "stat": statistic,
            "metrics": [
                ["AWS/Lambda", metric, "FunctionName", name] for name in FUNCTIONS
            ],
        },
    }


def logs(title, functions, query):
    sources = " | ".join(f"SOURCE '/aws/lambda/{name}'" for name in functions)
    return {
        "type": "log",
        "properties": {
            "title": title,
            "region": REGION,
            "view": "table",
            "query": sources + "\n| " + query,
        },
    }


def matches(widget, desired):
    if widget.get("type") != desired["type"]:
        return False
    props = widget.get("properties", {})
    expected = desired["properties"]
    if props.get("region", REGION) != REGION:
        return False
    if desired["type"] == "log":
        return props.get("title") == expected["title"] or props.get("query") == expected["query"]

    series = set()
    previous = []
    for row in props.get("metrics", []):
        fields = [value for value in row if isinstance(value, str)]
        for index, value in enumerate(fields):
            if value == "." and index < len(previous):
                fields[index] = previous[index]
        if fields:
            previous = fields
            series.add(tuple(fields))
    return all(tuple(row) in series for row in expected["metrics"])


def extend(body):
    widgets = body.setdefault("widgets", [])
    desired = [
        graph("Invocations", "Sum", "FRED - Lambda Invocations"),
        graph("Duration", "Maximum", "Maximum handler duration (ms)"),
        graph("Errors", "Sum", "Lambda errors"),
        graph("Throttles", "Sum", "Lambda throttles"),
        logs("Recent DGS10 transformations", [FUNCTIONS[2]], TRANSFORM_QUERY),
        logs("Recent error records | experimental functions", FUNCTIONS[1:],
             'filter @message like /ERROR|Exception|Traceback|Task timed out|Status: (error|timeout)/\n'
             '| fields @timestamp, @log, @requestId, @message\n'
             '| sort @timestamp desc\n| limit 10'),
        # The filter emits a dimensionless snapshot count. Summing repeated
        # transformations would incorrectly count the same observations twice.
        {
            "type": "metric",
            "properties": {
                "title": "DGS10 silver rows (maximum per minute)",
                "region": REGION,
                "view": "timeSeries",
                "period": 60,
                "stat": "Maximum",
                "metrics": [["FredDataLake", "SilverRows"]],
                "legend": {"position": "bottom"},
            },
        },
    ]
    # Migrate only the previous lab query, retaining any custom edits.
    updated = False
    for widget in widgets:
        props = widget.get("properties", {})
        if widget.get("type") != "log" or props.get("region", REGION) != REGION:
            continue
        old = (f"SOURCE '/aws/lambda/{FUNCTIONS[2]}'" + " | " + OLD_FILTER
               + " | " + TRANSFORM_QUERY.splitlines()[0] + " | sort @timestamp desc | limit 10")
        if " ".join(props.get("query", "").split()) == old:
            props["query"] = logs("", [FUNCTIONS[2]], TRANSFORM_QUERY)["properties"]["query"]
            updated = True
    # Console exports may include text widgets and use "." for repeated
    # namespace, metric or dimension values. Match the series, not the title.
    missing = [item for item in desired if not any(matches(w, item) for w in widgets)]
    if not missing:
        return updated

    # Preserve existing positions. Place new rows below the lowest widget.
    # If positions were omitted, let CloudWatch auto-place the new widgets too.
    positioned = all("y" in w and "x" in w for w in widgets)
    y = max((w.get("y", 0) + w.get("height", 6) for w in widgets), default=0)
    x = 0
    for widget in missing:
        is_lambda = widget["type"] == "metric" and widget["properties"]["metrics"][0][0] == "AWS/Lambda"
        width = 12 if is_lambda else 24
        if x + width > 24:
            x, y = 0, y + 6
        widget.update(width=width, height=6)
        if positioned:
            widget.update(x=x, y=y)
        widgets.append(widget)
        x += width
    body.setdefault("start", "-P7D")
    body.setdefault("periodOverride", "inherit")
    return True


def aws(operation, *args):
    command = ["aws", "cloudwatch", operation, "--region", REGION,
               "--dashboard-name", NAME, "--output", "json", "--no-cli-pager", *args]
    return json.loads(subprocess.check_output(command, text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Back up and update the AWS dashboard")
    parser.add_argument("--check", action="store_true", help="Query the Dec 25 test window in AWS")
    args = parser.parse_args()
    if args.check:
        check_query()
        if not args.apply:
            return
    if not args.apply:
        preview = {"widgets": [graph("Invocations", "Sum", "FRED - Lambda Invocations")]}
        extend(preview)
        print(json.dumps(preview, indent=2))
        return

    original = aws("get-dashboard")["DashboardBody"]
    body = json.loads(original)
    before = len(body.get("widgets", []))
    print(f"Dashboard {NAME}: {before} saved widgets")
    if not extend(body):
        print("All lab widgets already present. No changes.")
        return

    if len(body["widgets"]) == before:
        print("Updating transformation query in place.")
    else:
        print("Adding widgets:", len(body["widgets"]) - before)
    folder = Path(__file__).resolve().parent / "build"
    folder.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = folder / f"{NAME}-{stamp}.json"
    backup.write_text(original, encoding="utf-8")
    print("Backup saved to", backup)
    result = aws("put-dashboard", "--dashboard-body", json.dumps(body))
    for message in result.get("DashboardValidationMessages", []):
        print("CloudWatch validation:", message)
    saved = json.loads(aws("get-dashboard")["DashboardBody"])
    print("Saved widget count:", len(saved["widgets"]))


if __name__ == "__main__":
    main()
