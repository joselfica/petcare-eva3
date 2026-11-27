"""
============================================================================
Serializers de la app `clinica` — PetCare EVA3
----------------------------------------------------------------------------
Archivo: clinica/serializers.py
Propósito:
    Traducir los modelos del dominio (Tutor, Mascota, Profesional,
    Disponibilidad, Cita, FichaClinica y Recordatorio) a representaciones
    JSON que consume la API REST, y validar los datos de entrada.

Convenciones:
    - Todos los serializers heredan de `ModelSerializer`, por lo que
      respetan automáticamente los `validators` definidos en cada modelo.
    - Los campos calculados (por ejemplo `tutor_nombre`) son de solo
      lectura (`read_only=True`) para no permitir su escritura desde la API.
    - Las reglas de negocio transversales (solapamiento de citas) se
      refuerzan en `validate()` porque DRF no invoca `full_clean()`.
    - Los mensajes y comentarios están en español neutro.
============================================================================
"""

from rest_framework import serializers

# === NUEVO: se importan también Disponibilidad, FichaClinica y Recordatorio ===
from .models import (
    Tutor,
    Mascota,
    Profesional,
    Disponibilidad,
    Cita,
    FichaClinica,
    Recordatorio,
)


# ============================================================================
# TUTOR
# ----------------------------------------------------------------------------
# Representa al dueño o responsable legal de una o más mascotas.
# Se exponen todos los campos del modelo (`fields = '__all__'`) para que el
# frontend pueda crear, editar y consultar tutores sin restricciones.
# ============================================================================
class TutorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tutor
        fields = '__all__'


# ============================================================================
# MASCOTA
# ----------------------------------------------------------------------------
# Representa a un paciente veterinario.
#
# Campos adicionales:
#   - `tutor_nombre`: nombre del tutor asociado, expuesto como campo de solo
#     lectura para que el frontend muestre datos legibles sin tener que hacer
#     una segunda consulta al endpoint de tutores.
# ============================================================================
class MascotaSerializer(serializers.ModelSerializer):
    # Campo calculado: se obtiene desde la relación FK `tutor`.
    tutor_nombre = serializers.CharField(source='tutor.nombre', read_only=True)

    class Meta:
        model = Mascota
        fields = '__all__'


# ============================================================================
# PROFESIONAL
# ----------------------------------------------------------------------------
# Representa a un veterinario o profesional de la salud animal.
# Se exponen todos los campos del modelo.
# ============================================================================
class ProfesionalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profesional
        fields = '__all__'


# ============================================================================
# DISPONIBILIDAD
# ----------------------------------------------------------------------------
# Bloques horarios en los que un profesional puede atender. Se usa como
# referencia para agendar citas y evitar choques de horario.
# ============================================================================
class DisponibilidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Disponibilidad
        fields = '__all__'


# ============================================================================
# CITA
# ----------------------------------------------------------------------------
# Representa una atención agendada entre una mascota y un profesional.
#
# Campos adicionales (solo lectura):
#   - `mascota_nombre`: nombre de la mascota asociada.
#   - `profesional_nombre`: nombre del profesional asignado.
#
# Regla de negocio:
#   El método `validate()` reconstruye una instancia de `Cita` y ejecuta
#   `full_clean()` para disparar el método `clean()` del modelo, que rechaza
#   solapamientos de horario con otras citas del mismo profesional.
#   DRF no llama automáticamente a `full_clean()`, por eso se fuerza aquí.
# ============================================================================
class CitaSerializer(serializers.ModelSerializer):
    # Campos calculados a partir de las FKs.
    mascota_nombre = serializers.CharField(source='mascota.nombre', read_only=True)
    profesional_nombre = serializers.CharField(source='profesional.nombre', read_only=True)

    class Meta:
        model = Cita
        fields = '__all__'

    def validate(self, data):
        """
        Valida reglas de negocio que van más allá de las de campo.

        Se construye una instancia de `Cita` con los datos recibidos y se
        ejecuta `full_clean()`, lo que dispara `Cita.clean()`. Si existe
        solapamiento con otra cita del mismo profesional, se lanza un
        `ValidationError` que DRF traduce a una respuesta HTTP 400.

        Si el serializer está actualizando (`self.instance` no es None),
        se preserva la PK original para que `full_clean()` no marque un
        falso duplicado consigo mismo.
        """
        cita = Cita(**data)
        if self.instance:
            cita.pk = self.instance.pk
        cita.full_clean()
        return data


# ============================================================================
# FICHA CLÍNICA
# ----------------------------------------------------------------------------
# Registro clínico asociado a una cita: diagnóstico, tratamiento, notas,
# receta, etc. Se expone el modelo completo.
# ============================================================================
class FichaClinicaSerializer(serializers.ModelSerializer):
    class Meta:
        model = FichaClinica
        fields = '__all__'


# ============================================================================
# RECORDATORIO
# ----------------------------------------------------------------------------
# Avisos programados (vacunas, controles, tratamientos) que el sistema
# muestra al tutor o al profesional. Se expone el modelo completo.
# ============================================================================
class RecordatorioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recordatorio
        fields = '__all__'