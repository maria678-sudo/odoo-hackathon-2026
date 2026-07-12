import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Date, DateTime, ForeignKey, Text, JSON
)
from sqlalchemy.orm import relationship
from database import Base


def now():
    return datetime.datetime.utcnow()


# ------------------------- MASTER DATA -------------------------

class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    code = Column(String, unique=True, nullable=False)
    head = Column(String)
    parent_department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    employee_count = Column(Integer, default=0)
    status = Column(String, default="Active")  # Active / Inactive

    employees = relationship("Employee", back_populates="department")


class Employee(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True)
    role = Column(String, default="Employee")
    department_id = Column(Integer, ForeignKey("departments.id"))
    gender = Column(String)  # used for diversity metrics
    join_date = Column(Date, default=datetime.date.today)
    xp = Column(Integer, default=0)
    points = Column(Integer, default=0)
    status = Column(String, default="Active")

    department = relationship("Department", back_populates="employees")


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)  # "CSR Activity" / "Challenge"
    status = Column(String, default="Active")


class EmissionFactor(Base):
    __tablename__ = "emission_factors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    source_type = Column(String, nullable=False)  # Purchase/Manufacturing/Expense/Fleet
    unit = Column(String, nullable=False)  # e.g. kg, liter, kWh, km
    co2_factor = Column(Float, nullable=False)  # kg CO2e per unit
    status = Column(String, default="Active")


class ProductESGProfile(Base):
    __tablename__ = "product_esg_profiles"
    id = Column(Integer, primary_key=True, index=True)
    product_name = Column(String, nullable=False)
    sku = Column(String, unique=True)
    carbon_footprint = Column(Float, default=0.0)
    sustainability_rating = Column(String)  # A/B/C/D
    notes = Column(Text)


class EnvironmentalGoal(Base):
    __tablename__ = "environmental_goals"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    target_metric = Column(String)  # e.g. "Total CO2e (kg)"
    target_value = Column(Float)
    current_value = Column(Float, default=0.0)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    start_date = Column(Date)
    end_date = Column(Date)
    status = Column(String, default="Active")  # Active/Achieved/Missed


class ESGPolicy(Base):
    __tablename__ = "esg_policies"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    category = Column(String, default="Governance")
    version = Column(String, default="1.0")
    effective_date = Column(Date)
    status = Column(String, default="Active")  # Draft/Active/Retired


class Badge(Base):
    __tablename__ = "badges"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    unlock_metric = Column(String, nullable=False)  # "xp" / "completed_challenges" / "csr_participations"
    unlock_threshold = Column(Integer, nullable=False)
    icon = Column(String, default="🏅")
    status = Column(String, default="Active")


class Reward(Base):
    __tablename__ = "rewards"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    points_required = Column(Integer, nullable=False)
    stock = Column(Integer, default=0)
    status = Column(String, default="Active")


# ------------------------- TRANSACTIONAL DATA -------------------------

class CarbonTransaction(Base):
    __tablename__ = "carbon_transactions"
    id = Column(Integer, primary_key=True, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"))
    source_type = Column(String, nullable=False)  # Purchase/Manufacturing/Expense/Fleet
    source_ref = Column(String)  # reference document number
    emission_factor_id = Column(Integer, ForeignKey("emission_factors.id"))
    quantity = Column(Float, nullable=False)
    co2_amount = Column(Float, nullable=False)
    date = Column(Date, default=datetime.date.today)
    auto_calculated = Column(Boolean, default=False)


class CSRActivity(Base):
    __tablename__ = "csr_activities"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"))
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    description = Column(Text)
    date = Column(Date, default=datetime.date.today)
    points_value = Column(Integer, default=10)
    status = Column(String, default="Active")  # Active/Completed/Cancelled


class EmployeeParticipation(Base):
    __tablename__ = "employee_participations"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    activity_id = Column(Integer, ForeignKey("csr_activities.id"))
    proof_url = Column(String, nullable=True)
    approval_status = Column(String, default="Pending")  # Pending/Approved/Rejected
    points_earned = Column(Integer, default=0)
    completion_date = Column(Date, nullable=True)


class Challenge(Base):
    __tablename__ = "challenges"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"))
    description = Column(Text)
    xp = Column(Integer, default=50)
    difficulty = Column(String, default="Easy")  # Easy/Medium/Hard
    evidence_required = Column(Boolean, default=True)
    deadline = Column(Date, nullable=True)
    status = Column(String, default="Draft")  # Draft/Active/Under Review/Completed/Archived


class ChallengeParticipation(Base):
    __tablename__ = "challenge_participations"
    id = Column(Integer, primary_key=True, index=True)
    challenge_id = Column(Integer, ForeignKey("challenges.id"))
    employee_id = Column(Integer, ForeignKey("employees.id"))
    progress = Column(Integer, default=0)  # 0-100
    proof_url = Column(String, nullable=True)
    approval_status = Column(String, default="Pending")  # Pending/Approved/Rejected
    xp_awarded = Column(Integer, default=0)


class PolicyAcknowledgement(Base):
    __tablename__ = "policy_acknowledgements"
    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(Integer, ForeignKey("esg_policies.id"))
    employee_id = Column(Integer, ForeignKey("employees.id"))
    acknowledged_date = Column(Date, nullable=True)
    status = Column(String, default="Pending")  # Pending/Acknowledged


class Audit(Base):
    __tablename__ = "audits"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    auditor = Column(String)
    date = Column(Date, default=datetime.date.today)
    findings = Column(Text)
    status = Column(String, default="Planned")  # Planned/In Progress/Completed


class ComplianceIssue(Base):
    __tablename__ = "compliance_issues"
    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(Integer, ForeignKey("audits.id"), nullable=True)
    severity = Column(String, default="Medium")  # Low/Medium/High/Critical
    description = Column(Text)
    owner_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    due_date = Column(Date)
    status = Column(String, default="Open")  # Open/Overdue/Resolved
    raised_date = Column(Date, default=datetime.date.today)


class DepartmentScore(Base):
    __tablename__ = "department_scores"
    id = Column(Integer, primary_key=True, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"))
    period = Column(String)  # e.g. "2026-07"
    environmental_score = Column(Float, default=0.0)
    social_score = Column(Float, default=0.0)
    governance_score = Column(Float, default=0.0)
    total_score = Column(Float, default=0.0)
    calculated_at = Column(DateTime, default=now)


class EmployeeBadge(Base):
    __tablename__ = "employee_badges"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    badge_id = Column(Integer, ForeignKey("badges.id"))
    awarded_at = Column(DateTime, default=now)


class RewardRedemption(Base):
    __tablename__ = "reward_redemptions"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    reward_id = Column(Integer, ForeignKey("rewards.id"))
    points_spent = Column(Integer)
    redeemed_at = Column(DateTime, default=now)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    type = Column(String)  # compliance_issue / approval / policy_reminder / badge_unlock
    message = Column(Text)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=now)


class ESGConfig(Base):
    __tablename__ = "esg_config"
    id = Column(Integer, primary_key=True, index=True)
    env_weight = Column(Float, default=40.0)
    social_weight = Column(Float, default=30.0)
    governance_weight = Column(Float, default=30.0)
    auto_emission_calc = Column(Boolean, default=True)
    evidence_requirement = Column(Boolean, default=True)
    badge_auto_award = Column(Boolean, default=True)
    notify_compliance_issue = Column(Boolean, default=True)
    notify_approval_decisions = Column(Boolean, default=True)
    notify_policy_reminders = Column(Boolean, default=True)
    notify_badge_unlocks = Column(Boolean, default=True)
