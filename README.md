# Portal de Registro de Cátedra

Portal web estático (GitHub Pages) para acelerar el llenado de registros docentes por universidad, sección y modalidad, manteniendo siempre independientes **Teoría** y **Práctica**.

## Universidades y Secciones activas
- **UPE — Medicina (Histología y Embriología)**
  - **1° A**: Teoría (Viernes, 33 clases) y Práctica (Lunes, 34 clases) — [`data/upe_1a.json`](data/upe_1a.json)
  - **1° B**: Teoría (Lunes, 34 clases) y Práctica (Miércoles, Grupo B5, 34 clases) — [`data/upe_1b.json`](data/upe_1b.json)
  - **1° C**: Teoría (Miércoles, 34 clases) y Práctica (Martes, 34 clases) — [`data/upe_1c.json`](data/upe_1c.json)
  - **1° D**: Teoría (Martes, 34 clases) y Práctica (Jueves, 33 clases) — [`data/upe_1d.json`](data/upe_1d.json)
  - **1° E**: Teoría (Jueves, 34 clases) y Práctica (Viernes, 32 clases) — [`data/upe_1e.json`](data/upe_1e.json)
  - **1° F**: Teoría (Viernes, 33 clases) y Práctica (Sábados, Grupo F7, 34 clases) — [`data/upe_1f.json`](data/upe_1f.json)
  - **1° G**: Teoría (Lunes, 35 clases) y Práctica en 4 turnos (Sábados, Lunes, Martes y Jueves) — [`data/upe_1g.json`](data/upe_1g.json)
- **Universidad Privada María Serrana**: módulo preparado para agregar sus cronogramas y formularios o planillas Excel.

## Uso web (GitHub Pages)
1. Abrir el portal publicado en GitHub Pages.
2. Elegir la **Universidad** y la **Sección** (`1° B` o `1° F`).
3. Alternar entre **Teoría** y **Práctica** (el progreso y las ediciones se guardan automáticamente en el navegador).
4. Hacer clic en **Abrir formulario ↗** en cada clase → tildar la casilla de correo en Página 1 → **Siguiente** → revisar y **Enviar**.

## Uso opcional por terminal (Python)
```bash
# Simular 1° B Teoría
python3 scripts/enviar_registro.py --seccion 1b --tipo teoria --clase 1-5

# Generar enlaces prellenados de 1° B Práctica
python3 scripts/enviar_registro.py --seccion 1b --tipo practica --solo-links --clase 1-5
```
