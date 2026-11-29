# Índice de evidencias — PetCare EVA4

Guarda cada captura como `evidencias/EV-XX_descripcion.png`. Cada una debe mostrar **configuración o resultado**, no solo el nombre del servicio.
Estado: ✅ ya está en el informe · ❌ falta capturar.

| N.º | Criterio | Evidencia | Estado | Qué debe verse |
|---|---|---|---|---|
| EV-01 | P3 | EC2 backend | ✅ (Fig. 1) | Estado running, IP elástica, SG |
| EV-02 | P3 | **EC2 frontend** | ❌ | Instancia distinta del backend, running |
| EV-03 | P3 | Security Groups EC2 | ❌ | Reglas de entrada (80/22 y 8000 si aplica) |
| EV-04 | P1 | **CRUD: GET/POST/PUT/DELETE** | ❌ | Ver comandos abajo (códigos 200/201/204) |
| EV-05 | P2 | **Operación desde el frontend** | ❌ | DevTools → Red: petición a API Gateway + respuesta 201 |
| EV-06 | P2 | **Dato persistido en RDS** | ❌ | `psql` o panel mostrando la fila creada |
| EV-07 | P4 | **JWT: 401 sin token / 200 con token** | ❌ | Ver comandos abajo |
| EV-08 | P4 | **`settings.py` con decouple** | ❌ | `config('SECRET_KEY')`, sin valores en duro |
| EV-09 | P3/P7 | RDS: configuración | ✅ (Fig. 8) | Cifrado, backups 7 días, endpoint |
| EV-10 | P7 | **Security Group RDS (5432)** | ❌ | Regla de entrada: origen = SG del backend |
| EV-11 | P7 | **RDS cifrado + TLS** | ❌ | Detalle "Cifrado: habilitado"; `sslmode` en settings |
| EV-12 | P7 | S3: bucket y objetos | ✅ (Fig. 9-11) | Bucket, `comprobantes/cita_1.pdf` |
| EV-13 | P7 | **S3 cifrado SSE-S3** | ❌ | Pestaña Propiedades → Cifrado predeterminado |
| EV-14 | P7 | S3 Block Public Access | ✅ (Fig. 12) | 4 reglas activas |
| EV-15 | P7 | **URL prefirmada funcionando** | ❌ | URL con `X-Amz-Signature` abriendo el PDF |
| EV-16 | P6 | API Gateway: recurso y etapa | ✅ (Fig. 4-6) | Rate 2, Burst 5 |
| EV-17 | P6 | Prueba de ráfaga con 429 | ✅ (Fig. 7) | Salida con 200 y 429 |
| EV-18 | P5 | SonarQube | ✅ (Fig. 2) | Quality Gate + **un hallazgo y su corrección** |
| EV-19 | P5 | OWASP ZAP | ✅ (Fig. 3) | Resumen de alertas + un hallazgo analizado |
| EV-20 | P8 | **CloudWatch: métricas CPUUtilization** | ❌ | Gráfico de la instancia |
| EV-21 | P8 | **CloudWatch: alarma + SNS** | ❌ | Configuración (umbral, período, acción SNS) |
| EV-22 | P8 | **Backups automáticos RDS** | ❌ | Retención 7 días, ventana de respaldo |
| EV-23 | P8 | Snapshot manual | ✅ (Fig. 13) | `petcare-evidencia-final` Disponible |
| EV-24 | P4/O2 | **Hash Argon2 en la BD** | ❌ | Ver comando abajo |

---

## Comandos para generar las capturas faltantes

Reemplaza `<URL>` por la URL de API Gateway (`https://3yyf1kgr50.execute-api.us-east-1.amazonaws.com/prod`) y ajusta las rutas a las de tu `urls.py`.

### EV-07 — JWT
```bash
# Sin token → 401
curl -i <URL>/api/mascotas/

# Obtener token
curl -s -X POST <URL>/api/token/ -H "Content-Type: application/json" \
  -d '{"username":"USUARIO","password":"CLAVE"}'

# Con token → 200
curl -i <URL>/api/mascotas/ -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### EV-04 — CRUD completo
```bash
H='-H "Authorization: Bearer <ACCESS_TOKEN>" -H "Content-Type: application/json"'
curl -i -X POST   <URL>/api/mascotas/    $H -d '{...}'        # 201
curl -i           <URL>/api/mascotas/1/  $H                    # 200
curl -i -X PATCH  <URL>/api/mascotas/1/  $H -d '{"nombre":"X"}' # 200
curl -i -X DELETE <URL>/api/mascotas/1/  $H                    # 204
```

### EV-24 — Hash Argon2 en la base
```bash
python manage.py shell
>>> from django.contrib.auth import get_user_model
>>> u = get_user_model().objects.first()
>>> print(u.username, u.password[:60])   # debe comenzar con argon2$argon2id$...
```

### EV-06 — Dato persistido en RDS
```bash
psql "host=<ENDPOINT_RDS> dbname=petcare user=<USER> sslmode=require" \
  -c "SELECT * FROM clinica_cita ORDER BY id DESC LIMIT 3;"
```

### EV-15 — URL prefirmada
```python
python manage.py shell
>>> import boto3
>>> s3 = boto3.client("s3", region_name="us-east-1")
>>> print(s3.generate_presigned_url("get_object",
...   Params={"Bucket":"petcare-estaticos-joselfica-1795809721","Key":"comprobantes/cita_1.pdf"},
...   ExpiresIn=300))
```
Abre la URL en el navegador (debe mostrar el PDF) y prueba la URL sin firma (debe dar `AccessDenied`).

### EV-21 — Alarma CloudWatch
CloudWatch → Alarmas → Crear alarma → métrica `EC2 > CPUUtilization` (instancia backend) → umbral por ejemplo ≥ 70 % durante 5 min → acción: notificar al tema SNS con tu correo (confirma la suscripción). Captura la pantalla de detalle de la alarma con umbral y acción.

---

## Antes de la defensa
- [ ] Todas las capturas numeradas y accesibles (carpeta o repositorio) **antes de la clase**.
- [ ] Demo: operación desde el frontend → respuesta en DevTools → fila en RDS.
- [ ] Ráfaga de requests contra la URL de **API Gateway**, no la IP de EC2.
- [ ] Practicar una modificación simple de un CRUD (por ejemplo, agregar un filtro o un campo en un serializer).
- [ ] Repasar dos preguntas de bloques distintos (concepto + cómo lo aplicaste).