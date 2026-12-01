import re
import uuid

from playwright.sync_api import Page, expect


def abrir_calculadora(page: Page, calculadora_url: str) -> None:
    page.goto(calculadora_url)
    expect(page.locator("#estado")).to_contain_text("API conectada")


def crear_matriz(page: Page, nombre: str, datos: list[list[float]]) -> int:
    """Crea una matriz desde el editor y devuelve el id que le asignó la API."""
    page.get_by_role("button", name="Nueva", exact=True).click()

    # El editor arranca en 2x2: ajustar filas y columnas con los botones − / +
    for dim, objetivo in (("filas", len(datos)), ("cols", len(datos[0]))):
        paso = 1 if objetivo > 2 else -1
        for _ in range(abs(objetivo - 2)):
            page.locator(f'[data-dim="{dim}"][data-paso="{paso}"]').click()

    page.get_by_role("textbox", name="Nombre").fill(nombre)
    for i, fila in enumerate(datos, start=1):
        for j, valor in enumerate(fila, start=1):
            page.get_by_role("spinbutton", name=f"fila {i}, columna {j}").fill(str(valor))
    page.get_by_role("button", name="Guardar nueva").click()

    # Al guardar, el editor pasa a "editando #<id>" con la matriz recién creada
    modo = page.locator("#modoEditor")
    expect(modo).to_have_text(re.compile(r"editando #\d+"))
    return int(modo.inner_text().split("#")[1])


def test_guardar_matriz(page: Page, calculadora_url: str):
    # Arrange
    abrir_calculadora(page, calculadora_url)

    # Act
    id_a = crear_matriz(page, "A", [[1, 2], [3, 4]])

    # Assert: aparece en la lista de matrices guardadas
    tarjeta = page.locator(f'#lista .card[data-id="{id_a}"]')
    expect(tarjeta).to_contain_text("A")
    expect(tarjeta.locator(".dim")).to_have_text("2×2")


def test_sumar_matrices(page: Page, calculadora_url: str):
    # Arrange
    abrir_calculadora(page, calculadora_url)
    id_a = crear_matriz(page, "A", [[1, 2], [3, 4]])
    id_b = crear_matriz(page, "B", [[4, 3], [2, 1]])

    # Act
    page.get_by_label("Matriz A").select_option(str(id_a))
    page.get_by_label("Matriz B").select_option(str(id_b))
    page.get_by_role("button", name="A + B").click()

    # Assert
    expect(page.locator("#tagResultado")).to_have_text(f"#{id_a} + #{id_b}")
    expect(page.locator("#resultado .celda")).to_have_text(["5", "5", "5", "5"])


def test_sumar_dimensiones_distintas_es_rechazado(page: Page, calculadora_url: str):
    # Arrange
    abrir_calculadora(page, calculadora_url)
    id_a = crear_matriz(page, "A", [[1, 2], [3, 4]])
    id_d = crear_matriz(page, "D", [[4, 3], [2, 1], [1, 2]])

    # Act
    page.get_by_label("Matriz A").select_option(str(id_a))
    page.get_by_label("Matriz B").select_option(str(id_d))
    page.get_by_role("button", name="A + B").click()

    # Assert
    toasts = page.locator("#toasts")
    expect(toasts).to_contain_text("Operación rechazada")
    expect(toasts).to_contain_text("las matrices deben tener la misma dimensión")
    expect(page.locator("#resultado")).to_contain_text("La última operación falló")


def test_determinante(page: Page, calculadora_url: str):
    # Arrange
    abrir_calculadora(page, calculadora_url)
    id_a = crear_matriz(page, "A", [[1, 2], [3, 4]])

    # Act
    page.get_by_label("Matriz A").select_option(str(id_a))
    page.get_by_role("button", name="det(A)").click()

    # Assert: det([[1, 2], [3, 4]]) = 1·4 − 2·3 = −2
    expect(page.locator("#tagResultado")).to_have_text(f"det(#{id_a})")
    expect(page.locator("#resultado .escalar")).to_have_text("-2")


def test_multiplicar_y_transponer(page: Page, calculadora_url: str):
    # Arrange
    abrir_calculadora(page, calculadora_url)
    id_a = crear_matriz(page, "A", [[1, 2], [3, 4]])
    id_b = crear_matriz(page, "B", [[5, 6], [7, 8]])
    page.get_by_label("Matriz A").select_option(str(id_a))
    page.get_by_label("Matriz B").select_option(str(id_b))

    # Act + Assert: [[1, 2], [3, 4]] × [[5, 6], [7, 8]] = [[19, 22], [43, 50]]
    page.get_by_role("button", name="A × B").click()
    expect(page.locator("#resultado .celda")).to_have_text(["19", "22", "43", "50"])

    # Act + Assert: la transpuesta de A intercambia filas por columnas
    page.get_by_role("button", name="Aᵀ").click()
    expect(page.locator("#resultado .celda")).to_have_text(["1", "3", "2", "4"])


def test_regresion_xss_capa_servidor_rechaza_el_nombre(page: Page, calculadora_url: str):
    # Capa 1 de la defensa: el servidor no acepta HTML en el nombre.
    marca = uuid.uuid4().hex[:6]
    abrir_calculadora(page, calculadora_url)
    page.get_by_role("button", name="Nueva", exact=True).click()
    page.get_by_role("textbox", name="Nombre").fill(f'<img src=x id="xss-{marca}">')
    page.get_by_role("button", name="Guardar nueva").click()

    expect(page.locator("#toasts")).to_contain_text("No se pudo crear")
    expect(page.locator("#toasts")).to_contain_text("el nombre solo puede tener")
    expect(page.locator(f"#xss-{marca}")).to_have_count(0)


def test_regresion_xss_capa_frontend_muestra_el_nombre_como_texto(page: Page, calculadora_url: str):
    # Capa 2 de la defensa: aunque el servidor dejara pasar HTML, el frontend no lo interpreta.
    # Simulamos esa respuesta del servidor interceptando GET /matrices con page.route.
    marca = uuid.uuid4().hex[:6]
    nombre = f'<img src=x id="xss-{marca}">'
    falsa = [{"id": 1, "nombre": nombre, "datos": [[1, 0], [0, 1]]}]
    page.route(
        "**/matrices", lambda ruta: ruta.fulfill(json=falsa) if ruta.request.method == "GET" else ruta.fallback()
    )

    abrir_calculadora(page, calculadora_url)

    expect(page.locator('#lista .card[data-id="1"]')).to_contain_text(nombre)  # se ve el texto literal
    expect(page.locator(f"#xss-{marca}")).to_have_count(0)  # y no existe como elemento
