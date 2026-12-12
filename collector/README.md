# NG Job Collector

Finds new job postings on Greenhouse job boards, extracts structured fields with
OpenAI, and writes them to DynamoDB.

Pipeline:

```text
Google Custom Search → OpenAI extraction → DynamoDB
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`:

```bash
OPENAI_API_KEY=...
GOOGLE_CSE_API_KEY=...        # Google Custom Search API key
GOOGLE_CSE_ENGINE_ID=...      # Google Custom Search engine ID
AWS_REGION=us-west-2
JOBS_TABLE_NAME=job_postings
```

The DynamoDB table needs a string partition key named `id`.

## Run locally

```bash
# One title
python collector.py --job_title "software engineer" --num_results 10 --recent_days 1

# Every configured title
python run_all.py
```

## Deploy to AWS Lambda

```bash
LAMBDA_FUNCTION=ngjob-collector AWS_REGION=us-west-2 ./deploy.sh
```

The function uses `lambda_function.lambda_handler`. Set the same environment
variables on the Lambda function.

To create one recurring EventBridge Scheduler per title:

```bash
COLLECTOR_FUNCTION_ARN=arn:aws:lambda:...:function:ngjob-collector \
SCHEDULER_ROLE_ARN=arn:aws:iam::...:role/ngjob-scheduler \
python setup_schedules.py
```

The scheduler role only needs `lambda:InvokeFunction` on the collector function.

## Known limits

- Only Greenhouse job boards (`job-boards.greenhouse.io`), and only pages Google
  has indexed.
- Senior / staff / principal / lead titles are filtered out.
- Google Custom Search has a free quota of 100 queries/day.
- LLM extraction can leave fields empty; `min_years_required` is retried twice,
  then kept as `null`.
