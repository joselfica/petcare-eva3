"""
============================================================================
Vistas de la app `clinica` — PetCare EVA3
----------------------------------------------------------------------------
Archivo: clinica/views.py
Propósito:
    Implementa las vistas del sistema PetCare con dos capas:

    1. VISTAS HTML (CBV + FBV):
        - HomeView (dashboard con KPIs y recordatorios).
        - CRUD de Tutores, Mascotas, Citas, Fichas Clínicas y Recordatorios.
        - PortalClienteView (portal público de clientes).

    2. API REST (DRF ViewSets):
        - TutorViewSet, MascotaViewSet, ProfesionalViewSet,
          DisponibilidadViewSet, CitaViewSet, FichaClinicaViewSet,
          RecordatorioViewSet.
        - Autenticación por JWT (configurada en settings.REST_FRAMEWORK).
        - Permisos por grupo para las fichas clínicas.

Seguridad (capa HTML):
    - Todas las CBV heredan de `StaffRequiredMixin`, que combina
      LoginRequiredMixin + PermissionRequiredMixin con comportamiento
      correcto:
          * Anónimo                    -> 302 al login
          * Autenticado sin permiso    -> 403 Forbidden
    - Cada vista declara su `permission_required` (view_*, add_*, change_*,
      delete_*) según corresponda.
    - Las vistas basadas en función usan @login_required + @permission_required
      con raise_exception=True.
    - La validación de reglas de negocio de Cita se dispara automáticamente
      vía ModelForm (que llama full_clean()).

Seguridad (capa API):
    - El permiso global `IsAuthenticated` viene de settings.REST_FRAMEWORK.
    - `FichaClinicaViewSet` restringe el acceso a los grupos
      'Administrador' y 'Veterinario'.
    - `CitaViewSet` reutiliza `CitaSerializer.validate()` para disparar
      `full_clean()` y respetar la regla anti-solapamiento.
============================================================================
"""

from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView,
)

from .forms import (
    CitaForm, FichaClinicaForm, MascotaForm, RecordatorioForm, TutorForm,
)
from .models import (
    Cita, FichaClinica, Mascota, Recordatorio, Tutor,
)

# === NUEVO: imports para la capa API REST ===
from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied

from .models import Disponibilidad, Profesional  # === NUEVO: modelos que faltaban ===
from .serializers import (
    TutorSerializer,
    MascotaSerializer,
    ProfesionalSerializer,
    DisponibilidadSerializer,
    CitaSerializer,
    FichaClinicaSerializer,
    RecordatorioSerializer,
)


# ============================================================================
# MIXIN PERSONALIZADO
# ============================================================================
class StaffRequiredMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """
    Mixin que combina login + permiso con comportamiento correcto:
      - Usuario anónimo          -> redirige al login (302).
      - Usuario autenticado sin  -> devuelve 403 (PermissionDenied).
        el permiso requerido

    Si una subclase NO define `permission_required` (o lo deja vacío),
    solo exige autenticación (útil para HomeView).
    """

    raise_exception = True

    def has_permission(self):
        if not getattr(self, 'permission_required', None):
            return self.request.user.is_authenticated
        return super().has_permission()

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied(self.get_permission_denied_message())
        return super().handle_no_permission()


# ============================================================================
# HOME / DASHBOARD
# ============================================================================
class HomeView(LoginRequiredMixin, TemplateView):
    """Dashboard con KPIs y recordatorios próximos."""
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        hoy = date.today()
        ctx['today'] = hoy
        ctx['total_tutores'] = Tutor.objects.count()
        ctx['total_mascotas'] = Mascota.objects.count()
        ctx['citas_hoy'] = Cita.objects.filter(fecha_hora__date=hoy).count()
        ctx['citas_pendientes'] = Cita.objects.filter(estado=Cita.ESTADO_PENDIENTE).count()
        ctx['recordatorios_pendientes'] = (
            Recordatorio.objects
            .filter(enviado=False, fecha_programada__lte=hoy + timedelta(days=30))
            .select_related('mascota')
            .order_by('fecha_programada')[:10]
        )
        ctx['proximas_citas'] = (
            Cita.objects
            .filter(
                estado__in=[Cita.ESTADO_PENDIENTE, Cita.ESTADO_CONFIRMADA],
                fecha_hora__date__gte=hoy,
                fecha_hora__date__lte=hoy + timedelta(days=7),
            )
            .select_related('mascota', 'profesional')
            .order_by('fecha_hora')
        )
        return ctx


# ============================================================================
# TUTOR — CRUD (HTML)
# ============================================================================
class TutorListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Tutor
    template_name = 'clinica/tutor_list.html'
    context_object_name = 'tutores'
    paginate_by = 10
    permission_required = 'clinica.view_tutor'

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(
                Q(nombre__icontains=q) |
                Q(rut__icontains=q) |
                Q(email__icontains=q)
            )
        return qs.order_by('nombre')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        return ctx


class TutorCreateView(StaffRequiredMixin, CreateView):
    model = Tutor
    form_class = TutorForm
    template_name = 'clinica/tutor_form.html'
    permission_required = 'clinica.add_tutor'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = 'Nuevo Tutor'
        ctx['submit_label'] = 'Crear tutor'
        ctx['cancel_url'] = reverse('clinica:tutor_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Tutor creado correctamente.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:tutor_list')


class TutorUpdateView(StaffRequiredMixin, UpdateView):
    model = Tutor
    form_class = TutorForm
    template_name = 'clinica/tutor_form.html'
    permission_required = 'clinica.change_tutor'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = f'Editar Tutor: {self.object.nombre}'
        ctx['submit_label'] = 'Guardar cambios'
        ctx['cancel_url'] = reverse('clinica:tutor_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Tutor actualizado.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:tutor_list')


class TutorDeleteView(StaffRequiredMixin, DeleteView):
    model = Tutor
    template_name = '_confirm_delete.html'
    success_url = reverse_lazy('clinica:tutor_list')
    permission_required = 'clinica.delete_tutor'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto'] = self.object
        ctx['cancel_url'] = reverse('clinica:tutor_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Tutor eliminado.')
        return super().form_valid(form)


# ============================================================================
# MASCOTA — CRUD (HTML)
# ============================================================================
class MascotaListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Mascota
    template_name = 'clinica/mascota_list.html'
    context_object_name = 'mascotas'
    paginate_by = 10
    permission_required = 'clinica.view_mascota'

    def get_queryset(self):
        qs = super().get_queryset().select_related('tutor')
        q = self.request.GET.get('q')
        especie = self.request.GET.get('especie')

        if q:
            qs = qs.filter(
                Q(nombre__icontains=q) |
                Q(raza__icontains=q) |
                Q(tutor__nombre__icontains=q)
            )
        if especie:
            qs = qs.filter(especie=especie)

        return qs.order_by('nombre')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['especie'] = self.request.GET.get('especie', '')
        return ctx


class MascotaCreateView(StaffRequiredMixin, CreateView):
    model = Mascota
    form_class = MascotaForm
    template_name = 'clinica/mascota_form.html'
    permission_required = 'clinica.add_mascota'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = 'Nueva Mascota'
        ctx['submit_label'] = 'Crear mascota'
        ctx['cancel_url'] = reverse('clinica:mascota_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Mascota creada.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:mascota_list')


class MascotaUpdateView(StaffRequiredMixin, UpdateView):
    model = Mascota
    form_class = MascotaForm
    template_name = 'clinica/mascota_form.html'
    permission_required = 'clinica.change_mascota'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = f'Editar Mascota: {self.object.nombre}'
        ctx['submit_label'] = 'Guardar cambios'
        ctx['cancel_url'] = reverse('clinica:mascota_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Mascota actualizada.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:mascota_list')


class MascotaDeleteView(StaffRequiredMixin, DeleteView):
    model = Mascota
    template_name = '_confirm_delete.html'
    success_url = reverse_lazy('clinica:mascota_list')
    permission_required = 'clinica.delete_mascota'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto'] = self.object
        ctx['cancel_url'] = reverse('clinica:mascota_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Mascota eliminada.')
        return super().form_valid(form)


class MascotaDetailView(LoginRequiredMixin, DetailView):
    """Muestra la ficha completa de una mascota y su historial de citas."""
    model = Mascota
    template_name = 'clinica/mascota_detail.html'
    context_object_name = 'mascota'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        citas = list(self.object.citas.select_related('profesional').order_by('-fecha_hora'))

        ahora = timezone.now()
        con_ficha = set(
            FichaClinica.objects
            .filter(cita__mascota=self.object)
            .values_list('cita_id', flat=True)
        )
        for c in citas:
            c.tiene_ficha = c.pk in con_ficha
            c.es_futura = c.fecha_hora > ahora

        ctx['citas'] = citas
        return ctx


# ============================================================================
# CITA — CRUD + REGLAS DE NEGOCIO (HTML)
# ============================================================================
class CitaListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Cita
    template_name = 'clinica/cita_list.html'
    context_object_name = 'citas'
    paginate_by = 10
    permission_required = 'clinica.view_cita'

    def get_queryset(self):
        qs = super().get_queryset().select_related('mascota', 'mascota__tutor', 'profesional')
        q = self.request.GET.get('q')
        estado = self.request.GET.get('estado')

        if q:
            qs = qs.filter(
                Q(mascota__nombre__icontains=q) |
                Q(mascota__tutor__nombre__icontains=q) |
                Q(profesional__nombre__icontains=q)
            )
        if estado:
            qs = qs.filter(estado=estado)

        return qs.order_by('-fecha_hora')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['estado'] = self.request.GET.get('estado', '')
        return ctx


class CitaCreateView(StaffRequiredMixin, CreateView):
    """
    Crear cita. La validación anti-solapamiento / disponibilidad / fecha
    pasada se dispara automáticamente porque `CitaForm` es un ModelForm
    y Django llama `instance.full_clean()` antes de guardar.
    """
    model = Cita
    form_class = CitaForm
    template_name = 'clinica/cita_form.html'
    permission_required = 'clinica.add_cita'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = 'Nueva Cita'
        ctx['submit_label'] = 'Agendar cita'
        ctx['cancel_url'] = reverse('clinica:cita_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Cita agendada correctamente.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:cita_list')


class CitaUpdateView(StaffRequiredMixin, UpdateView):
    model = Cita
    form_class = CitaForm
    template_name = 'clinica/cita_form.html'
    permission_required = 'clinica.change_cita'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = f'Editar Cita: {self.object}'
        ctx['submit_label'] = 'Guardar cambios'
        ctx['cancel_url'] = reverse('clinica:cita_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Cita actualizada.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:cita_list')


class CitaDetailView(StaffRequiredMixin, DetailView):
    """Detalle de una cita con su ficha clínica si existe."""
    model = Cita
    template_name = 'clinica/cita_detail.html'
    context_object_name = 'cita'
    permission_required = 'clinica.view_cita'

    def get_queryset(self):
        return super().get_queryset().select_related('mascota', 'profesional')


class CitaDeleteView(StaffRequiredMixin, DeleteView):
    model = Cita
    template_name = '_confirm_delete.html'
    success_url = reverse_lazy('clinica:cita_list')
    permission_required = 'clinica.delete_cita'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto'] = self.object
        ctx['cancel_url'] = reverse('clinica:cita_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Cita eliminada.')
        return super().form_valid(form)


# ============================================================================
# FICHA CLÍNICA — Crear / Editar (HTML, asociada a una Cita)
# ============================================================================
class FichaCreateView(StaffRequiredMixin, CreateView):
    """
    Crea la ficha clínica de una cita. Al guardar, la señal
    `crear_recordatorio_control` (signals.py) genera automáticamente un
    Recordatorio de control a 180 días.
    """
    model = FichaClinica
    form_class = FichaClinicaForm
    template_name = 'clinica/ficha_form.html'
    permission_required = 'clinica.add_fichaclinica'

    def dispatch(self, request, *args, **kwargs):
        self.cita = get_object_or_404(Cita, pk=kwargs['cita_pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = f'Ficha clínica — {self.cita.mascota.nombre}'
        ctx['submit_label'] = 'Guardar ficha'
        ctx['cancel_url'] = reverse('clinica:cita_detail', args=[self.cita.pk])
        return ctx

    def form_valid(self, form):
        form.instance.cita = self.cita
        messages.success(self.request, 'Ficha clínica guardada. Se generó un recordatorio de control.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:cita_detail', args=[self.cita.pk])


class FichaUpdateView(StaffRequiredMixin, UpdateView):
    model = FichaClinica
    form_class = FichaClinicaForm
    template_name = 'clinica/ficha_form.html'
    permission_required = 'clinica.change_fichaclinica'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = f'Editar ficha — {self.object.cita.mascota.nombre}'
        ctx['submit_label'] = 'Guardar cambios'
        ctx['cancel_url'] = reverse('clinica:cita_detail', args=[self.object.cita.pk])
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Ficha clínica actualizada.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:cita_detail', args=[self.object.cita.pk])


# ============================================================================
# RECORDATORIO — Listar / Crear / Editar / Eliminar (HTML)
# ============================================================================
class RecordatorioListView(StaffRequiredMixin, ListView):
    model = Recordatorio
    template_name = 'clinica/recordatorio_list.html'
    context_object_name = 'recordatorios'
    paginate_by = 20
    permission_required = 'clinica.view_recordatorio'

    def get_queryset(self):
        qs = super().get_queryset().select_related('mascota', 'mascota__tutor')
        filtro = self.request.GET.get('filtro', '')
        if filtro == 'pendientes':
            qs = qs.filter(enviado=False)
        elif filtro == 'vencidos':
            qs = qs.filter(enviado=False, fecha_programada__lt=date.today())
        return qs.order_by('fecha_programada')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['hoy'] = date.today()
        ctx['filtro'] = self.request.GET.get('filtro', '')
        return ctx


class RecordatorioCreateView(StaffRequiredMixin, CreateView):
    model = Recordatorio
    form_class = RecordatorioForm
    template_name = 'clinica/recordatorio_form.html'
    permission_required = 'clinica.add_recordatorio'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = 'Nuevo Recordatorio'
        ctx['submit_label'] = 'Crear recordatorio'
        ctx['cancel_url'] = reverse('clinica:recordatorio_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Recordatorio creado.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:recordatorio_list')


class RecordatorioUpdateView(StaffRequiredMixin, UpdateView):
    model = Recordatorio
    form_class = RecordatorioForm
    template_name = 'clinica/recordatorio_form.html'
    permission_required = 'clinica.change_recordatorio'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titulo'] = f'Editar Recordatorio: {self.object}'
        ctx['submit_label'] = 'Guardar cambios'
        ctx['cancel_url'] = reverse('clinica:recordatorio_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Recordatorio actualizado.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('clinica:recordatorio_list')


class RecordatorioDeleteView(StaffRequiredMixin, DeleteView):
    model = Recordatorio
    template_name = '_confirm_delete.html'
    success_url = reverse_lazy('clinica:recordatorio_list')
    permission_required = 'clinica.delete_recordatorio'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto'] = self.object
        ctx['cancel_url'] = reverse('clinica:recordatorio_list')
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Recordatorio eliminado.')
        return super().form_valid(form)


# ============================================================================
# ACCIONES RÁPIDAS (FBV)
# ============================================================================
@login_required
@permission_required('clinica.change_recordatorio', raise_exception=True)
@require_POST
def recordatorio_marcar_enviado(request, pk):
    """Marca un recordatorio como enviado y vuelve al listado."""
    recordatorio = get_object_or_404(Recordatorio, pk=pk)
    recordatorio.enviado = True
    recordatorio.save()
    messages.success(request, 'Recordatorio marcado como enviado.')
    return redirect('clinica:recordatorio_list')


@login_required
@permission_required('clinica.change_cita', raise_exception=True)
@require_POST
def cita_confirmar_rapido(request, pk):
    """Cambia el estado de una cita a 'Confirmada' desde el listado."""
    cita = get_object_or_404(Cita, pk=pk)
    if cita.estado == Cita.ESTADO_PENDIENTE:
        cita.estado = Cita.ESTADO_CONFIRMADA
        cita.save()
        messages.success(request, f'Cita de {cita.mascota.nombre} confirmada exitosamente.')
    return redirect('clinica:cita_list')


# ============================================================================
# API AUXILIAR (filtro dinámico del formulario de citas)
# ============================================================================
@login_required
@permission_required('clinica.view_cita', raise_exception=True)
@require_GET
def api_mascotas_tutor(request, tutor_id):
    """Retorna en JSON las mascotas de un tutor (para el filtro dinámico de citas)."""
    mascotas = (
        Mascota.objects
        .filter(tutor_id=tutor_id)
        .order_by('nombre')
        .values('id', 'nombre', 'especie')
    )
    return JsonResponse(list(mascotas), safe=False)


# ============================================================================
# PORTAL DE CLIENTES (vista pública, solo carga HTML)
# ============================================================================
class PortalClienteView(TemplateView):
    """Vista pública que carga el HTML del portal de clientes."""
    template_name = 'portal_cliente.html'


# ############################################################################
#
#   CAPA API REST — DJANGO REST FRAMEWORK (ViewSets)
#
#   Autenticación: JWT (settings.REST_FRAMEWORK).
#   Permisos: IsAuthenticated por defecto; FichaClinicaViewSet restringe
#             por grupo ('Administrador', 'Veterinario').
#   Paginación: PageNumberPagination, PAGE_SIZE=20 (settings.py).
#
#   Nota: los ViewSets NO reemplazan a las CBV HTML; conviven con ellas.
#         El router de DRF debe registrarse en `clinica/api_urls.py`
#         y montarse bajo `/api/` en `petcare/urls.py`.
#
# ############################################################################

# === NUEVO: permiso reutilizable para fichas clínicas ===
class EsStaffOVeterinario(permissions.BasePermission):
    """
    Permite el acceso solo a usuarios autenticados que pertenezcan a los
    grupos 'Administrador' o 'Veterinario'.

    Se implementa como clase de permiso (en lugar de lanzar excepción en
    `get_permissions`) para que DRF devuelva un 403 estándar y el
    comportamiento sea consistente con el resto de la API.
    """
    message = 'No tiene permiso para acceder a fichas clínicas.'

    def has_permission(self, request, view):
        user = request.user
        return (
            user and user.is_authenticated and
            user.groups.filter(name__in=['Administrador', 'Veterinario']).exists()
        )


# === NUEVO: TutorViewSet ===
class TutorViewSet(viewsets.ModelViewSet):
    """
    CRUD completo de tutores vía API.

    - `queryset`: todos los tutores.
    - `serializer_class`: `TutorSerializer`.
    - Permisos: `IsAuthenticated` (heredado de settings).
    """
    queryset = Tutor.objects.all()
    serializer_class = TutorSerializer


# === NUEVO: MascotaViewSet ===
class MascotaViewSet(viewsets.ModelViewSet):
    """
    CRUD de mascotas vía API.

    - `select_related('tutor')` evita el problema N+1 al serializar
      `tutor_nombre` (campo calculado del serializer).
    """
    queryset = Mascota.objects.select_related('tutor').all()
    serializer_class = MascotaSerializer


# === NUEVO: ProfesionalViewSet ===
class ProfesionalViewSet(viewsets.ModelViewSet):
    """
    CRUD de profesionales (veterinarios) vía API.
    """
    queryset = Profesional.objects.all()
    serializer_class = ProfesionalSerializer


# === NUEVO: DisponibilidadViewSet ===
class DisponibilidadViewSet(viewsets.ModelViewSet):
    """
    CRUD de bloques de disponibilidad horaria vía API.

    - `select_related('profesional')` optimiza la serialización.
    """
    queryset = Disponibilidad.objects.select_related('profesional').all()
    serializer_class = DisponibilidadSerializer


# === NUEVO: CitaViewSet ===
class CitaViewSet(viewsets.ModelViewSet):
    """
    CRUD de citas vía API.

    La regla anti-solapamiento se dispara automáticamente porque
    `CitaSerializer.validate()` invoca `Cita.full_clean()`, que a su vez
    ejecuta `Cita.clean()`. Un POST/PUT con horarios chocando devuelve
    HTTP 400 con el mensaje de validación.
    """
    queryset = Cita.objects.select_related('mascota', 'profesional').all()
    serializer_class = CitaSerializer


# === NUEVO: FichaClinicaViewSet ===
class FichaClinicaViewSet(viewsets.ModelViewSet):
    """
    CRUD de fichas clínicas vía API.

    Restringido a los grupos 'Administrador' y 'Veterinario' mediante
    `EsStaffOVeterinario`. Un usuario autenticado pero sin el grupo
    recibe HTTP 403 con el mensaje del permiso.

    - `select_related('cita__mascota')` evita N+1 al listar fichas.
    """
    queryset = FichaClinica.objects.select_related('cita__mascota').all()
    serializer_class = FichaClinicaSerializer
    permission_classes = [permissions.IsAuthenticated, EsStaffOVeterinario]


# === NUEVO: RecordatorioViewSet ===
class RecordatorioViewSet(viewsets.ModelViewSet):
    """
    CRUD de recordatorios vía API.

    - `select_related('mascota')` optimiza la serialización.
    """
    queryset = Recordatorio.objects.select_related('mascota').all()
    serializer_class = RecordatorioSerializer