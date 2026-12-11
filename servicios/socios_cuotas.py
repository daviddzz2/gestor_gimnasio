from datetime import date

from excepciones import DatosSocioInvalidos
from modelos.socio import Socio
from persistencia.repositorio_socios_cuotas import RepositorioSociosCuotas


class ServicioSociosCuotas:
    """Aplica las reglas de gestión de socios y cuotas."""

    def __init__(self, repositorio: RepositorioSociosCuotas) -> None:
        self._repositorio = repositorio

    def dar_de_alta(self, numero: str, nombre: str, contacto: str) -> Socio:
        """Valida los datos y devuelve el socio guardado."""
        numero = numero.strip()
        nombre = nombre.strip()
        contacto = contacto.strip()

        if not numero:
            raise DatosSocioInvalidos("Introduce el número de socio.")
        if not nombre:
            raise DatosSocioInvalidos("Introduce el nombre del socio.")
        if not contacto:
            raise DatosSocioInvalidos("Introduce un dato de contacto.")

        socio = Socio(
            numero=numero,
            nombre=nombre,
            contacto=contacto,
            fecha_alta=date.today(),
        )

        return self._repositorio.guardar_socio(socio)

    def listar_socios(self) -> list[Socio]:
        """Devuelve los socios registrados para mostrarlos en la interfaz."""
        return self._repositorio.listar_socios()