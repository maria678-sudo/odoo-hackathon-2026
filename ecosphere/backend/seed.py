import datetime
import random
from database import Base, engine, SessionLocal
import models
import business_logic as bl

random.seed(42)

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# ---- Config ----
cfg = models.ESGConfig()
db.add(cfg)
db.commit()

# ---- Departments ----
dept_defs = [
    ("Manufacturing", "MFG"),
    ("Logistics & Fleet", "LOG"),
    ("Human Resources", "HR"),
    ("Finance", "FIN"),
    ("IT & Engineering", "ITE"),
]
departments = []
for name, code in dept_defs:
    d = models.Department(name=name, code=code, head=f"{name} Head", status="Active")
    db.add(d)
    departments.append(d)
db.commit()

# ---- Employees ----
first_names = ["Asha", "Ravi", "Priya", "Karan", "Meera", "Vikram", "Sneha", "Arjun",
               "Divya", "Rohan", "Nisha", "Aditya", "Pooja", "Manish", "Kavya", "Suresh"]
genders = ["Female", "Male", "Female", "Male"]
employees = []
for i in range(24):
    dept = departments[i % len(departments)]
    emp = models.Employee(
        name=f"{first_names[i % len(first_names)]} {['Rao','Shah','Iyer','Nair','Verma','Menon'][i % 6]}",
        email=f"employee{i+1}@ecosphere.com",
        role=random.choice(["Employee", "Team Lead", "Manager"]),
        department_id=dept.id,
        gender=genders[i % len(genders)],
        join_date=datetime.date.today() - datetime.timedelta(days=random.randint(30, 900)),
        xp=0,
        points=0,
    )
    db.add(emp)
    employees.append(emp)
db.commit()

for d in departments:
    d.employee_count = db.query(models.Employee).filter(models.Employee.department_id == d.id).count()
db.commit()

# ---- Categories ----
csr_cats = ["Tree Plantation", "Blood Donation", "Community Cleanup", "Training"]
challenge_cats = ["Energy Saving", "Waste Reduction", "Commute Green", "Digital Paperless"]
categories = {}
for name in csr_cats:
    c = models.Category(name=name, type="CSR Activity")
    db.add(c)
    categories[name] = c
for name in challenge_cats:
    c = models.Category(name=name, type="Challenge")
    db.add(c)
    categories[name] = c
db.commit()

# ---- Emission Factors ----
ef_defs = [
    ("Grid Electricity", "Purchase", "kWh", 0.71),
    ("Diesel Fuel", "Fleet", "liter", 2.68),
    ("Petrol Fuel", "Fleet", "liter", 2.31),
    ("Raw Material - Steel", "Manufacturing", "kg", 1.85),
    ("Business Travel - Air", "Expenses", "km", 0.15),
    ("Paper Consumption", "Expenses", "kg", 0.9),
]
emission_factors = []
for name, src, unit, factor in ef_defs:
    ef = models.EmissionFactor(name=name, source_type=src, unit=unit, co2_factor=factor)
    db.add(ef)
    emission_factors.append(ef)
db.commit()

# ---- Product ESG Profiles ----
products = [
    ("EcoLine Steel Frame", "SKU-1001", 145.2, "B"),
    ("GreenPack Container", "SKU-1002", 32.5, "A"),
    ("Standard Alloy Panel", "SKU-1003", 210.8, "C"),
]
for name, sku, cf, rating in products:
    db.add(models.ProductESGProfile(product_name=name, sku=sku, carbon_footprint=cf, sustainability_rating=rating))
db.commit()

# ---- Environmental Goals ----
for d in departments:
    goal = models.EnvironmentalGoal(
        title=f"Reduce {d.name} carbon footprint",
        target_metric="Total CO2e (kg)",
        target_value=round(random.uniform(3500, 6000), 2),
        current_value=0,
        department_id=d.id,
        start_date=datetime.date.today().replace(day=1),
        end_date=datetime.date.today().replace(day=28),
        status="Active",
    )
    db.add(goal)
db.commit()

# ---- Carbon Transactions ----
source_types = ["Purchase", "Manufacturing", "Expenses", "Fleet"]
for _ in range(90):
    dept = random.choice(departments)
    ef = random.choice(emission_factors)
    qty = round(random.uniform(5, 250), 2)
    co2 = round(qty * ef.co2_factor, 2)
    tx = models.CarbonTransaction(
        department_id=dept.id,
        source_type=ef.source_type,
        source_ref=f"DOC-{random.randint(1000,9999)}",
        emission_factor_id=ef.id,
        quantity=qty,
        co2_amount=co2,
        date=datetime.date.today() - datetime.timedelta(days=random.randint(0, 60)),
        auto_calculated=True,
    )
    db.add(tx)
db.commit()

# ---- ESG Policies ----
policy_defs = [
    ("Code of Conduct", "Governance"),
    ("Anti-Bribery Policy", "Governance"),
    ("Environmental Compliance Policy", "Governance"),
    ("Data Privacy Policy", "Governance"),
]
policies = []
for title, cat in policy_defs:
    p = models.ESGPolicy(title=title, description=f"{title} guidelines for all staff.",
                          category=cat, effective_date=datetime.date.today() - datetime.timedelta(days=200))
    db.add(p)
    policies.append(p)
db.commit()

# ---- Policy Acknowledgements ----
for emp in employees:
    for p in policies:
        acknowledged = random.random() < 0.75
        ack = models.PolicyAcknowledgement(
            policy_id=p.id,
            employee_id=emp.id,
            status="Acknowledged" if acknowledged else "Pending",
            acknowledged_date=datetime.date.today() - datetime.timedelta(days=random.randint(1, 100)) if acknowledged else None,
        )
        db.add(ack)
db.commit()

# ---- Audits & Compliance Issues ----
audits = []
for d in departments:
    a = models.Audit(title=f"{d.name} Quarterly ESG Audit", department_id=d.id,
                      auditor="External Auditor Co.",
                      date=datetime.date.today() - datetime.timedelta(days=random.randint(5, 90)),
                      findings="Standard review completed.", status="Completed")
    db.add(a)
    audits.append(a)
db.commit()

severities = ["Low", "Medium", "High", "Critical"]
for a in audits:
    for _ in range(random.randint(1, 3)):
        due = datetime.date.today() + datetime.timedelta(days=random.randint(-15, 30))
        issue = models.ComplianceIssue(
            audit_id=a.id,
            severity=random.choice(severities),
            description=f"Finding related to {a.title}",
            owner_employee_id=random.choice(employees).id,
            due_date=due,
            status="Open",
            raised_date=datetime.date.today() - datetime.timedelta(days=random.randint(1, 30)),
        )
        db.add(issue)
db.commit()

# ---- CSR Activities & Participations ----
csr_activities = []
for name in csr_cats:
    cat = categories[name]
    activity = models.CSRActivity(
        title=f"{name} Drive",
        category_id=cat.id,
        department_id=random.choice(departments).id,
        description=f"Company-wide {name.lower()} initiative.",
        date=datetime.date.today() - datetime.timedelta(days=random.randint(5, 45)),
        points_value=random.choice([10, 15, 20, 25]),
        status="Active",
    )
    db.add(activity)
    csr_activities.append(activity)
db.commit()

for emp in employees:
    for activity in random.sample(csr_activities, k=random.randint(0, len(csr_activities))):
        approved = random.random() < 0.7
        part = models.EmployeeParticipation(
            employee_id=emp.id,
            activity_id=activity.id,
            proof_url=f"/proofs/{emp.id}_{activity.id}.jpg" if approved else None,
            approval_status="Approved" if approved else "Pending",
            points_earned=activity.points_value if approved else 0,
            completion_date=datetime.date.today() - datetime.timedelta(days=random.randint(1, 20)) if approved else None,
        )
        db.add(part)
        if approved:
            emp.points += activity.points_value
            emp.xp += activity.points_value
db.commit()

# ---- Challenges & Challenge Participations ----
challenges = []
statuses_cycle = ["Active", "Active", "Under Review", "Completed", "Draft"]
for i, name in enumerate(challenge_cats):
    cat = categories[name]
    ch = models.Challenge(
        title=f"{name} Challenge",
        category_id=cat.id,
        description=f"Take part in the {name.lower()} challenge to earn XP.",
        xp=random.choice([30, 50, 75, 100]),
        difficulty=random.choice(["Easy", "Medium", "Hard"]),
        evidence_required=True,
        deadline=datetime.date.today() + datetime.timedelta(days=random.randint(5, 30)),
        status=statuses_cycle[i % len(statuses_cycle)],
    )
    db.add(ch)
    challenges.append(ch)
db.commit()

for emp in employees:
    for ch in random.sample(challenges, k=random.randint(0, len(challenges))):
        approved = random.random() < 0.6
        cp = models.ChallengeParticipation(
            challenge_id=ch.id,
            employee_id=emp.id,
            progress=100 if approved else random.randint(10, 90),
            proof_url=f"/proofs/challenge_{emp.id}_{ch.id}.jpg" if approved else None,
            approval_status="Approved" if approved else "Pending",
            xp_awarded=ch.xp if approved else 0,
        )
        db.add(cp)
        if approved:
            emp.xp += ch.xp
            emp.points += ch.xp
db.commit()

# ---- Badges ----
badge_defs = [
    ("First Steps", "Earn your first 10 XP", "xp", 10, "🌱"),
    ("Green Champion", "Reach 100 XP", "xp", 100, "🏆"),
    ("Sustainability Star", "Reach 250 XP", "xp", 250, "⭐"),
    ("Challenge Master", "Complete 3 challenges", "completed_challenges", 3, "🎯"),
    ("CSR Hero", "Complete 3 CSR activities", "csr_participations", 3, "❤️"),
]
for name, desc, metric, threshold, icon in badge_defs:
    db.add(models.Badge(name=name, description=desc, unlock_metric=metric, unlock_threshold=threshold, icon=icon))
db.commit()

# ---- Rewards ----
reward_defs = [
    ("Eco Tumbler", "Reusable insulated bottle", 50, 40),
    ("Half-Day Off", "Redeem for half a day of paid leave", 200, 15),
    ("Plant a Tree in Your Name", "We plant a tree and send you a certificate", 30, 100),
    ("EcoSphere Hoodie", "Branded sustainable cotton hoodie", 150, 25),
]
for name, desc, pts, stock in reward_defs:
    db.add(models.Reward(name=name, description=desc, points_required=pts, stock=stock))
db.commit()

# ---- Award badges retroactively based on seeded XP ----
for emp in employees:
    bl.check_and_award_badges(db, emp.id)

# ---- Flag overdue compliance issues ----
bl.refresh_overdue_compliance_issues(db)

# ---- Compute department + overall ESG scores ----
bl.recompute_department_scores(db)

db.close()
print("Seed data created successfully.")
