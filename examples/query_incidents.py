"""Read a few incident records from your ServiceNow instance."""
from src.servicenow_client import ServiceNowClient


def main() -> None:
    client = ServiceNowClient.from_environment()
    client.check_connection()
    print("Connected to ServiceNow successfully.")

    incidents = client.get_records(
        table="incident",
        fields=("number", "short_description", "state", "priority"),
        limit=5,
    )
    for incident in incidents:
        print(
            f"{incident.get('number', 'N/A')}: "
            f"{incident.get('short_description', '(no description)')} "
            f"[state={incident.get('state', 'N/A')}, "
            f"priority={incident.get('priority', 'N/A')}]"
        )


if __name__ == "__main__":
    main()
