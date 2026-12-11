class NumeroSocioDuplicado(Exception):
    """El número de socio ya está registrado en el gimnasio."""

    def __init__(self, numero: str) -> None:
        super().__init__(f"El número de socio {numero} ya está en uso.")

class DatosSocioInvalidos(ValueError):
    """Faltan datos obligatorios para dar de alta a un socio."""

class DatosCuotaInvalidos(ValueError):
    """El importe o el periodo de la cuota no son válidos."""


class SocioNoEncontrado(Exception):
    """El socio seleccionado no existe."""

    def __init__(self, socio_id: int) -> None:
        super().__init__(f"No se ha encontrado el socio con ID {socio_id}.")