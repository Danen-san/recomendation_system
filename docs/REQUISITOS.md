# Especificación de Requisitos del Sistema

Documento integral con todos los requisitos funcionales y no funcionales del proyecto.

## Requisitos Funcionales

### RF-01: Registro de Usuarios
- Permite registro de nuevos usuarios (estudiantes, profesores, administradores)
- Campos requeridos: nombre, correo institucional, código estudiantil (si aplica)
- Validación de email único en el sistema
- Asignación automática de rol por defecto

### RF-02: Autenticación
- Autenticación mediante email/contraseña
- Integración futura con LDAP/OAuth de UCI
- Generación de tokens JWT
- Refresh token para renovación de sesión

### RF-03: Gestión de Roles
- Tres roles: Estudiante, Profesor, Administrador
- Permisos diferenciados según rol
- Validación en cada solicitud de recursos

### RF-04: Recuperación de Contraseña
- Envío de enlace de recuperación por email
- Token con expiración de 24 horas
- Validación antes de actualizar contraseña

### RF-05 a RF-08: Gestión de Contenidos
- CRUD completo de ejercicios
- Atributos: título, descripción, dificultad, tema, conceptos, solución, tiempo estimado
- Importación/exportación masiva (CSV/JSON)
- Gestión de recursos complementarios

### RF-09 a RF-13: Motor de Recomendación
- Algoritmo híbrido (colaborativo + contenido)
- Pesos dinámicos basados en cantidad de datos (Cold Start)
- Generación de recomendaciones en <2 segundos
- Exclusión de ejercicios completados
- Priorización de conceptos débiles

### RF-14 a RF-17: Interacción Estudiante
- Editor de código con resaltado de sintaxis
- Evaluación automática con test cases
- Registro completo de interacciones
- Dashboard de progreso del estudiante

### RF-18 a RF-21: Paneles de Profesor
- Dashboard con métricas del grupo
- Detalle individual de estudiantes
- Generación de reportes exportables
- Configuración de parámetros de recomendación

### RF-22 a RF-24: Administración
- Gestión de usuarios y roles
- Respaldos automáticos configurables
- Logs de actividad y métricas de sistema

## Requisitos No Funcionales

### Rendimiento
- Tiempo respuesta < 2 segundos (95% casos)
- Throughput: 1000 usuarios concurrentes
- Caché inteligente con Redis

### Disponibilidad
- 99% disponibilidad durante horario académico (8:00-20:00)
- Respaldos automáticos
- Recuperación ante fallos

### Seguridad
- Contraseñas con hash bcrypt
- HTTPS obligatorio
- Token JWT con expiración
- Validación de entrada en todos los endpoints

### Escalabilidad
- Arquitectura horizontal con contenedores Docker
- Load balancing con Nginx
- Base de datos replicable
- Cola asíncrona para tareas pesadas

### Usabilidad
- SUS ≥ 80 en pruebas de usabilidad
- Responsive en dispositivos móviles
- Interfaz intuitiva basada en Material Design

### Compatibilidad
- Chrome, Firefox, Edge (versiones actuales)
- Respuesta en ancho ≥ 320px
- Despliegue en Docker en cualquier servidor Linux

## Restricciones

- Mínimo 200 ejercicios en repositorio inicial
- Acceso sin internet externa en red local UCI
- Tecnologías de código abierto (sin costos de licencia)
