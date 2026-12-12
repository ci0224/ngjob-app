# NG Job API

GraphQL Yoga API for NG Job postings. It can read a JSON snapshot or DynamoDB.

## JSON snapshot mode

```bash
npm install
cp .env.example .env
# put a jobs.json snapshot at data/jobs.json
npm start
```

The GraphQL endpoint defaults to `http://127.0.0.1:8100/graphql`.

## DynamoDB mode

Unset `JOBS_DATA_FILE` (and remove `data/jobs.json`), then set:

```bash
JOBS_TABLE_NAME=job_postings
AWS_REGION=us-west-2
```

The table needs a string partition key named `id`.

## Queries

```graphql
query {
  listJobs {
    id
    company
    job_title
    job_country
    job_location
    job_family
    degree_required
    degree_preferred
    degree_fields
    min_years_required
    max_years_required
    min_years_preferred
    max_years_preferred
    skills_required
    skills_preferred
    url
    info_extract_date
    extracted
  }
}
```

```graphql
query {
  getJob(id: "company_123") {
    id
    job_title
    job_country
    min_years_required
  }
}
```
