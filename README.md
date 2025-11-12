# Hospital Mini-Backend 🏥

Backend serverless para gestión de registros médicos de pacientes con panel de administración.

## 🏗️ Arquitectura

Este proyecto implementa un backend hospitalario completo usando:

- **AWS Lambda** (Python 3.11+) - Lógica de negocio
- **API Gateway HTTP API** - Punto de entrada REST
- **Amazon Cognito** - Autenticación y autorización (JWT)
- **DynamoDB** - Base de datos NoSQL para registros de pacientes
- **S3** - Hosting estático del dashboard administrativo
- **AWS SAM** - Infrastructure as Code

## 📋 Prerrequisitos

- Python 3.11+
- AWS CLI configurado con credenciales válidas
- AWS SAM CLI instalado ([guía de instalación](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html))
- Cuenta de AWS con permisos adecuados

## 🚀 Instalación Local

### 1. Clonar el repositorio

```bash
git clone <tu-repo-url>
cd hospital-backend
```

### 2. Instalar dependencias de desarrollo

```bash
pip install -r requirements-dev.txt
```

### 3. Configurar variables de entorno

```bash
cp .env.example .env
# Editar .env con tus valores después del deploy
```

## 📦 Despliegue en AWS

### 1. Build del proyecto

```bash
sam build
```

### 2. Deploy (primera vez, modo guiado)

```bash
sam deploy --guided
```

Responde las preguntas del wizard:
- **Stack Name**: `hospital-backend`
- **AWS Region**: tu región preferida (ej: `us-east-1`)
- **Confirm changes**: Y
- **Allow SAM CLI IAM role creation**: Y
- **Disable rollback**: N
- **Save arguments to configuration file**: Y

### 3. Guardar outputs importantes

Después del deploy, guarda estos valores (los necesitarás):
- `ApiUrl` - URL base de tu API
- `UserPoolId` - ID del User Pool de Cognito
- `UserPoolClientId` - ID del cliente de Cognito
- `DashboardUrl` - URL del dashboard en S3

## 🌱 Poblar con datos de prueba

### 1. Crear usuarios pacientes en Cognito

```bash
python scripts/seed_cognito_users.py --count 1000
```

Esto creará:
- 1000 usuarios pacientes fake
- Un archivo CSV con credenciales: `scripts/users_output.csv`

### 2. Poblar DynamoDB con registros médicos

```bash
python scripts/seed_dynamodb_records.py --input scripts/users_output.csv
```

### 3. Crear usuario administrador

```bash
python scripts/make_admin_user.py --email admin@hospital.com
```

Guarda las credenciales del admin que se muestren en consola.

## 🧪 Testing

### Tests unitarios

```bash
pytest tests/unit/
```

### Tests de integración (requiere deploy)

```bash
pytest tests/integration/
```

### Test manual con curl

```bash
# Health check (público)
curl https://tu-api-url/health

# Login y obtener token (usa Cognito CLI o el Hosted UI)
# Luego test del endpoint de paciente:
curl -H "Authorization: Bearer TU_TOKEN_JWT" \
     https://tu-api-url/patient/me
```

## 📊 Endpoints Disponibles

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| GET | `/health` | Ninguna | Health check |
| GET | `/patient/me` | JWT (Paciente) | Obtener registro del paciente autenticado |
| GET | `/admin/metrics/overview` | JWT (Admin) | Resumen de métricas agregadas |
| GET | `/admin/metrics/diseases` | JWT (Admin) | Histograma de enfermedades |
| GET | `/admin/metrics/medications` | JWT (Admin) | Histograma de medicamentos |

## 🎨 Dashboard Administrativo

El dashboard está hosteado en S3 y disponible en la URL de output `DashboardUrl`.

**Características:**
- Visualización de KPIs (total pacientes, BMI promedio, edad promedio)
- Gráfico de barras con top 10 enfermedades
- Gráfico por distribución de sexo
- Filtro por rango de edad

**Acceso:**
1. Abre la URL del dashboard
2. Inicia sesión con las credenciales del admin
3. Explora las métricas

## 🔐 Seguridad

### Autenticación
- Todos los endpoints (excepto `/health`) requieren JWT válido
- Tokens emitidos por Cognito User Pool
- Validación automática en API Gateway

### Autorización
- **Pacientes**: Solo pueden acceder a SU propio registro (verificación por `sub` claim)
- **Admin**: Grupo especial de Cognito con acceso a endpoints `/admin/*`

### Buenas prácticas implementadas
- Principio de menor privilegio en IAM roles
- Validación de tokens en cada request
- CORS configurado específicamente para el dashboard
- Sin credenciales hardcoded en código
- Datos fake únicamente (no PHI real)

### Threat Model
- **IDOR**: Prevenido validando `sub` del JWT contra `patient_id`
- **Privilege Escalation**: Grupos de Cognito verificados server-side
- **Token Theft**: Uso de HTTPS obligatorio, tokens de corta duración
- **SQL Injection**: No aplica (DynamoDB con SDK)

## 🗂️ Estructura del Proyecto

```
hospital-backend/
├── README.md                    # Este archivo
├── template.yaml                # SAM template (IaC)
├── requirements.txt             # Dependencias Lambda
├── requirements-dev.txt         # Dependencias desarrollo/testing
├── .env.example                 # Template de variables de entorno
├── src/
│   ├── handlers/                # Lambda handlers
│   │   ├── health.py
│   │   ├── patient_me.py
│   │   ├── admin_overview.py
│   │   ├── admin_diseases.py
│   │   └── admin_medications.py
│   └── lib/                     # Código compartido
│       ├── auth.py              # Utilidades autenticación
│       ├── db.py                # Acceso a DynamoDB
│       └── models.py            # Modelos de datos
├── dashboard/
│   └── index.html               # Dashboard SPA
├── scripts/
│   ├── seed_cognito_users.py   # Crear usuarios fake
│   ├── seed_dynamodb_records.py # Poblar tabla
│   └── make_admin_user.py       # Crear admin
└── tests/
    ├── unit/                    # Tests unitarios
    └── integration/             # Tests de integración
```

## 🧹 Limpieza (Tear Down)

Para eliminar todos los recursos de AWS:

```bash
# Primero vaciar el bucket S3 manualmente (SAM no puede borrar buckets con contenido)
aws s3 rm s3://tu-dashboard-bucket --recursive

# Luego eliminar el stack
sam delete
```

## 📝 Notas de Implementación

### Agregaciones
Las métricas de admin se calculan en tiempo real mediante scan de DynamoDB. Para producción con millones de registros, se recomienda:
- DynamoDB Streams + Lambda para pre-cálculo
- Cacheo en ElastiCache/DynamoDB
- Consultas incrementales

### Escalabilidad
- DynamoDB en modo on-demand (auto-scaling)
- Lambdas con reserved concurrency configurable
- API Gateway con throttling configurado

### Monitoreo
- CloudWatch Logs para todas las Lambdas
- X-Ray tracing habilitado
- Métricas de API Gateway disponibles

## 🤝 Contribución

Este es un proyecto de assignment, pero sugerencias son bienvenidas via issues.

## 📄 Licencia

MIT

## 👤 Autor

[Tu nombre] - Hospital Backend Assignment

