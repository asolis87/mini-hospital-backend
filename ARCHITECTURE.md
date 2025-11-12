# 🏗️ Arquitectura del Sistema

## Diagrama de Arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                         USUARIOS                                 │
│                                                                  │
│  ┌──────────┐                            ┌──────────┐           │
│  │ Paciente │                            │  Admin   │           │
│  └────┬─────┘                            └────┬─────┘           │
└───────┼──────────────────────────────────────┼──────────────────┘
        │                                      │
        │                                      │
        ▼                                      ▼
┌──────────────────────────────────────────────────────────────────┐
│                    COGNITO USER POOL                              │
│                                                                   │
│  ┌─────────────┐              ┌─────────────┐                   │
│  │   Patients  │              │    Admin    │                   │
│  │    Group    │              │    Group    │                   │
│  └─────────────┘              └─────────────┘                   │
│                                                                   │
│  Emite JWT Tokens con:                                          │
│  - sub (user ID)                                                │
│  - cognito:groups                                               │
│  - email, name, etc.                                            │
└───────────────────────────┬───────────────────────────────────────┘
                            │
                            │ JWT Token
                            │
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                  API GATEWAY (HTTP API)                          │
│                                                                   │
│  JWT Authorizer (automático)                                    │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  Routes:                                                    │ │
│  │  • GET  /health                    [Public]                │ │
│  │  • GET  /patient/me                [JWT Required]          │ │
│  │  • GET  /admin/metrics/overview    [Admin JWT]             │ │
│  │  • GET  /admin/metrics/diseases    [Admin JWT]             │ │
│  │  • GET  /admin/metrics/medications [Admin JWT]             │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  CORS: Dashboard origin, localhost                              │
└───────────┬───────────────────────────────┬──────────────────────┘
            │                               │
            │                               │
            ▼                               ▼
┌─────────────────────┐         ┌─────────────────────────┐
│   LAMBDA FUNCTIONS  │         │   LAMBDA FUNCTIONS      │
│    (Patient API)    │         │     (Admin API)         │
│                     │         │                         │
│ • HealthFunction    │         │ • AdminOverview         │
│ • GetPatientMe      │         │ • AdminDiseases         │
│                     │         │ • AdminMedications      │
│                     │         │                         │
│ Verifica:           │         │ Verifica:               │
│ - JWT sub match     │         │ - Admin group presence  │
│   patient_id        │         │                         │
└──────────┬──────────┘         └────────┬────────────────┘
           │                             │
           │                             │
           │      ┌──────────────────────┘
           │      │
           │      │ DynamoDB SDK
           │      │ (GetItem / Scan)
           ▼      ▼
┌──────────────────────────────────────────────────────────────────┐
│                       DYNAMODB TABLE                              │
│                    PatientRecords                                 │
│                                                                   │
│  Partition Key: patient_id (String)                              │
│                                                                   │
│  Attributes:                                                      │
│  • patient_id (PK) - Cognito sub                                │
│  • name                                                          │
│  • sex (M/F/X)                                                   │
│  • date_of_birth (YYYY-MM-DD)                                   │
│  • bmi (Number)                                                  │
│  • medications (List<String>)                                    │
│  • diseases (List<String>)                                       │
│                                                                   │
│  Mode: On-Demand (auto-scaling)                                 │
│  Encryption: SSE enabled                                         │
│  Backups: Point-in-time recovery                                │
└──────────────────────────────────────────────────────────────────┘


┌──────────────────────────────────────────────────────────────────┐
│                      S3 BUCKET (Website)                          │
│                     Dashboard Hosting                             │
│                                                                   │
│  Files:                                                           │
│  • index.html  - Main dashboard SPA                              │
│  • app.js      - JavaScript application                          │
│  • error.html  - Error page                                      │
│                                                                   │
│  Configuration:                                                   │
│  • Static website hosting enabled                                │
│  • Public read access                                            │
│  • Index document: index.html                                    │
│                                                                   │
│  Dashboard calls Admin API endpoints with JWT                   │
└──────────────────────────────────────────────────────────────────┘


┌──────────────────────────────────────────────────────────────────┐
│                     CLOUDWATCH LOGS                               │
│                                                                   │
│  Log Groups (7 day retention):                                   │
│  • /aws/lambda/HealthFunction                                    │
│  • /aws/lambda/GetPatientMeFunction                              │
│  • /aws/lambda/GetAdminOverviewFunction                          │
│  • /aws/lambda/GetAdminDiseasesFunction                          │
│  • /aws/lambda/GetAdminMedicationsFunction                       │
│                                                                   │
│  X-Ray Tracing: Enabled on all Lambdas                          │
└──────────────────────────────────────────────────────────────────┘
```

## Flujo de Autenticación

### Para Pacientes

```
1. Usuario se autentica en Cognito
   ↓
2. Cognito emite JWT con:
   - sub: "patient-uuid-123"
   - cognito:groups: ["Patients"]
   ↓
3. Usuario llama GET /patient/me con JWT
   ↓
4. API Gateway valida JWT automáticamente
   ↓
5. Lambda extrae sub del JWT
   ↓
6. Lambda busca en DynamoDB: patient_id = sub
   ↓
7. Verifica que el sub del JWT == patient_id del registro
   ↓
8. Retorna registro del paciente
```

### Para Administradores

```
1. Admin se autentica en Cognito
   ↓
2. Cognito emite JWT con:
   - sub: "admin-uuid-456"
   - cognito:groups: ["Admin"]
   ↓
3. Admin llama GET /admin/metrics/overview con JWT
   ↓
4. API Gateway valida JWT automáticamente
   ↓
5. Lambda extrae cognito:groups del JWT
   ↓
6. Lambda verifica que "Admin" está en groups
   ↓
7. Lambda escanea DynamoDB y calcula agregaciones
   ↓
8. Retorna métricas agregadas
```

## Seguridad

### Capas de Seguridad

1. **API Gateway Level**
   - JWT Authorizer valida automáticamente:
     - Firma del token
     - Emisor (Cognito User Pool)
     - Audiencia (Client ID)
     - Expiración
   - Rechaza requests sin token válido (401)

2. **Lambda Level**
   - Patient endpoints:
     - Verifica que JWT sub == patient_id solicitado
     - Previene IDOR (Insecure Direct Object Reference)
   - Admin endpoints:
     - Verifica presencia de grupo "Admin" en JWT
     - Rechaza usuarios sin privilegios (403)

3. **DynamoDB Level**
   - IAM policies de least privilege:
     - Patient Lambdas: solo GetItem
     - Admin Lambdas: GetItem + Scan
   - Encriptación at rest (SSE)
   - Point-in-time recovery habilitado

4. **Transport Level**
   - HTTPS obligatorio en API Gateway
   - TLS 1.2+ únicamente

### Threat Model

| Amenaza | Mitigación |
|---------|-----------|
| **IDOR** | Validación server-side de JWT sub vs patient_id |
| **Privilege Escalation** | Verificación de grupos server-side (no confiar en cliente) |
| **Token Theft** | Tokens de corta duración (60 min), HTTPS only |
| **SQL Injection** | No aplica (DynamoDB con SDK, no SQL) |
| **XSS en Dashboard** | CSP headers (recomendado agregar) |
| **Brute Force** | Cognito advanced security mode (ENFORCED) |
| **Data Breach** | Encriptación at rest, acceso controlado por IAM |

## Escalabilidad

### Componentes Auto-Scaling

1. **Lambda**
   - Concurrencia por defecto: 1000
   - Auto-escala con demanda
   - Cold start: ~500ms (primera invocación)
   - Warm: ~50ms

2. **DynamoDB**
   - Modo: On-Demand (auto-scaling)
   - Reads: 4000 RCU/segundo (burst)
   - Writes: 4000 WCU/segundo (burst)

3. **API Gateway**
   - Default: 10,000 requests/segundo
   - Throttling configurado

### Límites Actuales

- **Patient Endpoint**: ~1000 req/seg (GetItem en DynamoDB)
- **Admin Endpoints**: ~10 req/seg (Scan completo, no optimizado)

### Optimizaciones Recomendadas (Producción)

1. **Caching**
   - API Gateway cache (5 min TTL)
   - ElastiCache para métricas admin
   - DynamoDB DAX para reads

2. **Pre-computación**
   - DynamoDB Streams → Lambda → Actualizar agregados
   - Métricas guardadas en tabla separada

3. **Pagination**
   - Implementar paginación en admin scans
   - Query params: limit, lastEvaluatedKey

4. **Indexes**
   - GSI por date_of_birth (filtros por edad)
   - GSI por diseases (queries específicas)

## Monitoreo

### Métricas Clave

1. **API Gateway**
   - Count (requests totales)
   - 4XXError, 5XXError
   - Latency (P50, P99)
   - IntegrationLatency

2. **Lambda**
   - Invocations
   - Errors, Throttles
   - Duration
   - ConcurrentExecutions

3. **DynamoDB**
   - ConsumedReadCapacityUnits
   - ConsumedWriteCapacityUnits
   - UserErrors, SystemErrors
   - SuccessfulRequestLatency

### Logs

- CloudWatch Logs con 7 días de retención
- X-Ray tracing para debugging
- Structured logging (JSON) en Lambdas

### Alarmas Recomendadas

```
- API 5XX errors > 10 en 5 minutos
- Lambda errors > 5% en 10 minutos
- Lambda duration > 25 segundos
- DynamoDB throttled requests > 0
```

## Costos Estimados

### Asumiendo 1000 pacientes, 10 admins, uso moderado:

| Servicio | Uso Mensual | Costo Aprox. |
|----------|-------------|--------------|
| Lambda | 100K invocaciones, 256MB | $0.20 |
| API Gateway | 100K requests | $0.10 |
| DynamoDB | 1000 items, 10K reads/writes | $2.50 |
| Cognito | 1010 MAU (Monthly Active Users) | $0.00* |
| S3 | 3 archivos, 1K requests | $0.05 |
| CloudWatch | Logs + métricas | $1.00 |
| **TOTAL** | | **~$4/mes** |

*Cognito: Primeros 50K MAU gratis

### Optimización de Costos

- DynamoDB on-demand es más barato para bajo volumen
- Lambda 256MB es suficiente para estas cargas
- Considerar reserved capacity si el uso crece

## Deployment

### Infrastructure as Code

- **SAM Template** (`template.yaml`)
  - Define todos los recursos
  - Versionado en Git
  - Reproducible en cualquier cuenta/región

### CI/CD Recomendado

```
GitHub → GitHub Actions → SAM Build → SAM Deploy → Tests
```

Pipeline sugerido:
1. Lint (pylint, mypy)
2. Unit tests (pytest)
3. SAM validate
4. SAM build
5. SAM deploy (staging)
6. Integration tests
7. SAM deploy (production) - manual approval
```

## Compliance & Datos

### IMPORTANTE

- Este sistema usa **SOLO datos FAKE**
- **NO almacenar PHI (Protected Health Information) real**
- Para producción con datos reales:
  - HIPAA compliance requerido
  - BAA (Business Associate Agreement) con AWS
  - Encriptación end-to-end
  - Audit logs completos
  - Data retention policies

