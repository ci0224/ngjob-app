"""Create one recurring EventBridge Scheduler schedule per job title.

Environment variables:
  COLLECTOR_FUNCTION_ARN  ARN of the collector Lambda
  SCHEDULER_ROLE_ARN      IAM role that can invoke the collector
  SCHEDULE_TIMEZONE       defaults to UTC
  SCHEDULE_HOUR           first run hour, defaults to 14
  SCHEDULE_MINUTE         first run minute, defaults to 0
  SCHEDULE_STAGGER_MINUTES  defaults to 5
  SCHEDULE_NUM_RESULTS    defaults to 100
  SCHEDULE_RECENT_DAYS    defaults to 1
"""

import json
import os

import boto3

from config import JOB_TITLES


def main() -> None:
    function_arn = os.environ["COLLECTOR_FUNCTION_ARN"]
    role_arn = os.environ["SCHEDULER_ROLE_ARN"]
    timezone = os.environ.get("SCHEDULE_TIMEZONE", "UTC")
    start_hour = int(os.environ.get("SCHEDULE_HOUR", "14"))
    start_minute = int(os.environ.get("SCHEDULE_MINUTE", "0"))
    stagger_minutes = int(os.environ.get("SCHEDULE_STAGGER_MINUTES", "5"))
    num_results = int(os.environ.get("SCHEDULE_NUM_RESULTS", "100"))
    recent_days = int(os.environ.get("SCHEDULE_RECENT_DAYS", "1"))

    client = boto3.client("scheduler")

    for index, job_title in enumerate(JOB_TITLES):
        total_minutes = (
            start_hour * 60 + start_minute + index * stagger_minutes
        ) % (24 * 60)
        hour, minute = divmod(total_minutes, 60)
        schedule_name = "ngjob-" + job_title.replace(" ", "-")

        params = {
            "Name": schedule_name,
            "ScheduleExpression": f"cron({minute} {hour} * * ? *)",
            "ScheduleExpressionTimezone": timezone,
            "FlexibleTimeWindow": {"Mode": "OFF"},
            "State": "ENABLED",
            "Target": {
                "Arn": function_arn,
                "RoleArn": role_arn,
                "Input": json.dumps(
                    {
                        "job_title": job_title,
                        "num_results": num_results,
                        "recent_days": recent_days,
                    }
                ),
            },
        }

        try:
            client.create_schedule(**params)
            print(f"created {schedule_name}")
        except client.exceptions.ConflictException:
            client.update_schedule(**params)
            print(f"updated {schedule_name}")


if __name__ == "__main__":
    main()
