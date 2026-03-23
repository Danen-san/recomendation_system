# Sistema de Recomendación - Arquitectura

## Diagrama General

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React)                         │
│  Dashboard Estudiante | Dashboard Profesor | Dashboard Admin    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                    HTTP/REST API
                             │
┌────────────────────────────┴────────────────────────────────────┐
│                      NGINX (Proxy Inverso)                      │
│              Load Balancing & CORS Handling                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────┴────────────────────────────────────┐
│                    DJANGO REST API (Backend)                    │
├─────────────────────────────────────────────────────────────────┤
│  Autenticación │ Usuarios │ Contenido │ Recomendación │ Análisis │
└────────────────────────────┬────────────────────────────────────┘
                             │
    ┌────────────────┬───────┴────────┬───────────────┐
    │                │                │               │
┌───▼──┐    ┌────────▼────────┐  ┌────▼────┐  ┌────▼──────┐
│  Db  │    │ Cache (Redis)   │  │  Tareas  │  │ Monitoreo │
│(PG)  │    │ - Sessions      │  │ (Celery) │  │(Prometheus)
│      │    │ - Recomendaciones│ │- ML Train│
└──────┘    └─────────────────┘  └─────────┘  └───────────┘
```

## Módulos Principales

### 1. Authentication Module (apps/auth)
**Responsabilidad**: Gestionar autenticación y autorización

```
Request
  │
  ├─→ TokenObtainPairView (JWT)
  ├─→ LoginView (Email/Password)
  ├─→ LogoutView
  ├─→ PasswordReset
  └─→ PasswordResetConfirm
  
Middleware:
  - JWTAuthentication
  - IsAuthenticated (permission)
```

### 2. Users Module (apps/users)
**Responsabilidad**: Gestión de usuarios, roles y perfiles

```
Models:
  - User (AbstractUser)
  - Student (Profile Extension)
  - Professor (Profile Extension)

ViewSets:
  - UserViewSet
  - StudentViewSet  
  - ProfessorViewSet

Endpoints:
  /api/users/users/ (CRUD)
  /api/users/students/ (CRUD)
  /api/users/professors/ (CRUD)
```

### 3. Content Module (apps/content)
**Responsabilidad**: Gestión de recursos educativos

```
Models:
  - Topic (Temas)
  - Concept (Conceptos)
  - Exercise (Ejercicios)
  - Resource (Recursos)
  - Group (Grupos)
  - Enrollment (Matrículas)

ViewSets:
  - TopicViewSet
  - ConceptViewSet
  - ExerciseViewSet
  - ResourceViewSet
  - GroupViewSet
  - EnrollmentViewSet

Storage:
  - Code (LONGTEXT)
  - Test cases (JSON)
  - Metadata
```

### 4. Recommendation Module (apps/recommendation)
**Responsabilidad**: Motor de recomendación y algoritmos ML

```
Services Layer:
  - CollaborativeFilteringService
    └─ get_student_similarity()
    └─ get_recommendations()
  
  - ContentBasedService
    └─ get_student_profile()
    └─ get_recommendations()
  
  - HybridRecommendationService
    └─ get_recommendations()
    └─ save_recommendations()

Models:
  - RecommendationConfig (Parámetros)
  - StudentSimilarity (Cache)
  - ExerciseVector (TF-IDF)

Algorithms:
  - Collaborative Filtering (KNN en usuario-ejercicio matrix)
  - Content-Based (TF-IDF + similitud coseno)
  - Hybrid (Weighted combination)
```

### 5. Analytics Module (apps/analytics)
**Responsabilidad**: Seguimiento, métricas y reportes

```
Models:
  - Interaction (Log de intentos)
  - Recommendation (Log de recomendaciones)
  - PerformanceMetric (Agregadas)
  - Report (Reportes generados)

ViewSets:
  - InteractionViewSet
  - RecommendationViewSet
  - PerformanceMetricViewSet
  - ReportViewSet

Features:
  - Track student progress
  - Generate performance metrics
  - Export reports (PDF/CSV)
```

## Flujo de Recomendación

```
1. Student completes exercise
   │
   └─→ Interaction saved to database
       │
       └─→ Analytics updated
           │
           └─→ Request for new recommendations

2. Get Recommendations
   │
   ├─→ HybridRecommendationService.get_recommendations()
   │   │
   │   ├─→ Check interaction count (Cold Start?)
   │   │
   │   ├─→ CollaborativeFilteringService
   │   │   ├─→ Find similar students
   │   │   ├─→ Get their completed exercises
   │   │   └─→ Score by completion rate & similarity
   │   │
   │   ├─→ ContentBasedService
   │   │   ├─→ Build student profile
   │   │   ├─→ Find weak concepts (<70%)
   │   │   └─→ Score exercises covering weak concepts
   │   │
   │   └─→ Merge results with dynamic weights
   │
   └─→ Save to database
       │
       └─→ Return to frontend

3. Student views recommendations
   │
   └─→ Can accept/reject
       └─→ Tracked for metrics
```

## Arquitectura de Base de Datos

```
USER MANAGEMENT
├── auth_user (Django built-in)
├── users_user (Custom)
├── users_student
└── users_professor

CONTENT
├── content_topic
├── content_concept
├── content_exercise
├── content_exercise_concepts (M2M)
├── content_resource
├── content_resource_exercises (M2M)
├── content_group
└── content_enrollment

ANALYTICS
├── analytics_interaction
├── analytics_recommendation
├── analytics_performancemetric
└── analytics_report

RECOMMENDATION
├── recommendation_recommendationconfig
├── recommendation_studentsimilarity
└── recommendation_exercisevector
```

## Flujo de Autenticación

```
1. Login Request
   │
   ├─→ Validate credentials
   ├─→ Generate JWT tokens
   │   ├─ Access token (1 día)
   │   └─ Refresh token (7 días)
   │
   └─→ Response + Tokens

2. Authenticated Request
   │
   ├─→ Header: Authorization: Bearer <token>
   │
   ├─→ JWTAuthentication middleware
   │   ├─ Decode token
   │   ├─ Verify signature
   │   └─ Extract user info
   │
   └─→ Request proceeds with user context

3. Token Refresh
   │
   ├─→ Send refresh token
   │
   └─→ Get new access token
```

## Integraciones Externas

### PostgreSQL
- ACID compliance para datos críticos
- PostgreSQL+ pgvector para similitud
- Full-text search on exercises

### Redis
```
Cache buckets:
- student:<id>:recommendations (5 min)
- student:<id>:profile (1 hour)
- similarity:student:<id> (1 day)
```

### Celery + RabbitMQ
```
Async tasks:
- train_similarity_models (daily)
- generate_reports (on demand)
- calculate_metrics (hourly)
- email_notifications
```

### Prometheus + Grafana
```
Metrics:
- API response times
- Database query times
- Recommendation generation time
- System resource usage
```

## Security Layers

```
1. Network
   ├─ Nginx reverse proxy
   └─ HTTPS/TLS

2. Authentication
   ├─ JWT tokens
   └─ CORS validation

3. Authorization
   ├─ Role-based permissions
   └─ Object-level permissions

4. Data
   ├─ Password hashing (bcrypt)
   ├─ SQL injection prevention (ORM)
   └─ CSRF protection
```

## Scaling Strategy

```
Horizontal Scaling:
├─ Multiple Django workers (Gunicorn)
├─ Load balancing (Nginx)
├─ Shared Redis (Master-Slave)
├─ Database replication (PostgreSQL streaming)
└─ Message queue (RabbitMQ clustering)

Vertical Scaling:
├─ Increase server resources
├─ Optimize queries (indexes)
├─ Cache frequently accessed data
└─ Async processing for heavy tasks
```

## Deployment Topology

```
                    ┌─────────────────┐
                    │      Users      │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │   Nginx (SSL)   │
                    └────────┬────────┘
                             │
            ┌────────────────┼────────────────┐
            │                │                │
    ┌───────▼────────┐ ┌────▼──────┐ ┌──────▼─────┐
    │ Django App 1   │ │Django App2 │ │Django App 3│
    │ (Gunicorn)     │ │(Gunicorn)  │ │(Gunicorn)  │
    └─────┬──────────┘ └────┬───────┘ └──────┬─────┘
          │                 │                │
          └─────────────────┼────────────────┘
                            │
            ┌───────────────┼───────────────┐
            │               │               │
        ┌───▼───┐     ┌────▼────┐    ┌────▼─────┐
        │ Redis │     │ RabbitMQ│    │PostgreSQL │
        │(Cache)│     │ (Queue) │    │ (Master)  │
        └───────┘     └─────────┘    └──────┬────┘
                                            │
                                       ┌────▼─────┐
                                       │PostgreSQL │
                                       │(Replica)  │
                                       └───────────┘
```
