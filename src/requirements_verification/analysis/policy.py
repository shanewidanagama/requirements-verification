from __future__ import annotations

import json
import re
from importlib import resources
from typing import Any

from requirements_verification.models import Finding, Requirement


def load_policy_pack(name: str = "canada_bank") -> dict[str, Any]:
    package = "requirements_verification.policies"
    filename = f"{name}.json"
    with resources.files(package).joinpath(filename).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def evaluate_policy(requirements: list[Requirement], pack_name: str = "canada_bank") -> dict[str, Any]:
    pack = load_policy_pack(pack_name)
    controls = pack.get("controls", [])
    requirement_findings: dict[str, list[dict[str, object]]] = {requirement.id: [] for requirement in requirements}
    pack_findings: list[dict[str, object]] = []

    for control in controls:
        matching = [requirement for requirement in requirements if _matches_control(requirement, control)]
        if control.get("mandatory") and not matching:
            pack_findings.append(
                _finding_to_dict(
                    Finding(
                        "CONTROL_NOT_MAPPED",
                        f"No requirement maps to mandatory control {control['id']}: {control['name']}.",
                        control.get("severity", "medium"),
                        control_id=control["id"],
                    )
                )
            )
            continue
        for requirement in matching:
            missing_terms = _missing_evidence_terms(requirement, control)
            if missing_terms:
                requirement_findings[requirement.id].append(
                    _finding_to_dict(
                        Finding(
                            "CONTROL_EVIDENCE_WEAK",
                            f"Requirement maps to {control['id']} but lacks expected evidence terms.",
                            control.get("severity", "medium"),
                            requirement.id,
                            control["id"],
                            evidence=missing_terms,
                        )
                    )
                )

    return {
        "pack": pack["id"],
        "version": pack["version"],
        "jurisdiction": pack["jurisdiction"],
        "requirement_findings": requirement_findings,
        "policy_findings": pack_findings,
    }


def _matches_control(requirement: Requirement, control: dict[str, Any]) -> bool:
    text = requirement.text.lower()
    domains = " ".join(str(value).lower() for value in requirement.metadata.get("regulatory_domain", []))
    haystack = f"{text} {domains}"
    return any(re.search(rf"\b{re.escape(keyword.lower())}\b", haystack) for keyword in control.get("keywords", []))


def _missing_evidence_terms(requirement: Requirement, control: dict[str, Any]) -> list[str]:
    text = requirement.text.lower()
    groups = control.get("evidence_term_groups", [])
    missing = []
    for group in groups:
        if not any(re.search(rf"\b{re.escape(term.lower())}\b", text) for term in group):
            missing.append(" or ".join(group))
    return missing


def _finding_to_dict(finding: Finding) -> dict[str, object]:
    return {
        "code": finding.code,
        "message": finding.message,
        "severity": finding.severity,
        "requirement_id": finding.requirement_id,
        "control_id": finding.control_id,
        "evidence": finding.evidence,
    }

