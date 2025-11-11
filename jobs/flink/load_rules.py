"""
Load rules from YAML files into the database.

This script loads rule definitions from YAML files and inserts them into the database.
"""
import os
import yaml
import psycopg2
import json
import argparse
from pathlib import Path


def load_rule_from_file(file_path: str) -> dict:
    """Load rule from YAML file."""
    with open(file_path, "r") as f:
        rule_data = yaml.safe_load(f)
    return rule_data


def insert_rule(conn, rule_data: dict, activate: bool = False, logger=None):
    """Insert rule into database."""
    if logger is None:
        import logging
        logger = logging.getLogger(__name__)

    cursor = conn.cursor()

    rule_id = rule_data["id"]
    version = rule_data.get("version", 1)
    name = rule_data["name"]
    dsl = {
        "when": rule_data.get("when", {}),
        "then": rule_data.get("then", {}),
        "enrich": rule_data.get("enrich", {}),
    }
    enabled = rule_data.get("enabled", True)

    try:
        # Insert or update rule
        if activate:
            cursor.execute(
                """
                INSERT INTO rules (rule_id, version, name, dsl, enabled, activated_at)
                VALUES (%s, %s, %s, %s, %s, NOW())
                ON CONFLICT (rule_id, version) DO UPDATE
                SET name = EXCLUDED.name,
                    dsl = EXCLUDED.dsl,
                    enabled = EXCLUDED.enabled,
                    activated_at = NOW()
                RETURNING rule_id, version
                """,
                (rule_id, version, name, json.dumps(dsl), enabled),
            )
        else:
            cursor.execute(
                """
                INSERT INTO rules (rule_id, version, name, dsl, enabled, activated_at)
                VALUES (%s, %s, %s, %s, %s, NULL)
                ON CONFLICT (rule_id, version) DO UPDATE
                SET name = EXCLUDED.name,
                    dsl = EXCLUDED.dsl,
                    enabled = EXCLUDED.enabled
                RETURNING rule_id, version
                """,
                (rule_id, version, name, json.dumps(dsl), enabled),
            )

        result = cursor.fetchone()
        conn.commit()

        if activate:
            logger.info(f"Activated rule: {rule_id} v{version}")
        else:
            logger.info(f"Loaded rule: {rule_id} v{version}")

        return result

    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()


def main():
    """Main function."""
    import logging

    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    parser = argparse.ArgumentParser(description="Load rules from YAML files")
    parser.add_argument("rules_dir", help="Directory containing rule YAML files")
    parser.add_argument("--activate", action="store_true", help="Activate loaded rules")
    parser.add_argument(
        "--db-url",
        default=os.getenv(
            "DATABASE_URL",
            "postgresql://fraud_user:fraud_pass@localhost:5432/fraud_db",
        ),
        help="Database connection URL",
    )

    args = parser.parse_args()

    # Connect to database
    conn = psycopg2.connect(args.db_url)

    try:
        # Load rules from directory
        rules_dir = Path(args.rules_dir)
        rule_files = list(rules_dir.glob("*.yaml")) + list(rules_dir.glob("*.yml"))

        if not rule_files:
            print(f"No YAML files found in {rules_dir}")
            return

        for rule_file in rule_files:
            try:
                rule_data = load_rule_from_file(str(rule_file))
                insert_rule(conn, rule_data, activate=args.activate, logger=logger)
                print(f"Loaded rule from {rule_file}")
            except Exception as e:
                print(f"Error loading rule from {rule_file}: {e}")

    finally:
        conn.close()


if __name__ == "__main__":
    main()

