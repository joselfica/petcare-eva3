# 🐾 PetCare — Sistema de Gestión Clínica Veterinaria

**Evaluación N.º 4 — Programación Backend (INACAP) · Unidad 3: API RESTful, Arquitectura AWS y Seguridad**

- **Docente:** Marcelo Alvarado Aravena
- **Estudiante:** José L. Fica
- **Base:** proyecto de la Evaluación 3, extendido con los requisitos de la Evaluación 4.

---

## 📋 Descripción

PetCare digitaliza la operación de una clínica veterinaria: agendamiento sin solapamientos, ficha clínica digital y recordatorios de control. Expone una **API RESTful (Django REST Framework)** protegida con **JWT**, consumida por un frontend web, sobre una **arquitectura distribuida en AWS**.

## 🏗️ Arquitectura

```
Usuario ──► EC2 Frontend (Nginx, HTML/JS)
                │  fetch JSON
                ▼
        Amazon API Gateway (REST, etapa prod, throttling 2 req/s, burst 5)
                │  proxy /{proxy+}
                ▼
        EC2 Backend (Nginx → Gunicorn → Django + DRF + SimpleJWT)
           │                         │
           ▼                         ▼
   Amazon RDS PostgreSQL        Amazon S3 (privado)
   (cifrado KMS, SG 5432)       (SSE-S3, estáticos + comprobantes PDF)

   Transversal: CloudWatch (CPUUtilization + alarma + SNS) ·
   RDS backups automáticos + snapshot manual ·
   SonarQube (SAST) y OWASP ZAP (DAST) fuera del flujo de solicitudes
```

| Capa | Servicio | Detalle |
|---|---|---|
| Frontend | EC2 + Nginx | `http://54.197.242.48/` |
| Puerta de enlace | API Gateway REST `petcare-api` (`3yyf1kgr50`) | Etapa `prod`, throttling Rate 2 / Burst 5 |
| Backend | EC2 `ec2-backend-petcare` + Gunicorn + Nginx | IP elástica `35.168.89.134` |
| Base de datos | RDS PostgreSQL `petcare-db` | Cifrado en reposo (KMS), solo accesible desde el SG del backend |
| Archivos | S3 `petcare-estaticos-joselfica-1795809721` | Privado, SSE-S3, Block Public Access, URLs prefirmadas |
| Monitoreo | CloudWatch | CPUUtilization + alarma con SNS |

Región: `us-east-1`. Justificación REST API vs HTTP API: se eligió REST API por throttling granular por etapa, posibilidad de planes de uso/API Keys e integración nativa con AWS WAF.

## 🚀 Stack

Django 5 · Django REST Framework · SimpleJWT · PostgreSQL (RDS) · Gunicorn · Nginx · Boto3 / django-storages · python-decouple · Argon2 · Bootstrap 5.3 + JavaScript (Fetch API).

## 🔐 Controles de seguridad implementados

- **Contraseñas:** `Argon2PasswordHasher` como hasher primario, con PBKDF2 de respaldo. Cada clave se guarda como `argon2$argon2id$...` con salt único.
- **JWT:** SimpleJWT con rotación de refresh tokens y blacklist. Recursos filtrados por usuario/rol.
- **Secretos:** solo por variables de entorno (`python-decouple`). Nada en el repositorio.
- **API Gateway:** throttling con respuesta `429 Too Many Requests`.
- **RDS:** cifrado en reposo, SG que permite 5432 solo desde el SG del backend, TLS en tránsito.
- **S3:** SSE-S3, Block Public Access, acceso por IAM role de la instancia y URLs prefirmadas.
- **SAST:** SonarQube Community 9.9.8 (Quality Gate Passed).
- **DAST:** OWASP ZAP Baseline sobre el despliegue.
- **Respaldos:** automáticos con retención de 7 días + snapshot manual `petcare-evidencia-final`. Propuesta cada 7 h: EventBridge Scheduler `rate(7 hours)` → Lambda → `create_db_snapshot`.

## 🔑 Variables de entorno

Copia `.env.example` a `.env` y completa los valores (**nunca** subas `.env` al repositorio).

```env
# Django
SECRET_KEY=cambia-esto
DEBUG=False
ALLOWED_HOSTS=35.168.89.134,3yyf1kgr50.execute-api.us-east-1.amazonaws.com
CSRF_TRUSTED_ORIGINS=https://3yyf1kgr50.execute-api.us-east-1.amazonaws.com

# Base de datos (RDS)
DB_NAME=petcare
DB_USER=petcare_user
DB_PASSWORD=cambia-esto
DB_HOST=petcare-db.xxxxxxxx.us-east-1.rds.amazonaws.com
DB_PORT=5432

# AWS S3
AWS_STORAGE_BUCKET_NAME=petcare-estaticos-joselfica-1795809721
AWS_S3_REGION_NAME=us-east-1
# Credenciales: usar IAM role de la instancia; si no, definir en el entorno
# AWS_ACCESS_KEY_ID=
# AWS_SECRET_ACCESS_KEY=
```

> Ajusta los nombres para que coincidan exactamente con los de tu `settings.py`.

## 💻 Ejecución local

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

## 🌐 API (resumen)

Autenticación: `POST /api/token/` → `access` y `refresh`. Enviar `Authorization: Bearer <access>`. Renovación: `POST /api/token/refresh/`.

| Recurso | Métodos |
|---|---|
| Tutores, Mascotas, Profesionales, Citas, Recordatorios | `GET`, `POST`, `PUT/PATCH`, `DELETE` |

> Ajusta las rutas a las reales de `urls.py`.

Reglas de negocio: anti-solapamiento de citas, disponibilidad del profesional y bloqueo de fechas pasadas.

## 🤖 Uso de IA y contrastación

| Recomendación de IA | Contrastación | Decisión |
|---|---|---|
| Argon2id como hasher y rotación/blacklist en SimpleJWT | Django (Password management) y documentación de SimpleJWT | Aplicado |
| Bucket S3 privado con URLs prefirmadas | AWS S3 Security Best Practices | Aplicado |

## 📂 Evidencias

Ver [`INDICE_EVIDENCIAS.md`](INDICE_EVIDENCIAS.md) y el informe técnico `Informe_Final_EVA4_PetCare_Completo.docx`.