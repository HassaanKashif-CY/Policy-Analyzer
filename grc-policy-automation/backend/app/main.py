# main.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
import fitz  # PyMuPDF
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import os
import uuid
from typing import Dict

app = FastAPI(title="GRC Policy Automation", version="1.0.0")

# --- Base directories (absolute, safe) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploaded_policies")
UPDATED_DIR = os.path.join(BASE_DIR, "updated_policies")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(UPDATED_DIR, exist_ok=True)

# --- Controls & boilerplate mapping (expand as needed) ---
controls = {
    "data_retention": {
        "requirement": "Organization must define a data retention and deletion schedule.",
        "boilerplate": (
            "Data Retention and Deletion:\n"
            "HBK Pvt. Ltd. will retain personal data only for as long as necessary for the purposes "
            "for which it was collected, and in accordance with legal and regulatory requirements. "
            "Records that are no longer required will be securely deleted or anonymized. The retention "
            "schedules are documented and approved by the DPO."
        ),
    },
    "incident_response": {
        "requirement": "Organization must have an incident response plan.",
        "boilerplate": (
            "Incident Response:\n"
            "HBK Pvt. Ltd. maintains an Incident Response Plan (IRP) to detect, contain, eradicate, "
            "and recover from security incidents. The IRP defines roles (including the DPO and IT lead), "
            "reporting timelines, communication channels and post-incident review processes. All staff "
            "must report suspected incidents immediately."
        ),
    },
    "encryption": {
        "requirement": "Sensitive data must be encrypted at rest and in transit.",
        "boilerplate": (
            "Encryption:\n"
            "Sensitive data in transit must be protected using industry-standard TLS. Sensitive data at rest "
            "must be encrypted using approved algorithms such as AES-256. Encryption keys must be managed "
            "via an approved key management system with access controls and regular rotation."
        ),
    },
    "access_control": {
        "requirement": "Access to systems must be role-based and regularly reviewed.",
        "boilerplate": (
            "Access Control:\n"
            "Access to systems and data is granted on a least-privilege, role-based basis. User access must "
            "be approved by the business owner and reviewed at least quarterly. Privileged accounts are "
            "restricted and audited."
        ),
    },
    "third_party": {
        "requirement": "Third-party risk management practices must be documented.",
        "boilerplate": (
            "Third-Party Risk Management:\n"
            "All third parties that process personal data must sign contracts containing data protection clauses. "
            "Vendors undergo due diligence, periodic reviews, and are monitored for compliance with security and privacy "
            "requirements."
        ),
    },
}

# --- PDF extraction (robust) ---
def extract_text_from_pdf(file: UploadFile) -> str:
    try:
        file_bytes = awaitable_read(file)
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text_parts = []
        for page in doc:
            # get_text("text") is reliable; fallback to get_text() if needed
            text_parts.append(page.get_text("text") or page.get_text())
        doc.close()
        return "\n".join(text_parts).strip()
    except Exception as e:
        raise RuntimeError(f"PDF extraction failed: {e}")

# helper to read UploadFile bytes safely (sync)
def awaitable_read(upfile: UploadFile) -> bytes:
    """
    Reads contents from UploadFile.file in a safe synchronous way.
    (FastAPI's UploadFile.file.read() may be used directly)
    """
    try:
        # Ensure file pointer at start
        upfile.file.seek(0)
    except Exception:
        pass
    data = upfile.file.read()
    try:
        upfile.file.seek(0)
    except Exception:
        pass
    return data

# --- Simple (but improved) gap detection ---
def detect_gaps(policy_text: str) -> Dict[str, dict]:
    """
    Detects which controls are covered. This uses:
      - exact keyword variations (control key, control words)
      - simple normalized matching (lowercase, punctuation-insensitive)
    This is intentionally simple/fast; you can later replace with semantic embeddings.
    """
    normalized = policy_text.lower()
    gaps = {}
    for key, info in controls.items():
        req = info["requirement"]
        # build a small set of keywords to check
        tokens = set()
        for t in (key, key.replace("_", " "), req):
            for word in str(t).lower().split():
                tokens.add(word.strip(".,;:()[]{}"))
        # Count token hits in text
        hits = sum(1 for token in tokens if token and token in normalized)
        # threshold: if we found >=2 different relevant tokens -> consider covered
        covered = hits >= 2
        gaps[key] = {"requirement": req, "gap": not covered, "hits": hits}
    return gaps

# --- Build updated policy text (original + injected boilerplate for true gaps) ---
def build_gap_filled_policy_text(original_text: str, gaps: Dict[str, dict]) -> str:
    """
    Insert missing boilerplate sections *after* the relevant heading if we can find it,
    otherwise append them neatly at the end under 'Added Sections'.
    The function preserves the original order and style as much as possible.
    """
    lines = original_text.splitlines()
    normalized_lines = [ln.strip().lower() for ln in lines]
    inserted_keys = []

    # attempt to place boilerplate after likely headings
    for key, details in gaps.items():
        if details["gap"]:
            bp = controls[key]["boilerplate"]
            # try to find a matching heading line
            heading_tokens = key.replace("_", " ").split()
            placed = False
            for i, ln in enumerate(normalized_lines):
                # if one of heading tokens present and line short -> treat as heading
                if any(tok in ln for tok in heading_tokens) and len(lines[i]) < 60:
                    # insert after this line (preserve spacing)
                    insert_at = i + 1
                    lines.insert(insert_at, "")  # blank line
                    lines.insert(insert_at + 1, bp)
                    normalized_lines.insert(insert_at, "")
                    normalized_lines.insert(insert_at + 1, bp.lower())
                    placed = True
                    break
            if not placed:
                # will append later
                inserted_keys.append(key)

    # Append remaining boilerplates under a clear section
    if inserted_keys:
        lines.append("")
        lines.append("Added Sections (to cover detected gaps):")
        for key in inserted_keys:
            lines.append("")
            lines.append(controls[key]["boilerplate"])

    return "\n".join(lines)

# --- PDF generator (from final text) ---
def save_text_as_pdf(text: str, filename_prefix: str = "updated_policy") -> str:
    file_id = uuid.uuid4().hex[:8]
    filename = f"{filename_prefix}_{file_id}.pdf"
    out_path = os.path.join(UPDATED_DIR, filename)

    c = canvas.Canvas(out_path, pagesize=A4)
    width, height = A4
    margin_x = 40
    y = height - 50
    c.setFont("Helvetica-Bold", 14)
    # Title (first line or generic)
    first_line = text.splitlines()[0] if text.splitlines() else "Updated Policy"
    c.drawString(margin_x, y, first_line)
    y -= 30
    c.setFont("Helvetica", 11)

    for raw_line in text.splitlines()[1:]:
        # Make sure long text wraps: simple manual wrap
        if not raw_line:
            y -= 12
        else:
            words = raw_line.split()
            line = ""
            for w in words:
                test_line = f"{line} {w}".strip()
                # approx width: 95 chars per line at 11pt on A4 margin
                if len(test_line) > 95:
                    c.drawString(margin_x, y, line)
                    y -= 14
                    line = w
                    if y < 60:
                        c.showPage()
                        y = height - 50
                        c.setFont("Helvetica", 11)
                else:
                    line = test_line
            if line:
                c.drawString(margin_x, y, line)
                y -= 14
                if y < 60:
                    c.showPage()
                    y = height - 50
                    c.setFont("Helvetica", 11)
    c.save()
    # log path
    print(f"[INFO] Saved updated PDF: {out_path}")
    return out_path

# --- Routes ---
@app.get("/")
def health_check():
    return {"status": "ok"}

@app.post("/upload")
async def upload_policy(file: UploadFile = File(...)):
    """
    Uploads a PDF policy, extracts text, detects gaps, builds a gap-filled policy text,
    optionally generates a downloadable PDF, and returns JSON with the results.
    """
    try:
        # 1) Save original upload (optional; helpful for tracing)
        original_filename = file.filename or f"upload_{uuid.uuid4().hex[:6]}.pdf"
        saved_path = os.path.join(UPLOAD_DIR, original_filename)
        with open(saved_path, "wb") as f:
            f.write(awaitable_read(file))
        print(f"[INFO] Saved uploaded file to {saved_path}")

        # 2) Extract text
        policy_text = extract_text_from_pdf(file)
        if not policy_text:
            policy_text = ""

        # 3) Detect gaps
        gaps = detect_gaps(policy_text)

        # 4) Build updated policy text (original + injected boilerplates for true gaps)
        updated_policy_text = build_gap_filled_policy_text(policy_text, gaps)

        # 5) Try to save updated_policy_text as PDF (optional). If fails, we still return JSON.
        download_url = None
        try:
            pdf_path = save_text_as_pdf(updated_policy_text)
            download_url = f"/download/{os.path.basename(pdf_path)}"
        except Exception as e:
            print(f"[WARN] PDF generation failed: {e}")
            download_url = None

        # 6) Return JSON containing both original extracted text, gaps, and optional download link
        response = {
            "message": "Policy analyzed successfully",
            "policy_text": policy_text,
            "gaps": {k: {"requirement": v["requirement"], "gap": v["gap"], "hits": v["hits"]} for k, v in gaps.items()},
        }
        if download_url:
            response["download_url"] = download_url

        return response

    except Exception as exc:
        # return error info (do not crash)
        print(f"[ERROR] upload processing failed: {exc}")
        return JSONResponse(status_code=500, content={"error": str(exc)})

@app.get("/download/{filename}")
async def download_file(filename: str):
    file_path = os.path.join(UPDATED_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
    return FileResponse(file_path, media_type="application/pdf", filename=filename)
