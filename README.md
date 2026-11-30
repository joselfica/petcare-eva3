# 🐾 PetCare — Sistema de Gestión Clínica Veterinaria

**Evaluación N.° 4 — Programación Backend (INACAP) · Unidad 3: API RESTful, arquitectura AWS, integración y seguridad**

- **Docente:** Marcelo Alvarado Aravena
- **Estudiante:** José L. Fica
- Proyecto base de la Evaluación 3, extendido con los requisitos de la Evaluación 4.

## Descripción

PetCare digitaliza la operación de una clínica veterinaria: agendamiento sin solapamientos, ficha clínica digital y recordatorios de control. Expone una **API RESTful (Django REST Framework)** con autenticación **JWT** y un **portal público** de agendamiento, sobre una arquitectura distribuida en AWS (región `us-east-1`).

## Arquitectura

```
Usuario ─► EC2 Frontend (Nginx · portal web)
                │  HTTPS · JSON
                ▼
        Amazon API Gateway (REST, etapa prod · Rate 2/s · Burst 5)
                │  integración HTTP proxy  /{proxy+}
                ▼
        EC2 Backend (Gunicorn :8000 · Django + DRF + SimpleJWT)
           │                          │
           ▼                          ▼
   Amazon RDS PostgreSQL        Amazon S3 (privado)
   cifrado KMS · SG 5432        SSE-S3 · URLs prefirmadas

Transversal: CloudWatch (alarma CPUUtilization) · copias automáticas de RDS + snapshot manual ·
SonarQube (SAST) y OWASP ZAP (DAST) fuera del flujo de solicitudes
```

| Capa | Servicio | Detalle |
|---|---|---|
| Frontend | EC2 + Nginx | `http://54.197.242.48/` |
| Puerta de enlace | API Gateway REST `petcare-api` (`3yyf1kgr50`) | Etapa `prod`, throttling 2 req/s y ráfaga 5 |
| Backend | EC2 + Gunicorn | `35.168.89.134`, puerto 8000 |
| Base de datos | RDS PostgreSQL 18.3 `petcare-db` | Cifrado en reposo (KMS), accesible solo desde el SG del backend |
| Archivos | S3 `petcare-estaticos-joselfica-1795809721` | Privado, SSE-S3, Block Public Access, URLs prefirmadas |

REST API (y no HTTP API) por el throttling por etapa y la posibilidad de integrar AWS WAF.

## Stack

Django 5 · Django REST Framework · SimpleJWT · PostgreSQL · Gunicorn · Nginx (frontend) · django-storages / Boto3 · python-decouple · Argon2 · Bootstrap 5.3 + JavaScript (Fetch API).

## API

Autenticación: `POST /api/token/` devuelve `access` y `refresh`. Las rutas `/api/*` exigen la cabecera `Authorization: Bearer <access>`; sin token responden `401`.

| Recurso | Ruta | Métodos |
|---|---|---|
| Tutores | `/api/tutores/` | GET, POST, PUT/PATCH, DELETE |
| Mascotas | `/api/mascotas/` | GET, POST, PUT/PATCH, DELETE |
| Profesionales | `/api/profesionales/` | GET, POST, PUT/PATCH, DELETE |
| Disponibilidades | `/api/disponibilidades/` | GET, POST, PUT/PATCH, DELETE |
| Citas | `/api/citas/` | GET, POST, PUT/PATCH, DELETE |
| Fichas clínicas | `/api/fichas/` | GET, POST, PUT/PATCH, DELETE |
| Recordatorios | `/api/recordatorios/` | GET, POST, PUT/PATCH, DELETE |

El portal público (`/portal/profesionales/`, `/portal/mascotas/`, `/portal/citas/`, `/portal/registro/`) no usa JWT por diseño, para que un cliente pueda agendar sin cuenta.

Reglas de negocio: anti-solapamiento de citas, disponibilidad del profesional y bloqueo de fechas pasadas.

## Seguridad implementada

- **Contraseñas:** `Argon2PasswordHasher` como hasher principal (`argon2id`, salt único por usuario).
- **Secretos:** solo por variables de entorno (`python-decouple`); `.env` no se versiona.
- **JWT:** SimpleJWT con duración configurable de los tokens.
- **API Gateway:** límite de solicitudes con respuesta `429`.
- **RDS:** cifrado en reposo (KMS), TLS en tránsito (`sslmode=require`) y Security Group que permite el 5432 solo desde el SG del backend.
- **S3:** privado, SSE-S3, Block Public Access y URLs prefirmadas; acceso por rol IAM de la instancia.
- **Respaldos:** copias automáticas de RDS (7 días) y snapshot manual. Respaldo cada 7 horas: propuesta con EventBridge Scheduler + Lambda.
- **Análisis:** SonarQube (SAST) y OWASP ZAP (DAST); ver `Informe_SAST_DAST_PetCare_EVA4.docx`.

## Variables de entorno

Copia `.env.example` a `.env` y completa los valores (nunca lo subas al repositorio). Variables: `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `ACCESS_TOKEN_LIFETIME_MIN`, `REFRESH_TOKEN_LIFETIME_DAYS`, `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME`.

## Ejecución local

```bash
git clone https://github.com/joselfica/petcare-eva3.git
cd petcare-eva3
python -m venv venv
# Windows: venv\Scripts\activate   |   Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # completar valores
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Despliegue (resumen)

- **Backend:** `gunicorn petcare.wsgi:application --bind 0.0.0.0:8000` en la EC2 backend.
- **Frontend:** `frontend/index.html` servido por Nginx en la EC2 frontend; `API_BASE` apunta a la URL de API Gateway.
- **API Gateway:** recurso `/{proxy+}` (ANY) con integración HTTP proxy a `http://<IP-backend>:8000/{proxy}`.

## Uso de IA y contrastación

| Recomendación de IA | Contrastación | Decisión |
|---|---|---|
| Argon2id como hasher y rotación de tokens en SimpleJWT | Django (Password management) y documentación de SimpleJWT | Aplicado |
| Bucket S3 privado con URLs prefirmadas | AWS S3 Security Best Practices | Aplicado |

## Documentación y evidencias

- `Informe_Tecnico_PetCare_EVA4.docx`: arquitectura, configuraciones, seguridad e índice de evidencias.
- `Informe_SAST_DAST_PetCare_EVA4.docx`: resultados de SonarQube y OWASP ZAP.