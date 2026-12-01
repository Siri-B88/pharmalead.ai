import csv
import io
import zipfile

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File
)

from openpyxl import load_workbook
from pydantic import ValidationError
from sqlalchemy.orm import Session

from database import get_db
from models import Lead, User
from schemas import LeadCreate
from permissions import require_roles
from ai_engine.lead_enrichment import enrich_lead
from ai_engine.lead_qualification import qualify_lead

router = APIRouter(
    prefix="/integrations/bulk",
    tags=["Bulk Lead Capture"]
)


MAX_FILE_SIZE = 2 * 1024 * 1024
MAX_ROWS = 500

ALLOWED_COLUMNS = {
    "company_name",
    "contact_name",
    "email",
    "phone",
    "customer_type",
    "city",
    "state",
    "specialty",
    "product_interest",
    "estimated_value",
    "purchase_intent",
    "engagement_level",
    "notes"
}


# Validate spreadsheet rows

def read_rows(rows):

    iterator = iter(rows)
    first_row = next(iterator, None)

    if not first_row:
        raise ValueError("Spreadsheet is empty")

    headers = [
        str(value or "").strip().lower()
        for value in first_row
    ]

    if len(headers) != len(set(headers)):
        raise ValueError("Duplicate column names")

    if "company_name" not in headers:
        raise ValueError("company_name column is required")

    if set(headers) - ALLOWED_COLUMNS:
        raise ValueError("Unsupported column names")

    records = []

    for row_number, row in enumerate(iterator, start=2):

        if row_number > MAX_ROWS + 1:
            raise ValueError("Maximum 500 rows allowed")

        if all(
            value is None or str(value).strip() == ""
            for value in row
        ):
            continue

        if len(row) != len(headers):
            raise ValueError(
                f"Invalid column count at row {row_number}"
            )

        records.append(
            (row_number, dict(zip(headers, row)))
        )

    return records


# Read CSV file

def read_csv(content):

    text = content.decode("utf-8-sig")

    reader = csv.reader(
        io.StringIO(text),
        strict=True
    )

    return read_rows(reader)


# Read Excel file

def read_excel(content):

    with zipfile.ZipFile(io.BytesIO(content)) as archive:

        total_size = sum(
            item.file_size
            for item in archive.infolist()
        )

        if total_size > 20 * 1024 * 1024:
            raise ValueError("Excel file is too large")

    workbook = load_workbook(
        io.BytesIO(content),
        read_only=True,
        data_only=False,
        keep_links=False
    )

    try:

        sheet = workbook.active

        if sheet is None:
            raise ValueError("No worksheet found")

        if (
            sheet.max_column
            and sheet.max_column > len(ALLOWED_COLUMNS)
        ):
            raise ValueError("Too many columns")

        def excel_rows():

            for row in sheet.iter_rows(
                max_row=MAX_ROWS + 2,
                max_col=min(
                    sheet.max_column or len(ALLOWED_COLUMNS) + 1,
                    len(ALLOWED_COLUMNS) + 1
                )
            ):

                if any(
                    cell.data_type == "f"
                    for cell in row
                ):
                    raise ValueError(
                        "Excel formulas are not supported"
                    )

                yield [cell.value for cell in row]

        # Reject oversized worksheets
        if sheet.max_row and sheet.max_row > MAX_ROWS + 1:
            raise ValueError("Maximum 500 rows allowed")

        return read_rows(
            row for row in excel_rows()
            if any(value is not None for value in row)
        )

    finally:

        workbook.close()


# Prepare and validate customer information

def prepare_lead(record):

    payload = {}

    for key, value in record.items():

        if value is None:
            continue

        value = str(value).strip()

        if value:
            payload[key] = value

    payload.setdefault("customer_type", "Other")

    payload["product_interest"] = [
        item.strip()
        for item in payload.get(
            "product_interest", ""
        ).split(",")
        if item.strip()
    ]

    payload["source"] = "csv"

    return LeadCreate(**payload)


# Bulk upload endpoint

@router.post("/upload", status_code=201)
def upload_leads(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    manager: User = Depends(
        require_roles("manager")
    )
):

    filename = file.filename or ""
    extension = Path(filename).suffix.lower()

    if extension not in (".csv", ".xlsx"):

        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported"
        )

    content = file.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 2 MB"
        )

    try:

        if extension == ".csv":
            records = read_csv(content)

        else:
            records = read_excel(content)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Unable to read spreadsheet"
        )

    if not records:

        raise HTTPException(
            status_code=400,
            detail="No customer records found"
        )

    valid_leads = []
    errors = []

    # Validate and enrich each lead

    for row_number, record in records:

        try:

            data = prepare_lead(record)

            lead = Lead(
                **data.model_dump(),
                organization_id=manager.organization_id,
                created_by=manager.id,
                consent_status="unknown",
                status="new"
            )

            enrich_lead(lead)
            qualify_lead(lead)

            valid_leads.append(lead)

        except ValidationError as error:

            errors.append({
                "row": row_number,
                "fields": [
                    {
                        "field": ".".join(
                            str(part)
                            for part in item["loc"]
                        ),
                        "message": item["msg"]
                    }
                    for item in error.errors()
                ]
            })

    # Reject entire batch if any record is invalid

    if errors:

        raise HTTPException(
            status_code=422,
            detail={
                "message": "Spreadsheet validation failed",
                "imported": 0,
                "errors": errors
            }
        )

    enriched_count = sum(
        lead.status == "enriched"
        for lead in valid_leads
    )

    # Save leads in PostgreSQL

    try:

        db.add_all(valid_leads)
        db.commit()

    except Exception:

        db.rollback()
        raise

    return {
        "message": "Bulk lead capture successful",
        "total_records": len(records),
        "imported": len(valid_leads),
        "enriched": enriched_count,
        "failed": 0,
        "file_type": extension
    }