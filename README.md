# Multi-Cloud VM Provisioning System

Sistema enterprise de aprovisionamiento de máquinas virtuales multi-cloud implementando **Arquitectura Limpia**, **Principios SOLID** y **Patrones de Diseño**.

## 🏗️ Arquitectura

El sistema implementa **Clean Architecture** con 4 capas claramente separadas:

- **Domain Layer**: Entidades, Value Objects, Domain Services, Events
- **Application Layer**: Use Cases, DTOs, Ports (Interfaces)
- **Infrastructure Layer**: Repositories, Gateways, External Services
- **Interface Layer**: Controllers, Web API, CLI, Facade

## 🎯 Patrones Implementados

### Creacionales
- ✅ **Factory Method**: Creación de adaptadores cloud
- ✅ **Abstract Factory**: Sistema de proveedores
- ✅ **Builder**: Configuración compleja de VMs

### Estructurales
- ✅ **Adapter**: Controllers y Cloud Providers
- ✅ **Facade**: Interfaz simplificada
- ✅ **Decorator**: Logging y caching

### Comportamentales
- ✅ **Strategy**: Validadores por proveedor
- ✅ **Template Method**: Proceso de aprovisionamiento
- ✅ **Observer**: Event handlers
- ✅ **Command**: Operaciones con undo
- ✅ **Chain of Responsibility**: Validaciones en cadena
- ✅ **State**: Estados de VM

### Arquitecturales
- ✅ **Repository**: Persistencia abstracta
- ✅ **Registry**: Gestión de proveedores
- ✅ **Dependency Injection**: Contenedor IoC
- ✅ **Event Sourcing**: Domain events
- ✅ **CQRS**: Separación comando/consulta

## 🔧 Principios SOLID

- **SRP**: Cada clase tiene una responsabilidad única
- **OCP**: Abierto para extensión, cerrado para modificación
- **LSP**: Subtipos sustituibles por sus tipos base
- **ISP**: Interfaces específicas y cohesivas
- **DIP**: Dependencia de abstracciones, no implementaciones

## 🚀 Instalación y Configuración

### Requisitos
- Python 3.9+
- pip
- virtualenv (recomendado)

### Instalación

```bash
# Clonar repositorio
git clone https://github.com/yourcompany/multicloud-vm-system.git
cd multicloud-vm-system

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate     # Windows

# Instalar dependencias
pip install -r requirements.txt
pip install -e .

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tu configuración
```

### Configuración

```bash
# Variables de entorno principales
export ENVIRONMENT=development
export API_PORT=5000
export LOG_LEVEL=INFO
export MAX_COST_LIMIT=1000.0
```

## 🏃‍♂️ Ejecución

### API REST

```bash
# Desarrollo
python -m src.interfaces.web.app

# Producción
gunicorn src.interfaces.web.app:main
```

### CLI

```bash
# Aprovisionar VM
multicloud-cli provision aws --instance-type t2.micro --region us-east-1

# Ver estado
multicloud-cli status vm-12345

# Listar proveedores
multicloud-cli providers list
```

## 📡 API Endpoints

### Aprovisionamiento

```bash
POST /api/v1/vms/provision/{provider}
Content-Type: application/json

{
  "instanceType": "t2.micro",
  "region": "us-east-1",
  "cpuCores": 2,
  "memoryGB": 4,
  "storageGB": 50,
  "requestedBy": "user@company.com",
  "ami": "ami-12345678",
  "vpc": "vpc-12345678"
}
```

### Consulta de Estado

```bash
GET /api/v1/vms/{vm_id}?include_metadata=true&include_cost_details=true
```

### Terminación

```bash
DELETE /api/v1/vms/{vm_id}/terminate
Content-Type: application/json

{
  "requestedBy": "user@company.com",
  "reason": "No longer needed",
  "force": false
}
```

### Health Check

```bash
GET /api/v1/health
GET /api/v1/health/detailed
```

### Proveedores

```bash
GET /api/v1/providers
GET /api/v1/providers/{provider}/info
```

## 🧪 Testing

### Unit Tests

```bash
# Ejecutar todos los tests
pytest

# Con cobertura
pytest --cov=src --cov-report=html

# Tests específicos
pytest tests/unit/domain/
pytest tests/unit/application/
pytest tests/integration/
```

## 🐳 Docker

```bash
# Build y run
docker-compose up -d

# Solo API
docker build -t multicloud-api .
docker run -p 5000:5000 multicloud-api
```

## 📊 Monitoreo

- **Métricas**: http://localhost:9090 (Prometheus)
- **Dashboards**: http://localhost:3000 (Grafana)
- **Health**: http://localhost:5000/api/v1/health

## 🔒 Seguridad

- Autenticación JWT
- Rate limiting
- Validación de input
- Sanitización de logs

## 🌍 Variables de Entorno

Ver `.env.example` para configuración completa.

## 🏗️ Extensibilidad

### Agregar Nuevo Proveedor

```python
# 1. Crear adapter
class NewProviderAdapter(BaseCloudProviderAdapter):
    def _create_vm_instance(self, config):
        # Implementar lógica específica
        pass

# 2. Registrar en factory
factory.register_provider('newprovider', NewProviderAdapter)
```

## 🤝 Contribución

1. Fork del repositorio
2. Crear feature branch
3. Implementar cambios con tests
4. Ejecutar tests y linting
5. Crear Pull Request

## 📚 Documentación

- [Architecture Decisions](docs/architecture/)
- [API Documentation](docs/api/)
- [Deployment Guide](docs/deployment/)

## 📄 Licencia

MIT License

---

## 🎯 Ejemplo de Uso

```python
from infrastructure.config.dependency_injection import DIContainer
from interfaces.facade.multicloud_facade import MultiCloudFacade

# Inicializar
container = DIContainer()
facade = MultiCloudFacade(container)

# Aprovisionar VM
vm_id = facade.provision_simple_vm("aws", "t2.micro")

# Comparar costos
costs = facade.compare_providers(cpu_cores=4, memory_gb=8)
print(f"Costos: {costs}")

# Estadísticas
stats = facade.get_system_statistics()
```

Este sistema demuestra implementación **enterprise-grade** con Arquitectura Limpia, SOLID y 20+ patrones de diseño.