# Backend Take‑Home Assignment — Hospital Mini‑Backend (Python + AWS)

**Timebox (recommended):** ~8–12 hours of focused work  
**Primary goal:** Build a minimal-yet-realistic backend for a hospital to let *patients* log in and retrieve their personal record, and to let an *admin* view aggregates via a simple dashboard.

---

## ✅ Scope & Success Criteria

You will deliver:

1. **Functional backend** deployed via **AWS SAM** that uses:
   - **AWS Cognito** (User Pool) for authentication (patients + one admin group)
   - **API Gateway (HTTP API)** as the public entry point
   - **Lambda (Python 3.11+)** for application logic
   - **DynamoDB** for storing patient records
   - **S3** to host a simple static **Admin Dashboard** (HTML/JS) that calls admin APIs
2. **Seed scripts** (Python) to:
   - Create **fake Cognito users** (patients) and set temporary passwords
   - Populate **DynamoDB** with fake patient records
3. **Documentation** (README) explaining how to build, deploy, test, and tear down.
4. **Slide presentation (PDF or PPTX)** summarizing:
   - Architecture (with a concise diagram)
   - Screenshots of important code parts (handlers, SAM template snippets)
   - Example JSON dictionaries retrieved via the API (patient view)
   - Screenshot of the S3‑hosted dashboard with aggregate stats
   - Notes on security/threat model & trade‑offs
5. **Public GitHub repository** containing all code and docs.

> **Evaluation** focuses on correctness, clarity, security, code quality, tests, and completeness of documentation.

---

## 🧱 Functional Requirements

### 1) Patient Authentication & Self‑Service API

- Patients **sign in with Cognito** (User Pool).
- Authenticated patients can call: `GET /patient/me`
  - Returns the patient's record from DynamoDB keyed by their `sub` (Cognito user ID).
  - JSON shape:

    ```json
    {
      "patient_id": "cognito-sub-uuid",
      "name": "Jane Doe",
      "sex": "F",
      "date_of_birth": "1982-03-21",
      "bmi": 22.4,
      "medications": ["lisinopril 10 mg"],
      "diseases": ["hypertension"]
    }
    ```

- **Authorization**: Patients can only access **their** record. Enforce by matching the JWT `sub` claim to the DynamoDB `patient_id` partition key.

### 2) Admin API (Aggregations)

- Create an **Admin** Cognito group; only users in this group can call admin endpoints.
- Provide at least these endpoints:

  - `GET /admin/metrics/overview`
    - Returns aggregate stats: total patients, average BMI, counts per disease (top 10), counts per sex, average age.
  - `GET /admin/metrics/diseases`
    - Returns histogram (disease → count).
  - `GET /admin/metrics/medications`
    - Returns histogram (medication → count).

- **Authorization**: Enforce via **Cognito groups** claim (e.g., `cognito:groups` includes `Admin`).

### 3) Admin Dashboard (Static, in S3)

- Build a **simple single-page dashboard** (plain HTML + JavaScript is fine) hosted in **S3 static site** (public or with Cognito‑based access—your call, but **document the choice**).
- The dashboard should:
  - Call the admin endpoints and visualize:
    - Total patients
    - Avg BMI
    - Top diseases (bar chart)
    - Counts by sex (bar or pie)
  - Provide a small **filter** (e.g., by min/max age or substring search for a disease) that updates the charts by calling the API with query params (you may implement filter server‑side or in‑browser; document your approach).
- You may use a lightweight charting library (e.g., Chart.js) directly in the static page.

---

## 🗄️ Data Model (DynamoDB)

- **Table**: `PatientRecords`
  - **PK**: `patient_id` (string, Cognito `sub`)
  - **Attributes**:
    - `name` (string)
    - `sex` (string, one of `M`, `F`, `X`)
    - `date_of_birth` (string ISO date, `YYYY-MM-DD`)
    - `bmi` (number)
    - `medications` (list of strings)
    - `diseases` (list of strings)

> Tip: Use a **single‑table** design for simplicity. If you add any GSIs (e.g., by disease), justify in the README.

---

## 🔐 Authentication & Authorization

- **Cognito User Pool** with two groups:
  - `Patients` (default for created users)
  - `Admin` (manually add one admin user or via a script)
- **HTTP API** authorizer:
  - JWT authorizer verifying tokens from your User Pool
- **Access control** inside Lambdas:
  - Patient endpoints: require token `sub` equals `patient_id`
  - Admin endpoints: require `cognito:groups` contains `Admin`

---

## 🧪 Seed & Utility Scripts (Python)

Provide a `scripts/` directory with:

1. `seed_cognito_users.py`
   - Creates N fake patient users in the User Pool.
   - Attributes to set: `name`, `gender` (optional), `birthdate` (as `YYYY-MM-DD`), plus any custom attributes you want.
   - Output a CSV mapping: `email, temporary_password, sub`.

2. `seed_dynamodb_records.py`
   - Reads the CSV above (for `sub`) and writes patient items into DynamoDB with consistent `patient_id`.
   - Use a deterministic or random fake generator (e.g., `faker`).
   - Populate realistic medication/disease lists; ensure variability.

3. `make_admin_user.py`
   - Creates or promotes one user to the `Admin` group; outputs credentials or instructions for SRP sign‑in.

> All scripts should be idempotent where possible, with a `--dry-run` option.

---

## 🧰 Endpoints (Minimum)

| Method | Path                     | Auth    | Purpose                             |
|-------:|--------------------------|---------|-------------------------------------|
| GET    | `/health`                | None    | Liveness check                      |
| GET    | `/patient/me`            | JWT     | Return the caller's patient record  |
| GET    | `/admin/metrics/overview`| Admin   | Summary stats                       |
| GET    | `/admin/metrics/diseases`| Admin   | Histogram of diseases               |
| GET    | `/admin/metrics/medications`| Admin| Histogram of medications            |

**Sample response** (`/admin/metrics/overview`):

```json
{
  "total_patients": 1000,
  "avg_bmi": 26.2,
  "counts_by_sex": {"M": 490, "F": 490, "X": 20},
  "avg_age_years": 45.7,
  "top_diseases": [
    {"name": "hypertension", "count": 310},
    {"name": "type 2 diabetes", "count": 190}
  ]
}
```

> You may compute aggregates on the fly in Lambda (scan + reduce for the assignment scale) or pre‑compute/cached; document your choice.

---

## 🏗️ Architecture & Deployment (AWS SAM)

### Minimal SAM resources (guideline)

- `AWS::Cognito::UserPool` and `UserPoolClient`
- `AWS::DynamoDB::Table` (on‑demand or provisioned)
- `AWS::S3::Bucket` (for static dashboard hosting)
- `AWS::Serverless::HttpApi` with JWT Authorizer tied to your User Pool
- `AWS::Serverless::Function` Lambdas:
  - `GetPatientMeFunction`
  - `GetAdminMetricsOverviewFunction`
  - `GetAdminMetricsDiseasesFunction`
  - `GetAdminMetricsMedicationsFunction`
  - (Optional) `HealthFunction`
- **IAM Policies** least‑privilege to allow:
  - Patient lambdas: `dynamodb:GetItem` on `PatientRecords`
  - Admin lambdas: `dynamodb:Scan` / `Query` on `PatientRecords`
  - Scripts will use AWS SDK creds from your workstation
- **Outputs**: export:
  - API base URL
  - User Pool ID and Client ID
  - Dashboard Bucket Website URL

### Project layout (suggested)

```
/hospital-backend/
  README.md
  template.yaml
  src/
    handlers/
      patient_me.py
      admin_overview.py
      admin_diseases.py
      admin_medications.py
      health.py
    lib/
      auth.py        # token parsing, group checks
      db.py          # DynamoDB access
      models.py      # Pydantic (optional) for validation
  dashboard/
    index.html       # static S3 site (fetch() admin APIs)
  scripts/
    seed_cognito_users.py
    seed_dynamodb_records.py
    make_admin_user.py
  tests/
    test_patient_me.py
    test_admin_metrics.py
```

---

## 🧱 Implementation Notes

- **Language**: Python 3.11+; package with SAM (`sam build`) and deploy (`sam deploy --guided`).
- **Local testing**: Use `sam local start-api` for iteration; include sample JWTs in README for local testing or use Cognito hosted UI + Postman.
- **Validation**: Use Pydantic or dataclasses to validate/serialize responses.
- **Error handling**: Return proper HTTP codes (401/403/404/500) and JSON error bodies.
- **CORS**: Enable CORS on HTTP API for the S3 dashboard origin.
- **Infra config**: Make deployment parameters overridable via `samconfig.toml` or `--parameter-overrides`.
- **Least privilege**: keep IAM policies scoped to the table ARN and actions needed.

---

## 🔎 Testing

- **Unit tests** for handlers:
  - Patient only gets their own record.
  - Admin endpoints reject non‑admin.
  - Aggregation logic correctness with small fixtures.
- **Integration smoke tests**:
  - After deploy, run a script to call `/health`, `/patient/me` (with a real token), and one admin endpoint (with admin token).

---

## 🔐 Security & Compliance (Brief)

- This assignment uses **fake data only**; never upload real PHI.
- Ensure tokens are validated (issuer, audience, expiration).
- Consider common threats (IDOR, overly broad IAM, S3 public access) and document mitigations in README.
- If you use a public S3 website, avoid embedding long‑lived secrets in JS; prefer Cognito‑based auth or ensure the admin API is protected by JWT regardless.

---

## 📊 Dashboard Requirements (S3)

- Single HTML file (`dashboard/index.html`) that:
  - Provides a simple sign‑in flow (Doc the approach: either use Cognito Hosted UI + code flow or paste a JWT manually during review).
  - Calls admin APIs and renders:
    - KPIs: total patients, avg BMI, avg age
    - Bar chart: top diseases (limit 10)
    - Pie/Bar: counts by sex
  - Includes **one filter** (e.g., min/max age) that updates the charts.

---

## 📦 Deliverables Checklist

- [ ] Public GitHub repository with all code
- [ ] `template.yaml` (SAM) and clear deploy commands
- [ ] Seed scripts and sample `.env.example`
- [ ] README with setup, deploy, test, and teardown steps
- [ ] Working HTTP API endpoints protected by Cognito
- [ ] S3‑hosted dashboard hitting admin APIs
- [ ] **Slides** (`slides.pdf` or `.pptx`) with:
  - Architecture diagram
  - Code + API screenshots (handlers, SAM pieces)
  - Example patient JSON response from `/patient/me`
  - Dashboard screenshot

---

## 🧠 Rubric (What we look for)

- **Correctness & completeness** (40%)
- **Security posture & least privilege** (15%)
- **Code quality & structure** (15%)
- **Documentation & DX** (15%)
- **Testing** (10%)
- **Operational thinking** (5%) — parameters, logs, error reporting

---

## 🧩 Stretch Goals (Optional)

- **Pagination/caching** for large scans
- **CI** (GitHub Actions) with `sam validate`, `pytest`, and lint
- **Custom domain** + HTTPS for the API
- **Pre‑sign CloudFront** in front of S3 dashboard
- **Parameter Store/Secrets Manager** for config
- **Automated teardown** script

---

## 📝 Submission

- Share the **GitHub repo URL** and a link to the **slides**.
- Include a short note with any deviations/trade‑offs.

Good luck — we’re excited to review your solution!