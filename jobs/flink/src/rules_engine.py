"""Rules engine for evaluating fraud detection rules."""
import re
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from datetime import datetime
import yaml


@dataclass
class RuleCondition:
    """Single rule condition."""
    field: str
    operator: str
    value: Any


@dataclass
class RuleAction:
    """Rule action."""
    type: str
    params: Dict[str, Any] = None

    def __post_init__(self):
        if self.params is None:
            self.params = {}


@dataclass
class Rule:
    """Fraud detection rule."""
    rule_id: str
    name: str
    version: int
    enabled: bool
    conditions: Union[Dict[str, Any], List[RuleCondition]]
    severity: str
    score: float
    actions: List[RuleAction]
    enrich_features: Optional[List[Dict[str, Any]]] = None

    @classmethod
    def from_yaml(cls, yaml_str: str) -> "Rule":
        """Parse rule from YAML string."""
        data = yaml.safe_load(yaml_str)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Rule":
        """Parse rule from dictionary."""
        rule_id = data.get("id") or data.get("rule_id")
        name = data.get("name", "")
        version = data.get("version", 1)
        enabled = data.get("enabled", True)

        # Parse conditions
        when_clause = data.get("when", {})
        conditions = when_clause

        # Parse then clause
        then_clause = data.get("then", {})
        severity = then_clause.get("severity", "medium")
        score = float(then_clause.get("score", 0.5))

        # Parse actions
        actions_data = then_clause.get("actions", [])
        actions = []
        for action_data in actions_data:
            if isinstance(action_data, dict):
                action_type = action_data.get("type")
                params = {k: v for k, v in action_data.items() if k != "type"}
            else:
                action_type = action_data
                params = {}
            actions.append(RuleAction(type=action_type, params=params))

        # Parse enrich features
        enrich = data.get("enrich", {})
        enrich_features = enrich.get("features", [])

        if not rule_id:
            raise ValueError("Rule must have an 'id' or 'rule_id' field")

        return cls(
            rule_id=rule_id,
            name=name,
            version=version,
            enabled=enabled,
            conditions=conditions,
            severity=severity,
            score=score,
            actions=actions,
            enrich_features=enrich_features if enrich_features else None,
        )


class RuleEvaluator:
    """Evaluates rules against transactions."""

    def __init__(self):
        self.rules: Dict[str, Rule] = {}

    def add_rule(self, rule: Rule):
        """Add or update a rule."""
        self.rules[rule.rule_id] = rule

    def remove_rule(self, rule_id: str):
        """Remove a rule."""
        if rule_id in self.rules:
            del self.rules[rule_id]

    def evaluate(
        self, transaction: Dict[str, Any], features: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Evaluate all rules against a transaction.
        Returns list of matched rules with their actions.
        """
        if features is None:
            features = {}

        matched_rules = []

        for rule_id, rule in self.rules.items():
            if not rule.enabled:
                continue

            if self._evaluate_conditions(rule.conditions, transaction, features):
                matched_rules.append({
                    "rule_id": rule.rule_id,
                    "name": rule.name,
                    "version": rule.version,
                    "severity": rule.severity,
                    "score": rule.score,
                    "actions": [action.__dict__ for action in rule.actions],
                })

        return matched_rules

    def _evaluate_conditions(
        self,
        conditions: Union[Dict[str, Any], List[RuleCondition]],
        transaction: Dict[str, Any],
        features: Dict[str, Any],
    ) -> bool:
        """Evaluate rule conditions."""
        if isinstance(conditions, dict):
            # Handle logical operators: all, any
            if "all" in conditions:
                return all(
                    self._evaluate_condition(cond, transaction, features)
                    for cond in conditions["all"]
                )
            elif "any" in conditions:
                return any(
                    self._evaluate_condition(cond, transaction, features)
                    for cond in conditions["any"]
                )
            else:
                # Single condition as dict
                return self._evaluate_condition(conditions, transaction, features)
        elif isinstance(conditions, list):
            # List of conditions (default to AND)
            return all(
                self._evaluate_condition(cond, transaction, features)
                for cond in conditions
            )
        else:
            return False

    def _evaluate_condition(
        self, condition: Dict[str, Any], transaction: Dict[str, Any], features: Dict[str, Any]
    ) -> bool:
        """Evaluate a single condition."""
        field = condition.get("field")
        operator = condition.get("op", "==")
        value = condition.get("value")

        # Get field value from transaction or features
        if field in features:
            field_value = features[field]
        elif field in transaction:
            field_value = transaction[field]
        else:
            return False

        # Evaluate based on operator
        try:
            if operator == "==":
                return field_value == value
            elif operator == "!=":
                return field_value != value
            elif operator == ">":
                return float(field_value) > float(value)
            elif operator == ">=":
                return float(field_value) >= float(value)
            elif operator == "<":
                return float(field_value) < float(value)
            elif operator == "<=":
                return float(field_value) <= float(value)
            elif operator == "in":
                return field_value in value
            elif operator == "not_in":
                return field_value not in value
            elif operator == "regex":
                pattern = re.compile(value)
                return bool(pattern.match(str(field_value)))
            else:
                return False
        except (ValueError, TypeError):
            return False


