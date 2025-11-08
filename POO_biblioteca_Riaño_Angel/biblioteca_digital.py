import re
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional

# ---------- Clase Libro ----------
class Libro:
    """Clase que representa un libro dentro de la biblioteca digital.
    Contiene validaciones de ISBN, año y categoría, además de métodos para prestar y devolver libros.
    """

    ISBN_REGEX = re.compile(r'^\d{3}-\d-\d{5}-\d{3}-\d$')
    CATEGORIAS = ["Ficción", "Técnico", "Ciencia", "Historia", "Arte"]

    def __init__(self, isbn: str, titulo: str, autor: str, año_publicacion: int, categoria: str, disponible: bool = True):
        self.isbn = isbn
        self.titulo = titulo
        self.autor = autor
        self.año_publicacion = año_publicacion
        self.categoria = categoria
        self._disponible = disponible
        self._fecha_prestamo: Optional[datetime] = None

    # --- Encapsulamiento con validación ---
    @property
    def isbn(self):
        return self._isbn

    @isbn.setter
    def isbn(self, value):
        if not Libro.ISBN_REGEX.match(value):
            raise ValueError(f"ISBN inválido (debe ser XXX-X-XXXXX-XXX-X): {value}")
        self._isbn = value

    @property
    def titulo(self):
        return self._titulo

    @titulo.setter
    def titulo(self, value):
        if not value or len(value.strip()) < 3:
            raise ValueError("El título debe tener al menos 3 caracteres.")
        self._titulo = value.strip()

    @property
    def autor(self):
        return self._autor

    @autor.setter
    def autor(self, value):
        if not value or len(value.strip()) < 3:
            raise ValueError("El nombre del autor es obligatorio.")
        self._autor = value.strip()

    @property
    def año_publicacion(self):
        return self._año_publicacion

    @año_publicacion.setter
    def año_publicacion(self, value):
        if not (1900 <= int(value) <= 2025):
            raise ValueError("Año de publicación fuera de rango (1900–2025).")
        self._año_publicacion = int(value)

    @property
    def categoria(self):
        return self._categoria

    @categoria.setter
    def categoria(self, value):
        if value not in Libro.CATEGORIAS:
            raise ValueError(f"Categoría no permitida. Usa una de: {Libro.CATEGORIAS}")
        self._categoria = value

    @property
    def disponible(self):
        return self._disponible

    @disponible.setter
    def disponible(self, value):
        self._disponible = bool(value)

    # --- Métodos funcionales ---
    def prestar(self):
        if not self._disponible:
            raise RuntimeError("El libro no está disponible para préstamo.")
        self._disponible = False
        self._fecha_prestamo = datetime.now()
        return True

    def devolver(self):
        if self._disponible:
            raise RuntimeError("El libro ya está disponible (no estaba prestado).")
        self._disponible = True
        fecha_prestamo = self._fecha_prestamo or datetime.now()
        dias = (datetime.now() - fecha_prestamo).days
        self._fecha_prestamo = None
        return dias

    def dias_prestado(self):
        if self._fecha_prestamo is None:
            return 0
        return (datetime.now() - self._fecha_prestamo).days

    def to_dict(self):
        return {
            "isbn": self.isbn,
            "titulo": self.titulo,
            "autor": self.autor,
            "año_publicacion": self.año_publicacion,
            "categoria": self.categoria,
            "disponible": self._disponible,
            "fecha_prestamo": self._fecha_prestamo.isoformat() if self._fecha_prestamo else None
        }

    @classmethod
    def from_dict(cls, d):
        libro = cls(d["isbn"], d["titulo"], d["autor"], int(d["año_publicacion"]), d["categoria"], d.get("disponible", True))
        if d.get("fecha_prestamo"):
            libro._fecha_prestamo = datetime.fromisoformat(d["fecha_prestamo"])
        return libro

    def __str__(self):
        estado = "Disponible" if self._disponible else "Prestado"
        return f"{self.titulo} — {self.autor} ({self.año_publicacion}) [{self.isbn}] - {estado}"


# ---------- Clase Usuario ----------
class Usuario:
    """Clase que representa a un usuario del sistema de biblioteca."""

    _next_id = 1000
    EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$')

    def __init__(self, nombre: str, email: str):
        self._id = Usuario._next_id
        Usuario._next_id += 1
        self.nombre = nombre
        self.email = email
        self._fecha_registro = datetime.now()
        self._libros_prestados: List[str] = []

    # --- Encapsulamiento ---
    @property
    def id(self):
        return self._id

    @property
    def nombre(self):
        return self._nombre

    @nombre.setter
    def nombre(self, value):
        if not value or len(value.strip()) < 3:
            raise ValueError("El nombre del usuario debe tener al menos 3 caracteres.")
        self._nombre = value.strip()

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        if not Usuario.EMAIL_REGEX.match(value):
            raise ValueError("Email inválido.")
        self._email = value

    @property
    def fecha_registro(self):
        return self._fecha_registro

    @property
    def libros_prestados(self):
        return self._libros_prestados

    # --- Métodos funcionales ---
    def puede_prestar(self):
        return len(self._libros_prestados) < 3

    def prestar_libro(self, isbn: str):
        if not self.puede_prestar():
            raise RuntimeError("Límite de 3 libros prestados alcanzado.")
        self._libros_prestados.append(isbn)

    def devolver_libro(self, isbn: str):
        if isbn in self._libros_prestados:
            self._libros_prestados.remove(isbn)

    def to_dict(self):
        return {
            "id": self._id,
            "nombre": self._nombre,
            "email": self._email,
            "fecha_registro": self._fecha_registro.isoformat(),
            "libros_prestados": list(self._libros_prestados)
        }

    @classmethod
    def from_dict(cls, d):
        u = cls(d["nombre"], d["email"])
        u._id = d["id"]
        if u._id >= Usuario._next_id:
            Usuario._next_id = u._id + 1
        u._fecha_registro = datetime.fromisoformat(d["fecha_registro"])
        u._libros_prestados = list(d.get("libros_prestados", []))
        return u

    def __str__(self):
        return f"{self._nombre} (ID: {self._id}) - {len(self._libros_prestados)} libros prestados"


# ---------- Clase Prestamo ----------
class Prestamo:
    """Clase que representa un préstamo realizado a un usuario."""
    MULTA_POR_DIA = 500
    PERIODO_DIAS = 14
    ESTADOS = ["Activo", "Devuelto", "Vencido"]

    def __init__(self, usuario_id: int, isbn: str, fecha_inicio: Optional[datetime] = None):
        self.usuario_id = usuario_id
        self.isbn = isbn
        self.fecha_inicio = fecha_inicio or datetime.now()
        self.fecha_devolucion: Optional[datetime] = None
        self.estado = "Activo"

    def marcar_devuelto(self):
        if self.estado != "Activo":
            raise RuntimeError("Sólo préstamos activos pueden marcarse como devueltos.")
        self.fecha_devolucion = datetime.now()
        self.estado = "Devuelto"

    def dias_transcurridos(self):
        end = self.fecha_devolucion or datetime.now()
        return (end - self.fecha_inicio).days

    def calcular_multa(self):
        dias = self.dias_transcurridos()
        retraso = max(0, dias - Prestamo.PERIODO_DIAS)
        return retraso * Prestamo.MULTA_POR_DIA

    def evaluar_estado(self):
        if self.estado == "Devuelto":
            return self.estado
        dias = (datetime.now() - self.fecha_inicio).days
        self.estado = "Vencido" if dias > Prestamo.PERIODO_DIAS else "Activo"
        return self.estado

    def to_dict(self):
        return {
            "usuario_id": self.usuario_id,
            "isbn": self.isbn,
            "fecha_inicio": self.fecha_inicio.isoformat(),
            "fecha_devolucion": self.fecha_devolucion.isoformat() if self.fecha_devolucion else None,
            "estado": self.estado
        }

    @classmethod
    def from_dict(cls, d):
        p = cls(d["usuario_id"], d["isbn"], datetime.fromisoformat(d["fecha_inicio"]))
        if d.get("fecha_devolucion"):
            p.fecha_devolucion = datetime.fromisoformat(d["fecha_devolucion"])
        p.estado = d.get("estado", p.estado)
        return p


# ---------- Clase Biblioteca ----------
class Biblioteca:
    """Clase principal que gestiona los libros, usuarios y préstamos."""

    def __init__(self):
        self.libros: Dict[str, Libro] = {}
        self.usuarios: Dict[int, Usuario] = {}
        self.prestamos: List[Prestamo] = []

    def agregar_libro(self, libro: Libro):
        if libro.isbn in self.libros:
            raise RuntimeError("Ya existe un libro con ese ISBN.")
        self.libros[libro.isbn] = libro

    def registrar_usuario(self, usuario: Usuario):
        if usuario.id in self.usuarios:
            raise RuntimeError("Usuario ya registrado.")
        self.usuarios[usuario.id] = usuario

    def prestar(self, usuario_id: int, isbn: str) -> Prestamo:
        if usuario_id not in self.usuarios:
            raise RuntimeError("Usuario no registrado.")
        if isbn not in self.libros:
            raise RuntimeError("ISBN no encontrado en biblioteca.")
        usuario = self.usuarios[usuario_id]
        libro = self.libros[isbn]
        if not usuario.puede_prestar():
            raise RuntimeError("Usuario alcanzó límite de préstamos.")
        if not libro.disponible:
            raise RuntimeError("Libro no disponible.")
        libro.prestar()
        usuario.prestar_libro(isbn)
        p = Prestamo(usuario_id, isbn)
        self.prestamos.append(p)
        return p

    def devolver(self, usuario_id: int, isbn: str) -> Dict[str, object]:
        usuario = self.usuarios.get(usuario_id)
        libro = self.libros.get(isbn)
        if not usuario or not libro:
            raise RuntimeError("Datos inválidos.")
        prestamo_activo = next((p for p in self.prestamos if p.usuario_id == usuario_id and p.isbn == isbn and p.estado == "Activo"), None)
        if not prestamo_activo:
            raise RuntimeError("No hay préstamo activo para este usuario y libro.")
        prestamo_activo.marcar_devuelto()
        dias_prestado = libro.devolver()
        usuario.devolver_libro(isbn)
        multa = prestamo_activo.calcular_multa()
        return {"dias_prestado": dias_prestado, "multa": multa, "prestamo": prestamo_activo.to_dict()}

    def generar_estadisticas(self) -> Dict[str, object]:
        """Calcula y devuelve estadísticas globales de la biblioteca."""
        total_libros = len(self.libros)
        prestados = sum(1 for l in self.libros.values() if not l.disponible)
        disponibles = total_libros - prestados
        usuarios_activos = len([u for u in self.usuarios.values() if u.libros_prestados])
        multas_pendientes = sum(p.calcular_multa() for p in self.prestamos if p.estado != "Devuelto")

        categoria_count = {}
        for p in self.prestamos:
            libro = self.libros.get(p.isbn)
            if libro:
                categoria_count[libro.categoria] = categoria_count.get(libro.categoria, 0) + 1
        categoria_popular = max(categoria_count.items(), key=lambda x: x[1]) if categoria_count else None

        usuario_count = {}
        for p in self.prestamos:
            usuario_count[p.usuario_id] = usuario_count.get(p.usuario_id, 0) + 1
        usuario_mas_activo = None
        if usuario_count:
            uid, cantidad = max(usuario_count.items(), key=lambda x: x[1])
            nombre = self.usuarios[uid].nombre if uid in self.usuarios else "Desconocido"
            usuario_mas_activo = (nombre, cantidad)

        stats = {
            "Total de libros": total_libros,
            "Libros prestados": prestados,
            "Libros disponibles": disponibles,
            "Usuarios activos": usuarios_activos,
            "Multas pendientes": f"${multas_pendientes:,}",
            "Categoría más popular": f"{categoria_popular[0]} ({categoria_popular[1]} préstamos)" if categoria_popular else "N/A",
            "Usuario más activo": f"{usuario_mas_activo[0]} ({usuario_mas_activo[1]} libros)" if usuario_mas_activo else "N/A"
        }
        return stats

    def exportar_reporte_mensual(self, ruta_salida: str):
        stats = self.generar_estadisticas()
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = [f"REPORTE MENSUAL - Generado: {fecha}", "-" * 40]
        for k, v in stats.items():
            lines.append(f"{k}: {v}")
        lines.append("-" * 40)
        lines.append("Préstamos (todos):")
        for p in self.prestamos:
            lines.append(f"- Usuario {p.usuario_id} | ISBN {p.isbn} | Inicio {p.fecha_inicio.date()} | Estado {p.estado} | Multa actual {p.calcular_multa()}")
        with open(ruta_salida, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return ruta_salida


# ---------------- DEMOSTRACIÓN / SCRIPT ----------------
if __name__ == "__main__":
    b = Biblioteca()

    ejemplos_libros = [
        ("978-1-40283-934-8", "Introducción a Python", "Autor A", 2018, "Técnico"),
        ("978-1-23456-789-7", "Historia Universal", "Autor B", 2005, "Historia"),
        ("978-2-34567-890-4", "Ciencia Moderna", "Autor C", 2015, "Ciencia"),
        ("978-3-45678-901-1", "Arte y Diseño", "Autor D", 1999, "Arte"),
        ("978-4-56789-012-8", "Ficciones del Sur", "Autor E", 2020, "Ficción"),
        ("123-4-56789-012-3", "Técnicas Avanzadas", "Autor F", 2010, "Técnico"),
        ("321-1-11111-111-1", "Teoría de Sistemas", "Autor G", 2012, "Técnico"),
        ("111-2-22222-222-2", "Relatos Breves", "Autor H", 1998, "Ficción"),
        ("222-3-33333-333-3", "Historia del Arte", "Autor I", 2001, "Arte"),
        ("333-4-44444-444-4", "Física Básica", "Autor J", 2009, "Ciencia")
    ]
    for isbn, titulo, autor, año, categoria in ejemplos_libros:
        b.agregar_libro(Libro(isbn, titulo, autor, año, categoria))

    usuarios_demo = [
        ("Juan Pérez", "juan.perez@example.com"),
        ("Ana Gómez", "ana.gomez@example.com"),
        ("Carlos Ruiz", "c.ruiz@example.com"),
        ("María López", "maria.lopez@example.com"),
        ("Luis Martínez", "luis.martinez@example.com")
    ]
    for nombre, email in usuarios_demo:
        b.registrar_usuario(Usuario(nombre, email))

    prestamos_demo = [
        (1000, "978-1-40283-934-8"),
        (1000, "123-4-56789-012-3"),
        (1001, "978-1-23456-789-7"),
        (1002, "978-2-34567-890-4"),
        (1003, "978-3-45678-901-1"),
        (1004, "978-4-56789-012-8"),
        (1001, "321-1-11111-111-1")
    ]
    for uid, isbn in prestamos_demo:
        p = b.prestar(uid, isbn)
        if isbn == "978-1-23456-789-7":
            p.fecha_inicio -= timedelta(days=20)
        if isbn == "978-2-34567-890-4":
            p.fecha_inicio -= timedelta(days=10)

    print("=== ESTADÍSTICAS DE BIBLIOTECA ===")
    stats = b.generar_estadisticas()
    for k, v in stats.items():
        print(f"{k}: {v}")

    ruta_reporte = b.exportar_reporte_mensual("reporte_biblioteca_ejemplo.txt")