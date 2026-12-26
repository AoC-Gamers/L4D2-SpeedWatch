# Compilación y paquetes

[Índice](../README.md) · [Dependencias](dependencies.md) · [CI y canales](ci.md) · [Sonar local](sonar.md)

El Makefile raíz es la interfaz común local/CI. Los backends versionados viven en
`scripts/{deps,build,package,ci,tools}`; el build no depende de Obsidian ni de un
agente. AMBuild se conserva para C++; SourcePawn usa spcomp 1.12 y `-E`.
La fuente de versión sigue en el producto; no se crea otro archivo VERSION.

## Linux x86

Requisitos: GNU Make, Bash, Python 3.12, git, g++ con multilib y venv. Las descargas
solo ocurren con targets explícitos de dependencias:

```sh
make deps-smx deps-exts-linux
make build-smx build-api-test build-exts-linux
make test-ci test-exts-linux test-native-sanitized
make package-smx package-exts-linux
make release-linux validate-artifact-linux
make check-ci
```

`build-*` no descarga, `package-*` no compila y `release-*` no publica. El agregado
`make release` espera ambos stagings antes del ZIP, también con `-j`. Invocar
`make -j deps build package` sin dependencias de orden no crea un pipeline seguro.

## Windows x86

En un host Windows con GNU Make/Bash, Python y MSVC instalados:

```sh
make deps-smx deps-exts-windows PYTHON=python
make setup-msvc PYTHON=python
make test-exts-windows build-exts-windows PYTHON=python
make package-smx package-exts-windows PYTHON=python
make release-windows validate-artifact-windows PYTHON=python
```

`setup-msvc` exporta el entorno a GitHub Actions; localmente inicializar antes una
terminal MSVC x86. SourcePawn se compila una sola vez en Linux y se comparte el
árbol SMX/log validado entre ambas fases de paquetes. El SDK Linux de SourcePawn
no se ejecuta en Windows. Los tests PE con fixtures no sustituyen MSVC real.

## Rutas y ejecución desde otro directorio

Make ubica el repositorio desde su propio archivo, no desde el cwd ni `.git`:

```sh
make -f "/ruta con espacios/L4D2-SpeedWatch/Makefile" build-smx
make -f "/ruta con espacios/L4D2-SpeedWatch/Makefile" test TEST_OUTPUT=resultados-nuevos
```

Las variables de dependencias, compiladores, build y staging relativas se resuelven
desde el repositorio; admiten rutas absolutas. `TEST_OUTPUT` es la excepción
explícita: relativo al directorio del llamador y debe ser nuevo. `PYTHON` es
configurable. Un checkout de fuentes sin `.git` conserva los hashes; el campo de
commit nativo es null, nunca un SHA inventado o heredado de otro repositorio.

| Árbol | Contenido |
| --- | --- |
| `.deps/smx`, `.deps/exts-linux`, `.deps/exts-windows` | Dependencias externas |
| `.build/smx` | SMX, recursos declarados y procedencia |
| `.build/exts-<so>` | AMBuild, objetos, package, log y compile_commands.json |
| `.build/package-smx`, `.build/package-exts-<so>` | Stagings separados |
| `dist/linux/artifact`, `dist/windows/artifact` | Composición validada por SO |
| `dist/release` | ZIP local |
| `.build/release-receipts/<so>.json` | Procedencia, inventario y hashes del ZIP; fuera del instalador |
| `tests/diagnostics` | Consumidores de prueba SourcePawn, nunca instalables |

El paquete mixto usa una composición única por plataforma. No permitir copias
paralelas destructivas sobre la misma raíz. `clean-linux`/`clean-windows` eliminan
solo sus árboles nativos gestionados y preservan los resultados SMX compartidos.

## Contrato de producto

`scripts/package/package-map.json` es el único mapa, leído por el contrato común
`artifact_contract.py`, builders, staging y tests. No queda una copia en raíz.
El ZIP incluye los binarios, el entrypoint y los módulos SourcePawn de
producción, los includes públicos propios y las traducciones. La sección
`documentation` del mapa declara los archivos de la raíz del ZIP: el
`README.md` de instalación, `LICENSE` y `CHANGELOG.md`. El archivo `LICENSE`
reúne la licencia del proyecto y los [avisos de terceros](licenses.md).
El mapa, el código C++, los SDK, includes externos, harnesses, cachés y
documentación técnica se mantienen en el repositorio. Los logs y archivos
`build-info.json` y `sourcepawn-build-info.json` quedan en las salidas de build/CI.
La procedencia y hashes se guardan en un recibo separado por plataforma, bajo
`.build/release-receipts/`. La validación requiere ese recibo y comprueba también
el hash del ZIP; no se sustituye por metadatos declarados dentro del instalador.

Se rechazan faltantes, extras, symlinks, archivos especiales, traversal, colisiones
por mayúsculas, claves ignoradas y basenames inseguros. Se verifican arquitectura,
exports, hashes de binarios/fuentes y procedencia; no se rescata un binario viejo
tras un fallo. El ZIP final se vuelve a leer y comparar con el árbol validado.
Esto no acredita reproducibilidad byte a byte entre compiladores distintos.

La extensión canónica es `l4d2_speedwatch_core.ext.2.l4d2.so` en Linux y
`l4d2_speedwatch_core.ext.2.l4d2.dll` en Windows. Antes de instalar una publicación
nueva, descargar la extensión y retirar la copia antigua `.ext.so`/`.ext.dll`,
conservando un respaldo privado verificado. El loader resuelve el sufijo del
juego desde el include existente; no cambia la API nativa v2 ni el detector.
No se retiran archivos ni se instala nada por compilar este repositorio.

Los nombres de ZIP y la migración de sus consumidores están en [CI](ci.md).
La aceptación SRCDS, las mecánicas de juego y BanSystem son comprobaciones separadas.

## Caché local de SourceMod en Linux

`make deps-smx` comparte los paquetes por SHA-256 en
`${XDG_CACHE_HOME:-$HOME/.cache}/sourcemod`.
El paquete se verifica contra el SHA-256 fijado por el proyecto. Las instalaciones nuevas conservan su archivo privado y su marcador para verificar el compilador y los includes durante el build.

Para cambiar de ubicación, define `SMX_CACHE_DIR` con una ruta absoluta
externa al proyecto. Usa `make deps-smx SMX_CACHE_DIR=off` para seguir
el flujo anterior. La caché local no participa en CI.
