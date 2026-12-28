from pathlib import Path
from typing import Literal, Optional
import uuid

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

try:
    from .models import ActivityLog, Dispenser, IssueType, Report, UserProfile, now_str
except ImportError:
    from models import ActivityLog, Dispenser, IssueType, Report, UserProfile, now_str

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"

app = FastAPI(title="CampusH2O MVP")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def create_initial_dispensers() -> list[Dispenser]:
    return [
        Dispenser(
            id="disp-1",
            name="Main Library Fountain",
            location="Main Library",
            floor="Ground Floor",
            water_level=85,
            last_updated=now_str(),
        ),
        Dispenser(
            id="disp-2",
            name="FAIE Block Station A",
            location="FAIE Block",
            floor="Level 2",
            water_level=15,
            last_updated=now_str(),
        ),
        Dispenser(
            id="disp-3",
            name="Cisco Networking Lab",
            location="FCI",
            floor="Level 2",
            water_level=62,
            last_updated=now_str(),
        ),
        Dispenser(
            id="disp-4",
            name="Engineering Wing Unit",
            location="FAIE",
            floor="Level 3",
            water_level=0,
            reported_status="Reported / Pending Check",
            last_updated=now_str(),
        ),
        Dispenser(
            id="disp-5",
            name="Sports Complex Refill",
            location="Sports Complex",
            floor="Ground Floor",
            water_level=94,
            last_updated=now_str(),
        ),
    ]


def create_initial_reports() -> list[Report]:
    return [
        Report(
            id="rep-initial-1",
            dispenser_id="disp-4",
            dispenser_name="Engineering Wing Unit",
            location="FAIE - Level 3",
            issue_type="Empty",
            notes="No water coming out since 10:00 AM.",
            timestamp="10:15 AM",
            resolved=False,
        )
    ]


def create_initial_user() -> UserProfile:
    return UserProfile(
        name="Jasmine Chen",
        email="jasmine.chen@student.mmu.edu.my",
        points=25,
        bottles_saved=3,
        refill_count=3,
        reports_submitted=1,
    )


def create_initial_activities() -> list[ActivityLog]:
    return [
        ActivityLog(
            id="act-1",
            action="Submitted Empty Dispenser Report (Engineering Wing)",
            points=10,
            timestamp="10:15 AM",
        ),
        ActivityLog(
            id="act-2",
            action="Refill Check-in (Main Library Fountain)",
            points=5,
            timestamp="09:40 AM",
        ),
    ]


# In-memory MVP store
dispensers: list[Dispenser] = create_initial_dispensers()
reports: list[Report] = create_initial_reports()
user: UserProfile = create_initial_user()
activities: list[ActivityLog] = create_initial_activities()


def get_dispenser(dispenser_id: str) -> Dispenser:
    for d in dispensers:
        if d.id == dispenser_id:
            return d
    raise HTTPException(status_code=404, detail="Dispenser not found")


def filter_dispensers(status: str) -> list[Dispenser]:
    if status == "all":
        return dispensers
    return [d for d in dispensers if d.status_key == status]


def build_summary() -> dict:
    normal_count = sum(1 for d in dispensers if d.status_key == "normal")
    low_count = sum(1 for d in dispensers if d.status_key == "low")
    empty_count = sum(1 for d in dispensers if d.status_key == "empty")
    return {
        "total": len(dispensers),
        "normal_count": normal_count,
        "low_count": low_count,
        "empty_count": empty_count,
        "active_alerts": low_count + empty_count,
    }


def base_context(request: Request, **extra) -> dict:
    ctx = {
        "request": request,
        "user": user,
        "summary": build_summary(),
        "dispensers": dispensers,
    }
    ctx.update(extra)
    return ctx


# Page Routes

@app.get("/")
async def root():
    return RedirectResponse(url="/dispensers")


@app.get("/dispensers", response_class=HTMLResponse)
async def dispensers_page(request: Request, status: str = "all"):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context=base_context(
            request,
            filtered_dispensers=filter_dispensers(status),
            active_filter=status,
            toast=None,
        ),
    )


@app.get("/alerts", response_class=HTMLResponse)
async def alerts_page(request: Request, dispenser_id: Optional[str] = None):
    alert_dispensers = [d for d in dispensers if d.status_key in ("low", "empty")]
    open_reports = [r for r in reports if not r.resolved]
    return templates.TemplateResponse(
        request=request,
        name="alerts.html",
        context=base_context(
            request,
            alert_dispensers=alert_dispensers,
            open_reports=open_reports,
            selected_dispenser_id=dispenser_id or "",
            toast=None,
        ),
    )


@app.get("/rewards", response_class=HTMLResponse)
async def rewards_page(request: Request):
    plastic_grams_saved = user.bottles_saved * 12
    co2_grams_saved = user.bottles_saved * 82
    next_tier_points = ((user.points // 100) + 1) * 100
    progress_pct = int(((user.points % 100) / 100) * 100)

    return templates.TemplateResponse(
        request=request,
        name="rewards.html",
        context=base_context(
            request,
            activities=activities,
            plastic_grams_saved=plastic_grams_saved,
            co2_grams_saved=co2_grams_saved,
            next_tier_points=next_tier_points,
            progress_pct=progress_pct,
        ),
    )


# HTMX / API Actions

@app.post("/api/dispensers/{dispenser_id}/simulate", response_class=HTMLResponse)
async def simulate_water_level(
    request: Request,
    dispenser_id: str,
    level: int,
    status: str = "all",
):
    d = get_dispenser(dispenser_id)
    d.water_level = max(0, min(100, level))
    d.reported_status = None
    d.last_updated = now_str()

    toast = f"Demo Simulation: {d.name} set to {d.water_level}% ({d.status_label})."
    return templates.TemplateResponse(
        request=request,
        name="partials/dispenser_cards.html",
        context=base_context(
            request,
            filtered_dispensers=filter_dispensers(status),
            active_filter=status,
            toast=toast,
            oob=True,
        ),
    )


@app.post("/api/dispensers/{dispenser_id}/refill", response_class=HTMLResponse)
async def refill_checkin(
    request: Request,
    dispenser_id: str,
    status: str = "all",
):
    d = get_dispenser(dispenser_id)
    if d.status_key == "empty":
        toast = f"{d.name} is currently empty or out of service."
    else:
        d.water_level = max(0, d.water_level - 2)
        d.last_updated = now_str()
        user.points += 5
        user.bottles_saved += 1
        user.refill_count += 1
        activities.insert(
            0,
            ActivityLog(
                id=f"act-{uuid.uuid4().hex[:6]}",
                action=f"Refill Check-in ({d.name})",
                points=5,
                timestamp=now_str(),
            ),
        )
        toast = f"+5 pts! Refill checked in at {d.name}. 1 plastic bottle saved."

    return templates.TemplateResponse(
        request=request,
        name="partials/dispenser_cards.html",
        context=base_context(
            request,
            filtered_dispensers=filter_dispensers(status),
            active_filter=status,
            toast=toast,
            oob=True,
        ),
    )


@app.post("/api/reports", response_class=HTMLResponse)
async def submit_report(
    request: Request,
    dispenser_id: str = Form(...),
    issue_type: IssueType = Form(...),
    notes: str = Form(""),
):
    d = get_dispenser(dispenser_id)

    if issue_type == "Empty":
        d.reported_status = "Reported / Pending Check"
        d.water_level = 0
    elif issue_type == "Slow Flow":
        d.reported_status = "Slow Flow / Pending Check"
    else:
        d.reported_status = "Leak / Pending Check"

    d.last_updated = now_str()

    new_report = Report(
        id=f"rep-{uuid.uuid4().hex[:6]}",
        dispenser_id=d.id,
        dispenser_name=d.name,
        location=f"{d.location} - {d.floor}",
        issue_type=issue_type,
        notes=notes.strip(),
        timestamp=now_str(),
        resolved=False,
    )
    reports.insert(0, new_report)

    user.points += 10
    user.reports_submitted += 1
    activities.insert(
        0,
        ActivityLog(
            id=f"act-{uuid.uuid4().hex[:6]}",
            action=f"Reported {issue_type} ({d.name})",
            points=10,
            timestamp=now_str(),
        ),
    )

    alert_dispensers = [item for item in dispensers if item.status_key in ("low", "empty")]
    open_reports = [r for r in reports if not r.resolved]
    toast = f"Report submitted for {d.name}! You earned +10 pts."

    return templates.TemplateResponse(
        request=request,
        name="partials/alerts_section.html",
        context=base_context(
            request,
            alert_dispensers=alert_dispensers,
            open_reports=open_reports,
            selected_dispenser_id="",
            toast=toast,
            oob=True,
        ),
    )


@app.post("/api/reports/{report_id}/resolve", response_class=HTMLResponse)
async def resolve_report(request: Request, report_id: str):
    target_report = next((r for r in reports if r.id == report_id), None)
    if not target_report:
        raise HTTPException(status_code=404, detail="Report not found")

    for r in reports:
        if r.dispenser_id == target_report.dispenser_id:
            r.resolved = True

    d = get_dispenser(target_report.dispenser_id)
    d.reported_status = None
    d.water_level = 100
    d.last_updated = now_str()

    alert_dispensers = [item for item in dispensers if item.status_key in ("low", "empty")]
    open_reports = [r for r in reports if not r.resolved]
    toast = f"Resolved report & refilled {d.name} to 100%."

    return templates.TemplateResponse(
        request=request,
        name="partials/alerts_section.html",
        context=base_context(
            request,
            alert_dispensers=alert_dispensers,
            open_reports=open_reports,
            selected_dispenser_id="",
            toast=toast,
            oob=True,
        ),
    )


@app.post("/api/demo/reset")
async def reset_demo():
    global dispensers, reports, user, activities
    dispensers = create_initial_dispensers()
    reports = create_initial_reports()
    user = create_initial_user()
    activities = create_initial_activities()
    return Response(status_code=200, headers={"HX-Redirect": "/dispensers"})


# Optional JSON API for hardware/Blynk integration
@app.get("/api/dispensers")
async def get_dispensers_json():
    return {
        "dispensers": [d.model_dump() for d in dispensers],
        "summary": build_summary(),
        "user": user.model_dump(),
    }