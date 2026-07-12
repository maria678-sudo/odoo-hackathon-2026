import datetime
import io
import csv
from typing import Optional, List

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

import models
import schemas
import business_logic as bl
from database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(title="EcoSphere ESG Management Platform", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def generic_list(db, model):
    return db.query(model).all()


def get_or_404(db, model, obj_id, name="Record"):
    obj = db.query(model).filter(model.id == obj_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail=f"{name} {obj_id} not found")
    return obj


# =========================================================================
# SETTINGS & ADMINISTRATION
# =========================================================================

@app.get("/api/config", response_model=schemas.ESGConfigOut, tags=["Settings"])
def read_config(db: Session = Depends(get_db)):
    return bl.get_config(db)


@app.put("/api/config", response_model=schemas.ESGConfigOut, tags=["Settings"])
def update_config(payload: schemas.ESGConfigBase, db: Session = Depends(get_db)):
    cfg = bl.get_config(db)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(cfg, k, v)
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return cfg


@app.get("/api/departments", response_model=List[schemas.DepartmentOut], tags=["Departments"])
def list_departments(db: Session = Depends(get_db)):
    return generic_list(db, models.Department)


@app.post("/api/departments", response_model=schemas.DepartmentOut, tags=["Departments"])
def create_department(payload: schemas.DepartmentCreate, db: Session = Depends(get_db)):
    obj = models.Department(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.put("/api/departments/{dept_id}", response_model=schemas.DepartmentOut, tags=["Departments"])
def update_department(dept_id: int, payload: schemas.DepartmentCreate, db: Session = Depends(get_db)):
    obj = get_or_404(db, models.Department, dept_id, "Department")
    for k, v in payload.model_dump().items():
        setattr(obj, k, v)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.delete("/api/departments/{dept_id}", tags=["Departments"])
def delete_department(dept_id: int, db: Session = Depends(get_db)):
    obj = get_or_404(db, models.Department, dept_id, "Department")
    db.delete(obj)
    db.commit()
    return {"deleted": True}


@app.get("/api/employees", response_model=List[schemas.EmployeeOut], tags=["Employees"])
def list_employees(department_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(models.Employee)
    if department_id:
        q = q.filter(models.Employee.department_id == department_id)
    return q.all()


@app.post("/api/employees", response_model=schemas.EmployeeOut, tags=["Employees"])
def create_employee(payload: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    obj = models.Employee(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    # keep department employee_count in sync
    if obj.department_id:
        dept = db.query(models.Department).filter(models.Department.id == obj.department_id).first()
        if dept:
            dept.employee_count = db.query(models.Employee).filter(
                models.Employee.department_id == dept.id).count()
            db.add(dept)
            db.commit()
    return obj


@app.get("/api/categories", response_model=List[schemas.CategoryOut], tags=["Categories"])
def list_categories(type: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(models.Category)
    if type:
        q = q.filter(models.Category.type == type)
    return q.all()


@app.post("/api/categories", response_model=schemas.CategoryOut, tags=["Categories"])
def create_category(payload: schemas.CategoryCreate, db: Session = Depends(get_db)):
    obj = models.Category(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


# =========================================================================
# ENVIRONMENTAL MODULE
# =========================================================================

@app.get("/api/environmental/emission-factors", response_model=List[schemas.EmissionFactorOut], tags=["Environmental"])
def list_emission_factors(db: Session = Depends(get_db)):
    return generic_list(db, models.EmissionFactor)


@app.post("/api/environmental/emission-factors", response_model=schemas.EmissionFactorOut, tags=["Environmental"])
def create_emission_factor(payload: schemas.EmissionFactorCreate, db: Session = Depends(get_db)):
    obj = models.EmissionFactor(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/environmental/carbon-transactions", response_model=List[schemas.CarbonTransactionOut], tags=["Environmental"])
def list_carbon_transactions(department_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(models.CarbonTransaction)
    if department_id:
        q = q.filter(models.CarbonTransaction.department_id == department_id)
    return q.order_by(models.CarbonTransaction.date.desc()).all()


@app.post("/api/environmental/carbon-transactions", response_model=schemas.CarbonTransactionOut, tags=["Environmental"])
def create_carbon_transaction(payload: schemas.CarbonTransactionCreate, db: Session = Depends(get_db)):
    cfg = bl.get_config(db)
    data = payload.model_dump()
    if data.get("date") is None:
        data["date"] = datetime.date.today()

    if cfg.auto_emission_calc and data.get("emission_factor_id"):
        data["co2_amount"] = bl.calculate_emission(db, data["quantity"], data["emission_factor_id"])
        data["auto_calculated"] = True
    elif not data.get("co2_amount"):
        data["co2_amount"] = bl.calculate_emission(db, data["quantity"], data.get("emission_factor_id") or 0)

    obj = models.CarbonTransaction(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/environmental/goals", response_model=List[schemas.EnvironmentalGoalOut], tags=["Environmental"])
def list_goals(db: Session = Depends(get_db)):
    return generic_list(db, models.EnvironmentalGoal)


@app.post("/api/environmental/goals", response_model=schemas.EnvironmentalGoalOut, tags=["Environmental"])
def create_goal(payload: schemas.EnvironmentalGoalCreate, db: Session = Depends(get_db)):
    obj = models.EnvironmentalGoal(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/environmental/dashboard", tags=["Environmental"])
def environmental_dashboard(db: Session = Depends(get_db)):
    total_co2 = db.query(func.coalesce(func.sum(models.CarbonTransaction.co2_amount), 0.0)).scalar()
    by_dept = (
        db.query(models.Department.name, func.coalesce(func.sum(models.CarbonTransaction.co2_amount), 0.0))
        .outerjoin(models.CarbonTransaction, models.CarbonTransaction.department_id == models.Department.id)
        .group_by(models.Department.id)
        .all()
    )
    by_source = (
        db.query(models.CarbonTransaction.source_type, func.sum(models.CarbonTransaction.co2_amount))
        .group_by(models.CarbonTransaction.source_type)
        .all()
    )
    goals = db.query(models.EnvironmentalGoal).all()
    return {
        "total_co2_kg": round(total_co2 or 0, 2),
        "by_department": [{"department": d, "co2_kg": round(c or 0, 2)} for d, c in by_dept],
        "by_source": [{"source": s, "co2_kg": round(c or 0, 2)} for s, c in by_source],
        "goals": [
            {
                "title": g.title,
                "target_value": g.target_value,
                "current_value": g.current_value,
                "status": g.status,
            }
            for g in goals
        ],
    }


# =========================================================================
# SOCIAL MODULE
# =========================================================================

@app.get("/api/social/csr-activities", response_model=List[schemas.CSRActivityOut], tags=["Social"])
def list_csr_activities(db: Session = Depends(get_db)):
    return generic_list(db, models.CSRActivity)


@app.post("/api/social/csr-activities", response_model=schemas.CSRActivityOut, tags=["Social"])
def create_csr_activity(payload: schemas.CSRActivityCreate, db: Session = Depends(get_db)):
    obj = models.CSRActivity(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/social/participations", response_model=List[schemas.EmployeeParticipationOut], tags=["Social"])
def list_participations(employee_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(models.EmployeeParticipation)
    if employee_id:
        q = q.filter(models.EmployeeParticipation.employee_id == employee_id)
    return q.all()


@app.post("/api/social/participations", response_model=schemas.EmployeeParticipationOut, tags=["Social"])
def create_participation(payload: schemas.EmployeeParticipationCreate, db: Session = Depends(get_db)):
    cfg = bl.get_config(db)
    data = payload.model_dump()
    if cfg.evidence_requirement and data.get("approval_status") == "Approved" and not data.get("proof_url"):
        raise HTTPException(400, "Proof file is required before this activity can be approved.")
    obj = models.EmployeeParticipation(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.put("/api/social/participations/{part_id}/approval", response_model=schemas.EmployeeParticipationOut, tags=["Social"])
def approve_participation(part_id: int, payload: schemas.ApprovalUpdate, db: Session = Depends(get_db)):
    cfg = bl.get_config(db)
    obj = get_or_404(db, models.EmployeeParticipation, part_id, "Participation")

    if payload.approval_status == "Approved":
        if cfg.evidence_requirement and not obj.proof_url:
            raise HTTPException(400, "Cannot approve without proof file (evidence requirement is enabled).")
        activity = db.query(models.CSRActivity).filter(models.CSRActivity.id == obj.activity_id).first()
        points = activity.points_value if activity else 10
        obj.points_earned = points
        obj.completion_date = datetime.date.today()

        emp = db.query(models.Employee).filter(models.Employee.id == obj.employee_id).first()
        if emp:
            emp.points += points
            emp.xp += points
            db.add(emp)

    obj.approval_status = payload.approval_status
    db.add(obj)
    db.commit()
    db.refresh(obj)

    bl.notify(
        db, "approval",
        f"CSR participation #{obj.id} was {payload.approval_status.lower()}.",
        employee_id=obj.employee_id,
    )
    if payload.approval_status == "Approved":
        bl.check_and_award_badges(db, obj.employee_id)
    return obj


@app.get("/api/social/diversity-metrics", tags=["Social"])
def diversity_metrics(db: Session = Depends(get_db)):
    rows = (
        db.query(models.Employee.gender, func.count(models.Employee.id))
        .group_by(models.Employee.gender)
        .all()
    )
    total = sum(c for _, c in rows) or 1
    return {
        "total_employees": total,
        "breakdown": [
            {"gender": g or "Unspecified", "count": c, "percentage": round(100 * c / total, 1)}
            for g, c in rows
        ],
    }


@app.get("/api/social/training-completion", tags=["Social"])
def training_completion(db: Session = Depends(get_db)):
    training_cat_ids = [
        c.id for c in db.query(models.Category).filter(models.Category.name.ilike("%training%")).all()
    ]
    activities = db.query(models.CSRActivity).filter(models.CSRActivity.category_id.in_(training_cat_ids)).all()
    activity_ids = [a.id for a in activities]
    total_employees = db.query(models.Employee).count() or 1

    completed_emp_ids = set()
    if activity_ids:
        completed_emp_ids = {
            p.employee_id
            for p in db.query(models.EmployeeParticipation).filter(
                models.EmployeeParticipation.activity_id.in_(activity_ids),
                models.EmployeeParticipation.approval_status == "Approved",
            ).all()
        }
    return {
        "training_activities": len(activity_ids),
        "employees_completed": len(completed_emp_ids),
        "total_employees": total_employees,
        "completion_rate": round(100 * len(completed_emp_ids) / total_employees, 1),
    }


# =========================================================================
# GOVERNANCE MODULE
# =========================================================================

@app.get("/api/governance/policies", response_model=List[schemas.ESGPolicyOut], tags=["Governance"])
def list_policies(db: Session = Depends(get_db)):
    return generic_list(db, models.ESGPolicy)


@app.post("/api/governance/policies", response_model=schemas.ESGPolicyOut, tags=["Governance"])
def create_policy(payload: schemas.ESGPolicyCreate, db: Session = Depends(get_db)):
    obj = models.ESGPolicy(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/governance/acknowledgements", response_model=List[schemas.PolicyAcknowledgementOut], tags=["Governance"])
def list_acknowledgements(employee_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(models.PolicyAcknowledgement)
    if employee_id:
        q = q.filter(models.PolicyAcknowledgement.employee_id == employee_id)
    return q.all()


@app.post("/api/governance/acknowledgements", response_model=schemas.PolicyAcknowledgementOut, tags=["Governance"])
def create_acknowledgement(payload: schemas.PolicyAcknowledgementCreate, db: Session = Depends(get_db)):
    obj = models.PolicyAcknowledgement(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    if obj.status != "Acknowledged":
        bl.notify(db, "policy_reminder", f"Reminder: please acknowledge policy #{obj.policy_id}.", employee_id=obj.employee_id)
    return obj


@app.put("/api/governance/acknowledgements/{ack_id}/acknowledge", response_model=schemas.PolicyAcknowledgementOut, tags=["Governance"])
def acknowledge_policy(ack_id: int, db: Session = Depends(get_db)):
    obj = get_or_404(db, models.PolicyAcknowledgement, ack_id, "Acknowledgement")
    obj.status = "Acknowledged"
    obj.acknowledged_date = datetime.date.today()
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/governance/audits", response_model=List[schemas.AuditOut], tags=["Governance"])
def list_audits(db: Session = Depends(get_db)):
    return generic_list(db, models.Audit)


@app.post("/api/governance/audits", response_model=schemas.AuditOut, tags=["Governance"])
def create_audit(payload: schemas.AuditCreate, db: Session = Depends(get_db)):
    obj = models.Audit(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/governance/compliance-issues", response_model=List[schemas.ComplianceIssueOut], tags=["Governance"])
def list_compliance_issues(db: Session = Depends(get_db)):
    bl.refresh_overdue_compliance_issues(db)
    return generic_list(db, models.ComplianceIssue)


@app.post("/api/governance/compliance-issues", response_model=schemas.ComplianceIssueOut, tags=["Governance"])
def create_compliance_issue(payload: schemas.ComplianceIssueCreate, db: Session = Depends(get_db)):
    if not payload.owner_employee_id or not payload.due_date:
        raise HTTPException(400, "Every compliance issue must have an assigned Owner and a Due Date.")
    obj = models.ComplianceIssue(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    bl.notify(db, "compliance_issue", f"New compliance issue raised: {obj.description[:80]}", employee_id=obj.owner_employee_id)
    return obj


@app.put("/api/governance/compliance-issues/{issue_id}/status", response_model=schemas.ComplianceIssueOut, tags=["Governance"])
def update_issue_status(issue_id: int, status: str = Query(...), db: Session = Depends(get_db)):
    obj = get_or_404(db, models.ComplianceIssue, issue_id, "Compliance Issue")
    obj.status = status
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


# =========================================================================
# GAMIFICATION MODULE
# =========================================================================

@app.get("/api/gamification/challenges", response_model=List[schemas.ChallengeOut], tags=["Gamification"])
def list_challenges(db: Session = Depends(get_db)):
    return generic_list(db, models.Challenge)


@app.post("/api/gamification/challenges", response_model=schemas.ChallengeOut, tags=["Gamification"])
def create_challenge(payload: schemas.ChallengeCreate, db: Session = Depends(get_db)):
    obj = models.Challenge(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.put("/api/gamification/challenges/{challenge_id}/status", response_model=schemas.ChallengeOut, tags=["Gamification"])
def update_challenge_status(challenge_id: int, status: str = Query(...), db: Session = Depends(get_db)):
    valid = {"Draft", "Active", "Under Review", "Completed", "Archived"}
    if status not in valid:
        raise HTTPException(400, f"Status must be one of {valid}")
    obj = get_or_404(db, models.Challenge, challenge_id, "Challenge")
    obj.status = status
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/gamification/challenge-participations", response_model=List[schemas.ChallengeParticipationOut], tags=["Gamification"])
def list_challenge_participations(employee_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(models.ChallengeParticipation)
    if employee_id:
        q = q.filter(models.ChallengeParticipation.employee_id == employee_id)
    return q.all()


@app.post("/api/gamification/challenge-participations", response_model=schemas.ChallengeParticipationOut, tags=["Gamification"])
def create_challenge_participation(payload: schemas.ChallengeParticipationCreate, db: Session = Depends(get_db)):
    obj = models.ChallengeParticipation(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.put("/api/gamification/challenge-participations/{part_id}/approval", response_model=schemas.ChallengeParticipationOut, tags=["Gamification"])
def approve_challenge_participation(part_id: int, payload: schemas.ApprovalUpdate, db: Session = Depends(get_db)):
    cfg = bl.get_config(db)
    obj = get_or_404(db, models.ChallengeParticipation, part_id, "Challenge Participation")
    challenge = db.query(models.Challenge).filter(models.Challenge.id == obj.challenge_id).first()

    if payload.approval_status == "Approved":
        if challenge and challenge.evidence_required and cfg.evidence_requirement and not obj.proof_url:
            raise HTTPException(400, "Cannot approve without proof file (evidence requirement is enabled).")
        xp = challenge.xp if challenge else 50
        obj.xp_awarded = xp
        obj.progress = 100

        emp = db.query(models.Employee).filter(models.Employee.id == obj.employee_id).first()
        if emp:
            emp.xp += xp
            emp.points += xp
            db.add(emp)

    obj.approval_status = payload.approval_status
    db.add(obj)
    db.commit()
    db.refresh(obj)

    bl.notify(
        db, "approval",
        f"Challenge participation #{obj.id} was {payload.approval_status.lower()}.",
        employee_id=obj.employee_id,
    )
    if payload.approval_status == "Approved":
        bl.check_and_award_badges(db, obj.employee_id)
    return obj


@app.get("/api/gamification/badges", response_model=List[schemas.BadgeOut], tags=["Gamification"])
def list_badges(db: Session = Depends(get_db)):
    return generic_list(db, models.Badge)


@app.post("/api/gamification/badges", response_model=schemas.BadgeOut, tags=["Gamification"])
def create_badge(payload: schemas.BadgeCreate, db: Session = Depends(get_db)):
    obj = models.Badge(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/gamification/employees/{employee_id}/badges", tags=["Gamification"])
def get_employee_badges(employee_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(models.Badge)
        .join(models.EmployeeBadge, models.EmployeeBadge.badge_id == models.Badge.id)
        .filter(models.EmployeeBadge.employee_id == employee_id)
        .all()
    )
    return [{"id": b.id, "name": b.name, "icon": b.icon, "description": b.description} for b in rows]


@app.get("/api/gamification/rewards", response_model=List[schemas.RewardOut], tags=["Gamification"])
def list_rewards(db: Session = Depends(get_db)):
    return generic_list(db, models.Reward)


@app.post("/api/gamification/rewards", response_model=schemas.RewardOut, tags=["Gamification"])
def create_reward(payload: schemas.RewardCreate, db: Session = Depends(get_db)):
    obj = models.Reward(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.post("/api/gamification/rewards/redeem", response_model=schemas.RewardRedemptionOut, tags=["Gamification"])
def redeem_reward(payload: schemas.RewardRedeemRequest, db: Session = Depends(get_db)):
    emp = get_or_404(db, models.Employee, payload.employee_id, "Employee")
    reward = get_or_404(db, models.Reward, payload.reward_id, "Reward")

    if reward.status != "Active" or reward.stock <= 0:
        raise HTTPException(400, "Reward is out of stock or inactive.")
    if emp.points < reward.points_required:
        raise HTTPException(400, "Not enough points to redeem this reward.")

    emp.points -= reward.points_required
    reward.stock -= 1
    redemption = models.RewardRedemption(
        employee_id=emp.id, reward_id=reward.id, points_spent=reward.points_required
    )
    db.add_all([emp, reward, redemption])
    db.commit()
    db.refresh(redemption)
    return redemption


@app.get("/api/gamification/leaderboard", tags=["Gamification"])
def leaderboard(limit: int = 10, db: Session = Depends(get_db)):
    emps = db.query(models.Employee).order_by(models.Employee.xp.desc()).limit(limit).all()
    return [
        {"rank": i + 1, "employee_id": e.id, "name": e.name, "xp": e.xp, "points": e.points,
         "department": e.department.name if e.department else None}
        for i, e in enumerate(emps)
    ]


# =========================================================================
# ESG SCORING & DASHBOARD
# =========================================================================

@app.post("/api/scores/recompute", tags=["Scoring"])
def recompute_scores(period: Optional[str] = None, db: Session = Depends(get_db)):
    results = bl.recompute_department_scores(db, period)
    return [schemas.DepartmentScoreOut.model_validate(r) for r in results]


@app.get("/api/scores/departments", response_model=List[schemas.DepartmentScoreOut], tags=["Scoring"])
def department_scores(period: Optional[str] = None, db: Session = Depends(get_db)):
    period = period or datetime.date.today().strftime("%Y-%m")
    return db.query(models.DepartmentScore).filter(models.DepartmentScore.period == period).all()


@app.get("/api/scores/overall", tags=["Scoring"])
def overall_score(period: Optional[str] = None, db: Session = Depends(get_db)):
    period = period or datetime.date.today().strftime("%Y-%m")
    return {"period": period, "overall_esg_score": bl.overall_esg_score(db, period)}


@app.get("/api/dashboard/summary", tags=["Dashboard"])
def dashboard_summary(db: Session = Depends(get_db)):
    period = datetime.date.today().strftime("%Y-%m")
    if not db.query(models.DepartmentScore).filter(models.DepartmentScore.period == period).first():
        bl.recompute_department_scores(db, period)
    bl.refresh_overdue_compliance_issues(db)

    total_co2 = db.query(func.coalesce(func.sum(models.CarbonTransaction.co2_amount), 0.0)).scalar()
    dept_scores = db.query(models.DepartmentScore).filter(models.DepartmentScore.period == period).all()
    overall = bl.overall_esg_score(db, period)

    open_issues = db.query(models.ComplianceIssue).filter(
        models.ComplianceIssue.status.in_(["Open", "Overdue"])
    ).count()
    overdue_issues = db.query(models.ComplianceIssue).filter(models.ComplianceIssue.status == "Overdue").count()
    active_challenges = db.query(models.Challenge).filter(models.Challenge.status == "Active").count()
    total_employees = db.query(models.Employee).count()
    total_badges_awarded = db.query(models.EmployeeBadge).count()
    unread_notifications = db.query(models.Notification).filter(models.Notification.is_read == False).count()  # noqa

    return {
        "period": period,
        "overall_esg_score": overall,
        "total_co2_kg": round(total_co2 or 0, 2),
        "total_employees": total_employees,
        "open_compliance_issues": open_issues,
        "overdue_compliance_issues": overdue_issues,
        "active_challenges": active_challenges,
        "total_badges_awarded": total_badges_awarded,
        "unread_notifications": unread_notifications,
        "department_scores": [
            {
                "department_id": s.department_id,
                "department": db.query(models.Department).get(s.department_id).name,
                "environmental": s.environmental_score,
                "social": s.social_score,
                "governance": s.governance_score,
                "total": s.total_score,
            }
            for s in dept_scores
        ],
    }


@app.get("/api/notifications", response_model=List[schemas.NotificationOut], tags=["Notifications"])
def list_notifications(unread_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(models.Notification)
    if unread_only:
        q = q.filter(models.Notification.is_read == False)  # noqa
    return q.order_by(models.Notification.created_at.desc()).limit(100).all()


@app.put("/api/notifications/{notif_id}/read", tags=["Notifications"])
def mark_notification_read(notif_id: int, db: Session = Depends(get_db)):
    obj = get_or_404(db, models.Notification, notif_id, "Notification")
    obj.is_read = True
    db.add(obj)
    db.commit()
    return {"read": True}


# =========================================================================
# REPORTS
# =========================================================================

def _apply_common_filters(query, model_date_field, department_field=None,
                           department_id=None, start_date=None, end_date=None):
    if department_id and department_field is not None:
        query = query.filter(department_field == department_id)
    if start_date:
        query = query.filter(model_date_field >= start_date)
    if end_date:
        query = query.filter(model_date_field <= end_date)
    return query


@app.get("/api/reports/environmental", tags=["Reports"])
def environmental_report(department_id: Optional[int] = None,
                          start_date: Optional[datetime.date] = None,
                          end_date: Optional[datetime.date] = None,
                          db: Session = Depends(get_db)):
    q = db.query(models.CarbonTransaction)
    q = _apply_common_filters(q, models.CarbonTransaction.date, models.CarbonTransaction.department_id,
                               department_id, start_date, end_date)
    rows = q.all()
    return {
        "total_co2_kg": round(sum(r.co2_amount for r in rows), 2),
        "transaction_count": len(rows),
        "transactions": [
            {"id": r.id, "department_id": r.department_id, "source_type": r.source_type,
             "quantity": r.quantity, "co2_amount": r.co2_amount, "date": str(r.date)}
            for r in rows
        ],
    }


@app.get("/api/reports/social", tags=["Reports"])
def social_report(department_id: Optional[int] = None,
                   start_date: Optional[datetime.date] = None,
                   end_date: Optional[datetime.date] = None,
                   employee_id: Optional[int] = None,
                   db: Session = Depends(get_db)):
    q = db.query(models.EmployeeParticipation)
    if employee_id:
        q = q.filter(models.EmployeeParticipation.employee_id == employee_id)
    rows = q.all()
    approved = [r for r in rows if r.approval_status == "Approved"]
    return {
        "total_participations": len(rows),
        "approved_participations": len(approved),
        "total_points_awarded": sum(r.points_earned for r in approved),
        "participations": [
            {"id": r.id, "employee_id": r.employee_id, "activity_id": r.activity_id,
             "approval_status": r.approval_status, "points_earned": r.points_earned}
            for r in rows
        ],
    }


@app.get("/api/reports/governance", tags=["Reports"])
def governance_report(department_id: Optional[int] = None, db: Session = Depends(get_db)):
    bl.refresh_overdue_compliance_issues(db)
    q = db.query(models.ComplianceIssue)
    audits_q = db.query(models.Audit)
    if department_id:
        audits_q = audits_q.filter(models.Audit.department_id == department_id)
        audit_ids = [a.id for a in audits_q.all()]
        q = q.filter(models.ComplianceIssue.audit_id.in_(audit_ids))
    issues = q.all()
    return {
        "total_audits": audits_q.count(),
        "total_issues": len(issues),
        "open_issues": len([i for i in issues if i.status == "Open"]),
        "overdue_issues": len([i for i in issues if i.status == "Overdue"]),
        "resolved_issues": len([i for i in issues if i.status == "Resolved"]),
        "issues": [
            {"id": i.id, "severity": i.severity, "status": i.status, "due_date": str(i.due_date),
             "description": i.description}
            for i in issues
        ],
    }


@app.get("/api/reports/esg-summary", tags=["Reports"])
def esg_summary_report(period: Optional[str] = None, db: Session = Depends(get_db)):
    period = period or datetime.date.today().strftime("%Y-%m")
    if not db.query(models.DepartmentScore).filter(models.DepartmentScore.period == period).first():
        bl.recompute_department_scores(db, period)
    scores = db.query(models.DepartmentScore).filter(models.DepartmentScore.period == period).all()
    return {
        "period": period,
        "overall_esg_score": bl.overall_esg_score(db, period),
        "departments": [
            {
                "department": db.query(models.Department).get(s.department_id).name,
                "environmental": s.environmental_score,
                "social": s.social_score,
                "governance": s.governance_score,
                "total": s.total_score,
            }
            for s in scores
        ],
    }


@app.get("/api/reports/custom", tags=["Reports"])
def custom_report(
    module: str = Query(..., description="environmental | social | governance | gamification"),
    department_id: Optional[int] = None,
    start_date: Optional[datetime.date] = None,
    end_date: Optional[datetime.date] = None,
    employee_id: Optional[int] = None,
    challenge_id: Optional[int] = None,
    esg_category: Optional[str] = None,
    export: Optional[str] = Query(None, description="csv | pdf | none"),
    db: Session = Depends(get_db),
):
    rows = []
    if module == "environmental":
        q = db.query(models.CarbonTransaction)
        q = _apply_common_filters(q, models.CarbonTransaction.date, models.CarbonTransaction.department_id,
                                   department_id, start_date, end_date)
        rows = [
            {"id": r.id, "department_id": r.department_id, "source_type": r.source_type,
             "quantity": r.quantity, "co2_amount": r.co2_amount, "date": str(r.date)}
            for r in q.all()
        ]
    elif module == "social":
        q = db.query(models.EmployeeParticipation)
        if employee_id:
            q = q.filter(models.EmployeeParticipation.employee_id == employee_id)
        rows = [
            {"id": r.id, "employee_id": r.employee_id, "activity_id": r.activity_id,
             "approval_status": r.approval_status, "points_earned": r.points_earned,
             "completion_date": str(r.completion_date) if r.completion_date else None}
            for r in q.all()
        ]
    elif module == "governance":
        q = db.query(models.ComplianceIssue)
        if start_date:
            q = q.filter(models.ComplianceIssue.due_date >= start_date)
        if end_date:
            q = q.filter(models.ComplianceIssue.due_date <= end_date)
        rows = [
            {"id": r.id, "severity": r.severity, "status": r.status,
             "due_date": str(r.due_date), "owner_employee_id": r.owner_employee_id,
             "description": r.description}
            for r in q.all()
        ]
    elif module == "gamification":
        q = db.query(models.ChallengeParticipation)
        if employee_id:
            q = q.filter(models.ChallengeParticipation.employee_id == employee_id)
        if challenge_id:
            q = q.filter(models.ChallengeParticipation.challenge_id == challenge_id)
        rows = [
            {"id": r.id, "challenge_id": r.challenge_id, "employee_id": r.employee_id,
             "progress": r.progress, "approval_status": r.approval_status, "xp_awarded": r.xp_awarded}
            for r in q.all()
        ]
    else:
        raise HTTPException(400, "module must be one of environmental|social|governance|gamification")

    if export == "csv":
        output = io.StringIO()
        if rows:
            writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={module}_report.csv"},
        )

    return {"module": module, "row_count": len(rows), "rows": rows}


# =========================================================================
# Department ESG ranking (bonus)
# =========================================================================
@app.get("/api/rankings/departments", tags=["Bonus"])
def department_rankings(period: Optional[str] = None, db: Session = Depends(get_db)):
    period = period or datetime.date.today().strftime("%Y-%m")
    scores = (
        db.query(models.DepartmentScore)
        .filter(models.DepartmentScore.period == period)
        .order_by(models.DepartmentScore.total_score.desc())
        .all()
    )
    return [
        {
            "rank": i + 1,
            "department": db.query(models.Department).get(s.department_id).name,
            "total_score": s.total_score,
            "environmental": s.environmental_score,
            "social": s.social_score,
            "governance": s.governance_score,
        }
        for i, s in enumerate(scores)
    ]


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "app": "EcoSphere ESG Management Platform"}
