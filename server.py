"""Kore Logistics - SAM.gov MCP server (FastMCP, streamable-http at /mcp)."""
import os
from datetime import date, timedelta
import httpx
from fastmcp import FastMCP
from starlette.responses import JSONResponse

OPPS = "https://api.sam.gov/opportunities/v2/search"
DESC = "https://api.sam.gov/opportunities/v1/noticedesc"
ENTITY = "https://api.sam.gov/entity-information/v3/entities"

mcp = FastMCP("kore-samgov")


def _key():
    return (os.environ.get("SAM_GOV_API_KEY", "")
            or os.environ.get("SAM_API_KEY", ""))


def _mmddyyyy(d: date) -> str:
    return d.strftime("%m/%d/%Y")


def _get(url: str, params: dict) -> dict:
    if not _key():
        return {"error": "SAM_GOV_API_KEY is not set in Railway service variables."}
    clean = {k: v for k, v in params.items() if v not in ("", None)}
    clean["api_key"] = _key()
    try:
        r = httpx.get(url, params=clean, timeout=60)
        if r.status_code != 200:
            return {"error": f"HTTP {r.status_code}", "body": r.text[:2000]}
        try:
            return r.json()
        except Exception:
            return {"text": r.text[:20000]}
    except Exception as e:
        return {"error": str(e)}


@mcp.tool
def sam_search_opportunities(title: str = "", solnum: str = "", noticeid: str = "",
                             ncode: str = "", ccode: str = "", state: str = "",
                             ptype: str = "o,k", type_of_set_aside: str = "",
                             organization_name: str = "", posted_from: str = "",
                             posted_to: str = "", rdlfrom: str = "", rdlto: str = "",
                             limit: int = 10, offset: int = 0) -> dict:
    """Search SAM.gov opportunities (official api.sam.gov v2). posted_from/posted_to
    (MM/DD/YYYY) default to the last 7 days; max window 1 year. ptype: o=Solicitation,
    k=Combined Synopsis, p=Presolicitation, r=Sources Sought, a=Award. ncode = one
    NAICS. type_of_set_aside = one of SDVOSBC, SDVOSBS, SBA, SBP, 8A, HZC, WOSB, VSA."""
    if not posted_from or not posted_to:
        today = date.today()
        posted_from = posted_from or _mmddyyyy(today - timedelta(days=7))
        posted_to = posted_to or _mmddyyyy(today)
    return _get(OPPS, {
        "title": title, "solnum": solnum, "noticeid": noticeid, "ncode": ncode,
        "ccode": ccode, "state": state, "ptype": ptype,
        "typeOfSetAside": type_of_set_aside, "organizationName": organization_name,
        "postedFrom": posted_from, "postedTo": posted_to,
        "rdlfrom": rdlfrom, "rdlto": rdlto, "limit": limit, "offset": offset,
    })


@mcp.tool
def sam_get_description(noticeid: str) -> dict:
    """Get the full narrative description/synopsis body for one notice by noticeId.
    Often carries the real due date, site visit details, and scope."""
    return _get(DESC, {"noticeid": noticeid})


@mcp.tool
def sam_get_entity(uei: str = "", cage_code: str = "",
                   legal_business_name: str = "", registration_status: str = "",
                   page: int = 0, size: int = 10) -> dict:
    """SAM.gov Entity Management API v3 - verify a contractor's SAM registration by
    UEI, CAGE code, or legal business name. Returns registration, expiration,
    certifications."""
    return _get(ENTITY, {
        "ueiSAM": uei, "cageCode": cage_code,
        "legalBusinessName": legal_business_name,
        "registrationStatus": registration_status,
        "page": page, "size": size,
    })


@mcp.custom_route("/", methods=["GET"])
async def root(request):
    return JSONResponse({"status": "ok", "server": "kore-samgov-mcp",
                         "mcp_endpoint": "/mcp", "key_present": bool(_key())})


@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    return JSONResponse({"status": "ok", "key_present": bool(_key())})


app = mcp.http_app(stateless_http=True)
