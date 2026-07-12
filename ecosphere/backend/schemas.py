import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Department ----------
class DepartmentBase(ORMBase):
    name: str
    code: str
    head: Optional[str] = None
    parent_department_id: Optional[int] = None
    employee_count: Optional[int] = 0
    status: Optional[str] = "Active"


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentOut(DepartmentBase):
    id: int


# ---------- Employee ----------
class EmployeeBase(ORMBase):
    name: str
    email: Optional[str] = None
    role: Optional[str] = "Employee"
    department_id: Optional[int] = None
    gender: Optional[str] = None
    join_date: Optional[datetime.date] = None
    status: Optional[str] = "Active"


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeOut(EmployeeBase):
    id: int
    xp: int
    points: int


# ---------- Category ----------
class CategoryBase(ORMBase):
    name: str
    type: str
    status: Optional[str] = "Active"


class CategoryCreate(CategoryBase):
    pass


class CategoryOut(CategoryBase):
    id: int


# ---------- EmissionFactor ----------
class EmissionFactorBase(ORMBase):
    name: str
    source_type: str
    unit: str
    co2_factor: float
    status: Optional[str] = "Active"


class EmissionFactorCreate(EmissionFactorBase):
    pass


class EmissionFactorOut(EmissionFactorBase):
    id: int


# ---------- ProductESGProfile ----------
class ProductESGProfileBase(ORMBase):
    product_name: str
    sku: Optional[str] = None
    carbon_footprint: Optional[float] = 0.0
    sustainability_rating: Optional[str] = None
    notes: Optional[str] = None


class ProductESGProfileCreate(ProductESGProfileBase):
    pass


class ProductESGProfileOut(ProductESGProfileBase):
    id: int


# ---------- EnvironmentalGoal ----------
class EnvironmentalGoalBase(ORMBase):
    title: str
    target_metric: Optional[str] = None
    target_value: Optional[float] = None
    current_value: Optional[float] = 0.0
    department_id: Optional[int] = None
    start_date: Optional[datetime.date] = None
    end_date: Optional[datetime.date] = None
    status: Optional[str] = "Active"


class EnvironmentalGoalCreate(EnvironmentalGoalBase):
    pass


class EnvironmentalGoalOut(EnvironmentalGoalBase):
    id: int


# ---------- ESGPolicy ----------
class ESGPolicyBase(ORMBase):
    title: str
    description: Optional[str] = None
    category: Optional[str] = "Governance"
    version: Optional[str] = "1.0"
    effective_date: Optional[datetime.date] = None
    status: Optional[str] = "Active"


class ESGPolicyCreate(ESGPolicyBase):
    pass


class ESGPolicyOut(ESGPolicyBase):
    id: int


# ---------- Badge ----------
class BadgeBase(ORMBase):
    name: str
    description: Optional[str] = None
    unlock_metric: str
    unlock_threshold: int
    icon: Optional[str] = "🏅"
    status: Optional[str] = "Active"


class BadgeCreate(BadgeBase):
    pass


class BadgeOut(BadgeBase):
    id: int


# ---------- Reward ----------
class RewardBase(ORMBase):
    name: str
    description: Optional[str] = None
    points_required: int
    stock: Optional[int] = 0
    status: Optional[str] = "Active"


class RewardCreate(RewardBase):
    pass


class RewardOut(RewardBase):
    id: int


# ---------- CarbonTransaction ----------
class CarbonTransactionBase(ORMBase):
    department_id: Optional[int] = None
    source_type: str
    source_ref: Optional[str] = None
    emission_factor_id: Optional[int] = None
    quantity: float
    co2_amount: Optional[float] = None
    date: Optional[datetime.date] = None
    auto_calculated: Optional[bool] = False


class CarbonTransactionCreate(CarbonTransactionBase):
    pass


class CarbonTransactionOut(CarbonTransactionBase):
    id: int
    co2_amount: float


# ---------- CSRActivity ----------
class CSRActivityBase(ORMBase):
    title: str
    category_id: Optional[int] = None
    department_id: Optional[int] = None
    description: Optional[str] = None
    date: Optional[datetime.date] = None
    points_value: Optional[int] = 10
    status: Optional[str] = "Active"


class CSRActivityCreate(CSRActivityBase):
    pass


class CSRActivityOut(CSRActivityBase):
    id: int


# ---------- EmployeeParticipation ----------
class EmployeeParticipationBase(ORMBase):
    employee_id: int
    activity_id: int
    proof_url: Optional[str] = None
    approval_status: Optional[str] = "Pending"
    completion_date: Optional[datetime.date] = None


class EmployeeParticipationCreate(EmployeeParticipationBase):
    pass


class EmployeeParticipationOut(EmployeeParticipationBase):
    id: int
    points_earned: int


class ApprovalUpdate(ORMBase):
    approval_status: str  # Approved / Rejected


# ---------- Challenge ----------
class ChallengeBase(ORMBase):
    title: str
    category_id: Optional[int] = None
    description: Optional[str] = None
    xp: Optional[int] = 50
    difficulty: Optional[str] = "Easy"
    evidence_required: Optional[bool] = True
    deadline: Optional[datetime.date] = None
    status: Optional[str] = "Draft"


class ChallengeCreate(ChallengeBase):
    pass


class ChallengeOut(ChallengeBase):
    id: int


# ---------- ChallengeParticipation ----------
class ChallengeParticipationBase(ORMBase):
    challenge_id: int
    employee_id: int
    progress: Optional[int] = 0
    proof_url: Optional[str] = None
    approval_status: Optional[str] = "Pending"


class ChallengeParticipationCreate(ChallengeParticipationBase):
    pass


class ChallengeParticipationOut(ChallengeParticipationBase):
    id: int
    xp_awarded: int


# ---------- PolicyAcknowledgement ----------
class PolicyAcknowledgementBase(ORMBase):
    policy_id: int
    employee_id: int
    acknowledged_date: Optional[datetime.date] = None
    status: Optional[str] = "Pending"


class PolicyAcknowledgementCreate(PolicyAcknowledgementBase):
    pass


class PolicyAcknowledgementOut(PolicyAcknowledgementBase):
    id: int


# ---------- Audit ----------
class AuditBase(ORMBase):
    title: str
    department_id: Optional[int] = None
    auditor: Optional[str] = None
    date: Optional[datetime.date] = None
    findings: Optional[str] = None
    status: Optional[str] = "Planned"


class AuditCreate(AuditBase):
    pass


class AuditOut(AuditBase):
    id: int


# ---------- ComplianceIssue ----------
class ComplianceIssueBase(ORMBase):
    audit_id: Optional[int] = None
    severity: Optional[str] = "Medium"
    description: str
    owner_employee_id: Optional[int] = None
    due_date: datetime.date
    status: Optional[str] = "Open"


class ComplianceIssueCreate(ComplianceIssueBase):
    pass


class ComplianceIssueOut(ComplianceIssueBase):
    id: int
    raised_date: datetime.date


# ---------- DepartmentScore ----------
class DepartmentScoreOut(ORMBase):
    id: int
    department_id: int
    period: str
    environmental_score: float
    social_score: float
    governance_score: float
    total_score: float


# ---------- Notification ----------
class NotificationOut(ORMBase):
    id: int
    employee_id: Optional[int] = None
    type: str
    message: str
    is_read: bool
    created_at: datetime.datetime


# ---------- ESGConfig ----------
class ESGConfigBase(ORMBase):
    env_weight: Optional[float] = 40.0
    social_weight: Optional[float] = 30.0
    governance_weight: Optional[float] = 30.0
    auto_emission_calc: Optional[bool] = True
    evidence_requirement: Optional[bool] = True
    badge_auto_award: Optional[bool] = True
    notify_compliance_issue: Optional[bool] = True
    notify_approval_decisions: Optional[bool] = True
    notify_policy_reminders: Optional[bool] = True
    notify_badge_unlocks: Optional[bool] = True


class ESGConfigOut(ESGConfigBase):
    id: int


# ---------- Reward Redemption ----------
class RewardRedeemRequest(ORMBase):
    employee_id: int
    reward_id: int


class RewardRedemptionOut(ORMBase):
    id: int
    employee_id: int
    reward_id: int
    points_spent: int
    redeemed_at: datetime.datetime
