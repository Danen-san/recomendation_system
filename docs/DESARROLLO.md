# Guía de Desarrollo

## Variables de Entorno

### Backend (.env)

```env
# Django
DEBUG=True
SECRET_KEY=tu-clave-secreta-segura-aqui
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_ENGINE=django.db.backends.postgresql
DB_NAME=recomendation_system
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_URL=redis://localhost:6379/0

# RabbitMQ
RABBITMQ_URL=amqp://guest:guest@localhost:5672//

# JWT
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173

# Recomendaciones
MAX_RECOMMENDATIONS=5
RECOMMENDATION_ALGORITHM=hybrid
```

## Instalación Local

### Backend

```bash
# 1. Crear virtual env
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o
venv\Scripts\activate  # Windows

# 2. Instalar dependencias
pip install -r backend/requirements.txt

# 3. Crear archivo .env
cp backend/.env.example backend/.env

# 4. Ejecutar migraciones
cd backend
python manage.py migrate

# 5. Crear superusuario
python manage.py createsuperuser

# 6. Cargar datos de prueba (opcional)
python manage.py loaddata fixtures/initial_data.json

# 7. Iniciar servidor
python manage.py runserver
```

### Frontend

```bash
# [Próximamente]
```

## Ejecutar Pruebas

```bash
# Todas las pruebas
python manage.py test

# Aplicación específica
python manage.py test apps.users

# Con cobertura
pip install pytest pytest-cov pytest-django
pytest --cov=apps --cov-report=html
```

## Estructura de Carpetas Backend

```
backend/
├── config/              # Configuración global
│   ├── settings.py      # Ajustes Django
│   ├── urls.py          # URLs raíz
│   ├── wsgi.py          # WSGI
│   └── asgi.py          # ASGI
├── apps/
│   ├── users/           # Gestión de usuarios
│   │   ├── models.py    # User, Student, Professor
│   │   ├── views.py     # ViewSets
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── tests.py
│   ├── auth/            # Autenticación
│   ├── content/         # Ejercicios, temas, recursos
│   ├── recommendation/  # Motor de recomendación
│   └── analytics/       # Interacciones, métricas
├── templates/           # HTML templates
├── static/              # CSS, JS, imágenes
├── media/               # Archivos subidos
├── logs/                # Archivos de log
├── manage.py
├── requirements.txt
├── .env.example
└── README.md
```

## Comandos Útiles Django

```bash
# Migraciones
python manage.py makemigrations      # Crear migraciones
python manage.py migrate             # Aplicar migraciones
python manage.py migrate --fake-initial  # Primera vez

# Shell interactivo
python manage.py shell

# Superusuario
python manage.py createsuperuser
python manage.py changepassword username

# Cargar/Descargar datos
python manage.py loaddata fixture.json
python manage.py dumpdata > backup.json

# Limpieza
python manage.py clean
python manage.py flush

# Estadísticas
python manage.py showmigrations
python manage.py sqlmigrate app migration_name
```

## Desarrollo con Docker

```bash
# Build
docker-compose build

# Iniciar servicios
docker-compose up -d

# Ver logs
docker-compose logs -f backend

# Ejecutar comando
docker-compose exec backend python manage.py migrate

# Parar servicios
docker-compose down

# Limpiar todo (cuidado!)
docker-compose down -v
```

## Arquitectura de la Aplicación

### Capas

1. **Presentation Layer** (Frontend)
   - React components
   - Formularios y validación

2. **API Layer** (DRF)
   - Serializers
   - ViewSets
   - Autenticación JWT

3. **Business Logic Layer**
   - Services (recomendación, analítica)
   - Algoritmos ML

4. **Data Access Layer**
   - ORM Django
   - QuerySets

5. **Database Layer**
   - PostgreSQL
   - Redis caché

### Flujo de Solicitud

```
Frontend → API REST → Views → Services → Models → Database
          ↓
        Serializers (validación/transformación)
          ↓
       Response JSON
```

## Convenciones de Código

### Python (PEP 8)
- Máximo 88 caracteres por línea
- 4 espacios de indentación
- Usar type hints donde sea posible
- Documentar funciones públicas

```python
def calculate_recommendation(
    student: Student,
    algorithm: str = 'hybrid'
) -> List[Dict[str, Any]]:
    """
    Calculate recommendations for a student.
    
    Args:
        student: The student object
        algorithm: Algorithm to use ('collaborative', 'content_based', 'hybrid')
    
    Returns:
        List of recommendation dictionaries with exercise and score
    """
    pass
```

### Nombres
- Modelos: `PascalCase` (Exercise, Interaction)
- Funciones: `snake_case` (get_recommendations)
- Constantes: `UPPER_SNAKE_CASE`
- Variables privadas: `_leading_underscore`

### Estructura URL
```
/api/[app]/[resource]/[?params]
/api/users/students/
/api/content/exercises/?difficulty=medium
/api/recommendations/get_for_student/
```

## Debugging

### Logging
```python
import logging
logger = logging.getLogger(__name__)

logger.debug("Debug info")
logger.info("Información")
logger.warning("Advertencia")
logger.error("Error")
logger.exception("Exception con traceback")
```

### Django Shell
```python
python manage.py shell

from apps.users.models import Student
from apps.recommendation.services import HybridRecommendationService

student = Student.objects.first()
service = HybridRecommendationService()
recs = service.get_recommendations(student)
```

### Punto de quiebre
```python
import pdb; pdb.set_trace()  # Se detiene aquí
```

## Integración con Git

```bash
# Crear rama
git checkout -b feature/nueva-feature

# Cambios y commit
git add .
git commit -m "feat: descripción clara de cambios"

# Push
git push origin feature/nueva-feature

# Pull request en GitHub
# Merge cuando esté aprobado

# Borrar rama local
git branch -d feature/nueva-feature
```

## Problemas Comunes

### Error: "ModuleNotFoundError: No module named 'django'"
```bash
# Asegúrate de activar venv y instalar requirements
source venv/bin/activate
pip install -r requirements.txt
```

### Error: "CORS blocked request"
```python
# Añadir origen en settings.py
CORS_ALLOWED_ORIGINS = ['http://localhost:3000', 'http://localhost:5173']
```

### Error: "Database connection refused"
```bash
# Verificar servicio PostgreSQL
# En Docker:
docker-compose ps
docker-compose logs db

# Local:
psql -U postgres
```

### Error: "No such table"
```bash
# Ejecutar migraciones
python manage.py migrate
python manage.py makemigrations
python manage.py migrate
```

## Performance

### Optimizaciones

1. **Database**
   - Usar `select_related()` y `prefetch_related()`
   - Indexar campos frecuentes
   - Usar database views para queries complejas

2. **Cacheo**
   - Redis para sesiones y recomendaciones
   - Cache de view con decorators
   - Cache de ORM

3. **API**
   - Paginación de resultados
   - Sparse fields en serializers
   - Gzip en respuestas

```python
# Ejemplo de optimización
queryset = Exercise.objects.select_related(
    'topic'
).prefetch_related(
    'concepts'
).filter(
    is_published=True
)
```

## Documentación de API

Las APIs están documentadas con Swagger/OpenAPI. Ver en:
- Swagger UI: http://localhost:8000/api/schema/swagger-ui/
- ReDoc: http://localhost:8000/api/schema/redoc/

Para agregar documentación:
```python
class ExerciseViewSet(viewsets.ModelViewSet):
    """
    API endpoint que permite ver y editar ejercicios.
    
    list: Retorna lista de ejercicios
    create: Crea nuevo ejercicio
    retrieve: Obtiene detalles de un ejercicio
    update: Actualiza un ejercicio
    destroy: Elimina un ejercicio
    """
```
