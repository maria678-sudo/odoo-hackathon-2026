import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
import models


# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------
def get_config(db: Session) -> models.ESGConfig:
    cfg = db.query(models.ESGConfig).first()
    if not cfg:
        cfg = models.ESGConfig()
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


# ------------------------------------------------------------------
# Notifications
# ------------------------------------------------------------------
def notify(db: Session, ntype: str, message: str, employee_id: int | None = None):
    cfg = get_config(db)
    enabled_map = {
        "compliance_issue": cfg.notify_compliance_issue,
        "approval": cfg.notify_approval_decisions,
        "policy_reminder": cfg.notify_policy_reminders,
        "badge_unlock": cfg.notify_badge_unlocks,
    }
    if not enabled_map.get(ntype, True):
        return None
    n = models.Notification(employee_id=employee_id, type=ntype, message=message)
    db.add(n)
    db.commit()
    db.refresh(n)
    return n


# ------------------------------------------------------------------
# Emission calculation
# ------------------------------------------------------------------
def calculate_emission(db: Session, quantity: float, emission_factor_id: int) -> float:
    ef = db.query(models.EmissionFactor).filter(models.EmissionFactor.id == emission_factor_id).first()
    if not ef:
        return 0.0
    return round(quantity * ef.co2_factor, 3)


# ------------------------------------------------------------------
# Badge auto-award
# ------------------------------------------------------------------
def check_and_award_badges(db: Session, employee_id: int):
    cfg = get_config(db)
    if not cfg.badge_auto_award:
        return []

    emp = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not emp:
        return []

    completed_challenges = (
        db.query(models.ChallengeParticipation)
        .filter(
            models.ChallengeParticipation.employee_id == employee_id,
            models.ChallengeParticipation.approval_status == "Approved",
        )
        .count()
    )
    csr_participations = (
        db.query(models.EmployeeParticipation)
        .filter(
            models.EmployeeParticipation.employee_id == employee_id,
            models.EmployeeParticipation.approval_status == "Approved",
        )
        .count()
    )

    metric_values = {
        "xp": emp.xp,
        "completed_challenges": completed_challenges,
        "csr_participations": csr_participations,
        "points": emp.points,
    }

    already_awarded_ids = {
        b.badge_id
        for b in db.query(models.EmployeeBadge).filter(models.EmployeeBadge.employee_id == employee_id).all()
    }

    newly_awarded = []
    badges = db.query(models.Badge).filter(models.Badge.status == "Active").all()
    for badge in badges:
        if badge.id in already_awarded_ids:
            continue
        value = metric_values.get(badge.unlock_metric, 0)
        if value >= badge.unlock_threshold:
            eb = models.EmployeeBadge(employee_id=employee_id, badge_id=badge.id)
            db.add(eb)
            db.commit()
            newly_awarded.append(badge)
            notify(
                db,
                "badge_unlock",
                f"{emp.name} unlocked the '{badge.name}' badge!",
                employee_id=employee_id,
            )
    return newly_awarded


# ------------------------------------------------------------------
# Compliance issue overdue flagging
# ------------------------------------------------------------------
def refresh_overdue_compliance_issues(db: Session):
    today = datetime.date.today()
    open_issues = db.query(models.ComplianceIssue).filter(
        models.ComplianceIssue.status.in_(["Open", "Overdue"])
    ).all()
    flagged = []
    for issue in open_issues:
        if issue.due_date and issue.due_date < today and issue.status != "Overdue":
            issue.status = "Overdue"
            db.add(issue)
            db.commit()
            flagged.append(issue)
            notify(
                db,
                "compliance_issue",
                f"Compliance issue #{issue.id} is overdue (was due {issue.due_date}).",
            )
    return flagged


# ------------------------------------------------------------------
# ESG Scoring
# ------------------------------------------------------------------
def compute_environmental_score(db: Session, department_id: int) -> float:
    """
    Lower carbon emissions relative to goal => higher score (0-100).
    If a goal exists for the department, score = 100 * (1 - actual/target), clamped.
    If no goal, use an inverse scale based on total emissions vs org average.
    """
    total_co2 = (
        db.query(func.coalesce(func.sum(models.CarbonTransaction.co2_amount), 0.0))
        .filter(models.CarbonTransaction.department_id == department_id)
        .scalar()
    )

    goal = (
        db.query(models.EnvironmentalGoal)
        .filter(models.EnvironmentalGoal.department_id == department_id)
        .order_by(models.EnvironmentalGoal.id.desc())
        .first()
    )

    if goal and goal.target_value:
        ratio = total_co2 / goal.target_value if goal.target_value else 0
        score = max(0.0, min(100.0, 100.0 * (1 - ratio)))
        goal.current_value = total_co2
        db.add(goal)
        db.commit()
        return round(score, 2)

    # Fallback: compare against org-wide average emissions per department
    dept_totals = (
        db.query(
            models.CarbonTransaction.department_id,
            func.sum(models.CarbonTransaction.co2_amount).label("total"),
        )
        .group_by(models.CarbonTransaction.department_id)
        .all()
    )
    if not dept_totals:
        return 100.0
    avg = sum(t.total for t in dept_totals) / len(dept_totals)
    if avg == 0:
        return 100.0
    score = max(0.0, min(100.0, 100.0 * (1 - (total_co2 / (2 * avg)))))
    return round(score, 2)


def compute_social_score(db: Session, department_id: int) -> float:
    """
    Based on employee CSR participation rate and challenge completion within the department.
    """
    emp_ids = [
        e.id for e in db.query(models.Employee.id).filter(models.Employee.department_id == department_id).all()
    ]
    if not emp_ids:
        return 0.0

    total_employees = len(emp_ids)

    participating = (
        db.query(models.EmployeeParticipation.employee_id)
        .filter(
            models.EmployeeParticipation.employee_id.in_(emp_ids),
            models.EmployeeParticipation.approval_status == "Approved",
        )
        .distinct()
        .count()
    )
    challenge_participating = (
        db.query(models.ChallengeParticipation.employee_id)
        .filter(
            models.ChallengeParticipation.employee_id.in_(emp_ids),
            models.ChallengeParticipation.approval_status == "Approved",
        )
        .distinct()
        .count()
    )

    csr_rate = participating / total_employees
    challenge_rate = challenge_participating / total_employees
    score = 100.0 * (0.6 * csr_rate + 0.4 * challenge_rate)
    return round(min(100.0, score), 2)


def compute_governance_score(db: Session, department_id: int) -> float:
    """
    Based on policy acknowledgement completion rate and inverse of open/overdue compliance issues.
    """
    emp_ids = [
        e.id for e in db.query(models.Employee.id).filter(models.Employee.department_id == department_id).all()
    ]
    total_employees = len(emp_ids) or 1

    ack_total = (
        db.query(models.PolicyAcknowledgement)
        .filter(models.PolicyAcknowledgement.employee_id.in_(emp_ids))
        .count()
    )
    ack_done = (
        db.query(models.PolicyAcknowledgement)
        .filter(
            models.PolicyAcknowledgement.employee_id.in_(emp_ids),
            models.PolicyAcknowledgement.status == "Acknowledged",
        )
        .count()
    )
    ack_rate = (ack_done / ack_total) if ack_total else 1.0

    audits = db.query(models.Audit).filter(models.Audit.department_id == department_id).all()
    audit_ids = [a.id for a in audits]
    open_issues = 0
    total_issues = 0
    if audit_ids:
        total_issues = (
            db.query(models.ComplianceIssue)
            .filter(models.ComplianceIssue.audit_id.in_(audit_ids))
            .count()
        )
        open_issues = (
            db.query(models.ComplianceIssue)
            .filter(
                models.ComplianceIssue.audit_id.in_(audit_ids),
                models.ComplianceIssue.status.in_(["Open", "Overdue"]),
            )
            .count()
        )
    issue_penalty_rate = (open_issues / total_issues) if total_issues else 0.0

    score = 100.0 * (0.6 * ack_rate + 0.4 * (1 - issue_penalty_rate))
    return round(max(0.0, min(100.0, score)), 2)


def recompute_department_scores(db: Session, period: str | None = None):
    period = period or datetime.date.today().strftime("%Y-%m")
    cfg = get_config(db)
    ew, sw, gw = cfg.env_weight / 100, cfg.social_weight / 100, cfg.governance_weight / 100

    departments = db.query(models.Department).all()
    results = []
    for dept in departments:
        e = compute_environmental_score(db, dept.id)
        s = compute_social_score(db, dept.id)
        g = compute_governance_score(db, dept.id)
        total = round(e * ew + s * sw + g * gw, 2)

        existing = (
            db.query(models.DepartmentScore)
            .filter(models.DepartmentScore.department_id == dept.id, models.DepartmentScore.period == period)
            .first()
        )
        if existing:
            existing.environmental_score = e
            existing.social_score = s
            existing.governance_score = g
            existing.total_score = total
            db.add(existing)
            db.commit()
            db.refresh(existing)
            results.append(existing)
        else:
            rec = models.DepartmentScore(
                department_id=dept.id,
                period=period,
                environmental_score=e,
                social_score=s,
                governance_score=g,
                total_score=total,
            )
            db.add(rec)
            db.commit()
            db.refresh(rec)
            results.append(rec)
    return results


def overall_esg_score(db: Session, period: str | None = None) -> float:
    period = period or datetime.date.today().strftime("%Y-%m")
    scores = db.query(models.DepartmentScore).filter(models.DepartmentScore.period == period).all()
    if not scores:
        return 0.0
    return round(sum(s.total_score for s in scores) / len(scores), 2)
