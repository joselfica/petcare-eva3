# clinica/api_urls.py
from rest_framework.routers import DefaultRouter
from .views import (
    TutorViewSet, MascotaViewSet, ProfesionalViewSet, DisponibilidadViewSet,
    CitaViewSet, FichaClinicaViewSet, RecordatorioViewSet,
)

router = DefaultRouter()
router.register(r'tutores',          TutorViewSet,           basename='tutor')
router.register(r'mascotas',         MascotaViewSet,         basename='mascota')
router.register(r'profesionales',    ProfesionalViewSet,     basename='profesional')
router.register(r'disponibilidades', DisponibilidadViewSet,  basename='disponibilidad')
router.register(r'citas',            CitaViewSet,            basename='cita')
router.register(r'fichas',           FichaClinicaViewSet,    basename='ficha')
router.register(r'recordatorios',    RecordatorioViewSet,    basename='recordatorio')

urlpatterns = router.urls