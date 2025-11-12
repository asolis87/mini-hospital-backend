# 🚀 Guía de Despliegue Completa

Esta guía te llevará paso a paso a través del proceso completo de despliegue del Hospital Backend.

## 📋 Tabla de Contenidos

1. [Pre-requisitos](#pre-requisitos)
2. [Instalación de Dependencias](#instalación-de-dependencias)
3. [Configuración de AWS](#configuración-de-aws)
4. [Despliegue de la Infraestructura](#despliegue-de-la-infraestructura)
5. [Población de Datos](#población-de-datos)
6. [Verificación](#verificación)
7. [Troubleshooting](#troubleshooting)

---

## Pre-requisitos

### Software Requerido

1. **Python 3.11+**
   ```bash
   python3 --version
   ```

2. **AWS CLI**
   ```bash
   # Instalación (macOS/Linux)
   curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
   unzip awscliv2.zip
   sudo ./aws/install
   
   # Verificar
   aws --version
   ```

3. **AWS SAM CLI**
   ```bash
   # Instalación (macOS)
   brew tap aws/tap
   brew install aws-sam-cli
   
   # Instalación (Linux)
   pip install aws-sam-cli
   
   # Verificar
   sam --version
   ```

### Cuenta de AWS

- Cuenta de AWS activa
- Usuario IAM con permisos para:
  - CloudFormation
  - Lambda
  - API Gateway
  - DynamoDB
  - Cognito
  - S3
  - IAM
  - CloudWatch Logs

---

## Instalación de Dependencias

### 1. Clonar el repositorio

```bash
git clone <tu-repo-url>
cd hospital-backend
```

### 2. Instalar dependencias de desarrollo

```bash
# Crear entorno virtual (recomendado)
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements-dev.txt
```

---

## Configuración de AWS

### 1. Configurar credenciales de AWS

```bash
aws configure
```

Ingresa:
- **AWS Access Key ID**: Tu access key
- **AWS Secret Access Key**: Tu secret key
- **Default region**: `us-east-1` (o tu región preferida)
- **Default output format**: `json`

### 2. Verificar configuración

```bash
aws sts get-caller-identity
```

Deberías ver tu información de cuenta.

---

## Despliegue de la Infraestructura

### Opción A: Despliegue Automatizado (Recomendado)

```bash
# Hacer el script ejecutable
chmod +x scripts/deploy.sh

# Ejecutar el script de deploy
./scripts/deploy.sh
```

El script hará:
1. ✅ Verificar pre-requisitos
2. ✅ Construir el proyecto SAM
3. ✅ Desplegar a AWS
4. ✅ Subir el dashboard a S3
5. ✅ Crear archivo `.env` con todas las configuraciones
6. ✅ Mostrar información importante

### Opción B: Despliegue Manual

#### Paso 1: Build

```bash
sam build
```

#### Paso 2: Deploy (primera vez)

```bash
sam deploy --guided
```

Responde las preguntas:
- **Stack Name**: `hospital-backend` (o tu preferencia)
- **AWS Region**: `us-east-1` (o tu región)
- **Parameter Stage**: `dev`
- **Confirm changes before deploy**: Y
- **Allow SAM CLI IAM role creation**: Y
- **Disable rollback**: N
- **Save arguments to configuration file**: Y
- **SAM configuration file**: `samconfig.toml`
- **SAM configuration environment**: `default`

#### Paso 3: Obtener Outputs

```bash
aws cloudformation describe-stacks \
  --stack-name hospital-backend \
  --query 'Stacks[0].Outputs'
```

Guarda estos valores:
- `ApiUrl`
- `UserPoolId`
- `UserPoolClientId`
- `PatientRecordsTableName`
- `DashboardBucketName`
- `DashboardUrl`

#### Paso 4: Subir Dashboard a S3

```bash
BUCKET_NAME="<tu-dashboard-bucket-name>"

aws s3 cp dashboard/index.html s3://$BUCKET_NAME/ --content-type "text/html"
aws s3 cp dashboard/app.js s3://$BUCKET_NAME/ --content-type "application/javascript"
aws s3 cp dashboard/error.html s3://$BUCKET_NAME/ --content-type "text/html"
```

---

## Población de Datos

### 1. Configurar Variables de Entorno

```bash
# Si usaste el script automatizado, el .env ya está creado
# Si no, copia el ejemplo y edítalo:
cp .env.example .env
# Edita .env con los valores de los Outputs
```

### 2. Crear Usuarios Pacientes

```bash
# Crear 1000 usuarios pacientes fake
python scripts/seed_cognito_users.py \
  --user-pool-id <TU_USER_POOL_ID> \
  --count 1000 \
  --output scripts/users_output.csv

# Con variables de entorno:
python scripts/seed_cognito_users.py --count 1000
```

Esto creará:
- 1000 usuarios en Cognito
- Un archivo CSV con las credenciales

### 3. Poblar DynamoDB con Registros Médicos

```bash
# Usar el CSV generado en el paso anterior
python scripts/seed_dynamodb_records.py \
  --table-name <TU_TABLE_NAME> \
  --input scripts/users_output.csv

# Con variables de entorno:
python scripts/seed_dynamodb_records.py
```

### 4. Crear Usuario Administrador

```bash
python scripts/make_admin_user.py \
  --user-pool-id <TU_USER_POOL_ID> \
  --email admin@hospital.com \
  --password AdminPass123!

# Con variables de entorno:
python scripts/make_admin_user.py --email admin@hospital.com
```

**¡IMPORTANTE!** Guarda las credenciales del admin que se muestren.

---

## Verificación

### 1. Test del Health Endpoint (Público)

```bash
curl https://<tu-api-url>/health
```

Deberías ver:
```json
{
  "status": "healthy",
  "service": "Hospital Mini-Backend",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0"
}
```

### 2. Obtener Token JWT

#### Opción A: AWS CLI

```bash
aws cognito-idp admin-initiate-auth \
  --user-pool-id <TU_USER_POOL_ID> \
  --client-id <TU_CLIENT_ID> \
  --auth-flow ADMIN_NO_SRP_AUTH \
  --auth-parameters USERNAME=admin@hospital.com,PASSWORD=AdminPass123!
```

Guarda el `IdToken` de la respuesta.

#### Opción B: AWS Console

1. Ve a Cognito → User Pools → Tu pool
2. Crea un app client si no existe
3. Usa el Hosted UI o una herramienta como Postman

### 3. Test del Endpoint de Admin

```bash
# Reemplaza <TOKEN> con tu IdToken
curl -H "Authorization: Bearer <TOKEN>" \
     https://<tu-api-url>/admin/metrics/overview
```

Deberías ver las métricas agregadas.

### 4. Test del Dashboard

1. Abre el Dashboard URL en tu navegador
2. Ingresa:
   - **API Base URL**: Tu API URL
   - **JWT Token**: El IdToken del admin
3. Haz clic en "Acceder al Dashboard"
4. Deberías ver los gráficos y métricas

### 5. Ejecutar Tests Unitarios

```bash
# Instalar dependencias de test si no lo has hecho
pip install -r requirements-dev.txt

# Ejecutar tests
pytest tests/unit/ -v
```

### 6. Ejecutar Tests de Integración

```bash
# Configurar variables para tests de integración
export API_URL=https://<tu-api-url>
export JWT_TOKEN=<tu-patient-token>
export ADMIN_JWT_TOKEN=<tu-admin-token>

# Ejecutar tests de integración
pytest tests/integration/ -v
```

---

## Troubleshooting

### Error: "User Pool not found"

**Solución**: Verifica que el User Pool ID sea correcto.

```bash
aws cognito-idp list-user-pools --max-results 10
```

### Error: "Access Denied" en S3

**Solución**: Verifica que la bucket policy esté configurada correctamente.

```bash
aws s3api get-bucket-policy --bucket <tu-bucket-name>
```

### Error: "DynamoDB table not found"

**Solución**: Verifica que la tabla exista.

```bash
aws dynamodb list-tables
```

### Dashboard no carga

**Solución**: Verifica:
1. Que los archivos estén en S3
2. Que el bucket tenga hosting estático habilitado
3. Que el CORS esté configurado en la API

### Error: "Invalid JWT"

**Solución**: 
1. Verifica que el token no haya expirado (duración: 60 min)
2. Obtén un nuevo token
3. Verifica que estés usando el `IdToken` (no el `AccessToken`)

### Logs de Lambda

```bash
# Ver logs de una función específica
sam logs -n GetPatientMeFunction --tail

# Ver logs recientes
aws logs tail /aws/lambda/<function-name> --follow
```

---

## Limpieza (Teardown)

### Opción A: Script Automatizado

```bash
chmod +x scripts/teardown.sh
./scripts/teardown.sh
```

### Opción B: Manual

```bash
# 1. Vaciar el bucket S3
aws s3 rm s3://<tu-bucket-name> --recursive

# 2. Eliminar el stack
sam delete --stack-name hospital-backend
```

---

## Recursos Adicionales

- [AWS SAM Documentation](https://docs.aws.amazon.com/serverless-application-model/)
- [Cognito Developer Guide](https://docs.aws.amazon.com/cognito/)
- [DynamoDB Developer Guide](https://docs.aws.amazon.com/dynamodb/)
- [API Gateway Documentation](https://docs.aws.amazon.com/apigateway/)

---

## Soporte

Si encuentras problemas, por favor:
1. Revisa esta guía de troubleshooting
2. Verifica los logs de CloudWatch
3. Crea un issue en GitHub con los detalles del error

