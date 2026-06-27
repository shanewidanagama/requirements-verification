# REQ-001
def submit_etransfer(payment, customer, risk_score, auth_service, audit_log):
    if risk_score == "high":
        auth_service.require_mfa(customer.id, reason="high payment fraud risk")
    audit_log.record(
        "authentication_decision",
        customer_id=customer.id,
        payment_id=payment.id,
        correlation_id=payment.correlation_id,
    )
    return payment.submit()


# REQ-002
def acknowledge_complaint(case, agent, clock):
    case.history.append(
        {
            "event": "complaint acknowledgement",
            "timestamp": clock.now(),
            "agent_id": agent.id,
        }
    )
    case.history.append({"event": "escalation resolution retained", "agent_id": agent.id})
    return case


# REQ-003
def store_onboarding_profile(profile, consent, retention_policy, logger):
    if not consent.purpose:
        raise ValueError("consent purpose is required before storing customer personal information")
    logger.info("customer profile stored", customer_id="[masked]", retention=retention_policy.delete_after_days)
    profile.retention_delete_after_days = retention_policy.delete_after_days
    return profile


# REQ-004
def run_payments_failover_test(runbook, monitor):
    result = runbook.failover(target_region="secondary", rto_minutes=60, rpo_minutes=5)
    monitor.record("recovery failover test", rto=result.rto_minutes, rpo=result.rpo_minutes)
    if not result.passed:
        monitor.alert("support staff", "recovery monitoring failure")
    return result
