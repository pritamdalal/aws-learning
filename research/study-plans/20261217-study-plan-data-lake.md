# AWS study plan 01 — From daily FRED rates to an options backtest

December 17, 2026 · [Project requirements](20261217-questions-01.md) · [Architecture answers](20261217-questions-02.md)

**First milestone by week 2** — With your laptop off, AWS retrieves one interest-rate series each day and saves the original response in S3. From your laptop, you can verify what ran and inspect the result.

Allow eight weeks at 5–10 hours per week. Spend the first hour reading, three building and one testing and recording results. Use extra time for the stretch exercises. If a check fails, carry it into the next session before expanding the dataset.

## Week 1 · Fetch one series from your laptop

Use your existing test bucket, CLI and notebook. Start with [DGS3MO](https://fred.stlouisfed.org/series/DGS3MO), a three-month Treasury yield, as a practice series. Choosing the rate curve for options pricing comes later.

- [ ] **1 hour** — With Nate, run `aws sts get-caller-identity` for each working profile. Confirm who owns each login, review MFA and keep root out of routine work. Review [AWS identity best practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html). Identify the test bucket's Region and confirm who receives budget alerts.
- [ ] **2 hours** — Obtain a FRED API key. In the shared uv environment, write a small Python client under `examples/lambda/` for [series observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html). Request 30 days of JSON. Read the key from the environment and keep request URLs containing it out of logs. Inspect missing values and distinguish the observation date from retrieval time.
- [ ] **1 hour** — Use Boto3 to save the original response under `practice/raw/fred/DGS3MO/fetch_date=YYYY-MM-DD/<unique-id>.json`. Record retrieval time in UTC and a content hash. Read the object back.
- [ ] **1 hour** — Run twice. Confirm both snapshots are readable, identical observations count once in your query and a missing quote never becomes zero.

**Stretch** — Use DuckDB to plot or tabulate the last ten available rates in your notebook. Compare them with the FRED page.

## Week 2 · Automate the daily fetch

Learn the distinction between the identity that schedules a run and the identity that executes it. Use the console to inspect both roles, the CLI to verify results and Python for the data logic.

- [ ] Package the tested client as a Lambda handler. Give its execution role access to the practice output prefix, its logs and one FRED secret in AWS Secrets Manager. Keep administrator credentials out of the function.
- [ ] Invoke manually, inspect CloudWatch Logs and compare the S3 output with week 1. Record duration, response size and latest observation date.
- [ ] Follow the [EventBridge Scheduler guide](https://docs.aws.amazon.com/lambda/latest/dg/with-eventbridge-scheduler.html) to invoke it daily. Start with an evening schedule in America/Chicago. Check publication timing before relying on it.
- [ ] **Pass** — Verify two unattended runs. A successful fetch with no new observation is a valid outcome. Confirm you can disable the schedule.

**Stretch** — Draw the request path from Scheduler to Lambda, FRED and S3. Label each permission and distinguish an HTTP error from an AWS access denial.

## Weeks 3–8 · Build out the lake

| Week | Study and build | Pass when |
|---|---|---|
| 3 · Recovery | Separate schedule delivery failures from function errors. Configure bounded retries, a CloudWatch alarm and an email notification. Add an explicit date argument for replays. | In a test run, simulate a temporary failure, then a persistent one. Verify recovery, notification and a replay without duplicate analysis rows. |
| 4 · Historical accuracy | Backfill a small period using [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html). Convert observations to Parquet with series, observation date, value, vintage dates and retrieval time. Practice DuckDB joins and window functions. | With a synthetic Monday value and Friday revision, Tuesday returns the original and the following week returns the revision. Both remain queryable. |
| 5 · Local analysis | Publish validated Parquet under `practice/analysis/`. Use [AWS CLI sync](https://docs.aws.amazon.com/cli/latest/reference/s3/sync.html) manually for this prefix alone. Start with a dry run and a dedicated local directory. | A second unchanged sync transfers nothing. Change one file and verify local DuckDB and Polars agree on counts and dates after refreshing. |
| 6 · Options layout | Take one expiry cycle for a few tickers. Store full chains in raw. Select eligible contracts on entry, then join by stable contract identifier through expiration. Compare monthly files with monthly files grouped by underlying. | A contract that moves in the money stays in the history. Compare identical query results, file counts, bytes read and elapsed time for one ticker and a cross-sectional scan. |
| 7 · Dependencies | Stage each dataset separately. Publish a dated list of validated files and input versions only after checks pass. Have readers use the latest successful list per dataset. | Withhold dividends. Rates and raw chains advance while dependent options analysis stays at its previous complete release. Restore dividends and replay the blocked date. |
| 8 · Scale and cost | Time downloads and transformations separately. Measure requests, file sizes and changed bytes per sync. Estimate storage, compute, logs, secrets, requests and outbound transfer against the $50–100 monthly budget. | Document a compute choice, monthly estimate and recovery steps. Rebuild one analysis partition from raw and reconcile it with the original. |

## Decisions to make from evidence

- **Point-in-time coverage.** FRED defaults to today's information. Check vintage coverage back to 2015 for each series. Date-level vintages alone cannot establish availability before a particular market close. Record unknown availability explicitly and test a conservative lag before using such data.
- **Compute.** [AWS limits a Lambda invocation to 15 minutes](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html). For a 30–60 minute workload, test splitting by independent date or ticker batches with Step Functions. Compare a scheduled ECS Fargate task if one indivisible step runs too long. Defer Docker until that comparison is useful.
- **Scale.** Model the initial 200 GB raw load, growth toward 750 GB, and a 100–200 GB local analysis copy. Price the initial download separately from monthly changes using [S3 pricing](https://aws.amazon.com/s3/pricing/). Include retained revisions and measure how much one correction rewrites. Confirm vendor storage rights before uploading full chains.
- **Repeatability.** After week 8, compare maintaining the small deployment by hand with defining it in CDK or Terraform. Recreate the practice pipeline in a separate prefix before adopting an approach. Leave EC2 analytics for when laptop benchmarks justify it.

## Session log

After each session, append the date, what you tested, evidence that it worked, resources left running and the next step. Never record keys or credentials.
