# Gestor de contraseñas seguro

Proyecto final de **Matemática Discreta** (Ingeniería de Software).
Programa de escritorio en Python con interfaz gráfica (Tkinter) que guarda
credenciales cifradas, evalúa la fortaleza de cada contraseña, genera claves
aleatorias y bloquea el acceso tras tres intentos fallidos (el bloqueo
sobrevive al cierre del programa).

> Proyecto educativo: el cifrado y el hash sirven para aplicar los conceptos
> del curso y **no son seguros para proteger contraseñas reales**.
> Un sistema real usaría algoritmos como AES o bcrypt.

## Requisitos

- Python 3.8 o superior
- Tkinter (incluido en Windows y macOS; en Linux: `sudo apt install python3-tk`)
- No necesita librerías externas

## Ejecutar

```bash
python interfaz.py
```

La primera vez pide crear una clave maestra (mínimo 8 caracteres, con
minúscula, mayúscula, número y símbolo). Los datos se guardan en `boveda.json`
(se crea solo y está en `.gitignore`, igual que `boveda.json.bak`). Si lo
borras, el programa vuelve a pedir una clave maestra nueva.

### Ejecutable (opcional)

Para correr sin tener Python instalado (PyInstaller es solo una herramienta de
construcción):

```bash
pip install pyinstaller
pyinstaller --onefile --windowed interfaz.py
```

La bóveda se guarda junto al `.exe`, no en la carpeta temporal del programa.

## Funciones del gestor

- **Clave maestra** con confirmación al crearla y opción de **cambiarla**
  (Archivo → Cambiar clave maestra): se vuelven a cifrar todas las cuentas.
- **Bloqueo persistente**: tras 3 intentos fallidos el estado BLOQUEADO se guarda
  en `boveda.json` y se libera a los 5 minutos (hay cuenta regresiva en pantalla).
- **Sesión protegida**: vuelve al login tras 5 minutos de inactividad y el
  portapapeles se borra 30 s después de copiar una contraseña.
- **Cuentas**: guardar, buscar, editar, eliminar (con confirmación), copiar
  contraseña o usuario y mostrar. Avisa si la contraseña es débil (según la red
  neuronal o las reglas) o si ya se usa en otra cuenta.
- **Contraseña oculta** al escribirla, con casilla «Mostrar».
- **Generador** de contraseñas aleatorias (módulo `secrets`, de 8 a 64
  caracteres) que muestra cuántas claves cumplen las reglas por
  inclusión–exclusión.
- **Alfabeto de 109 caracteres**: incluye ñ, tildes, espacio y más símbolos.
- **Respaldo**: exportar e importar la bóveda (Archivo). El guardado es atómico
  y deja una copia `boveda.json.bak`; si la bóveda se daña, el programa ofrece
  restaurarla.

## Versión web de demostración

La página `index.html` reproduce en JavaScript la lógica de los módulos
(fortaleza, cifrado modular, máquina de estados y perceptrón) para probarla
desde el navegador, sin instalar nada:
https://milxho9806-byte.github.io/CryptoKey/

El programa completo, con bóveda cifrada e interfaz Tkinter, se ejecuta con
`python interfaz.py`.

## Interfaz

Tema oscuro con acento verde azulado (el mismo de la página web). Al iniciar
sesión se ve solo la tabla de cuentas y la búsqueda; el formulario se abre con
**+ Agregar cuenta**. Cada fila permite copiar el usuario o la clave (el doble
clic copia la clave), ver la clave unos segundos, editar y eliminar. Los avisos
salen en una barra inferior que se apaga sola; las ventanas emergentes quedan
para eliminar, clave débil y clave repetida. Enter confirma y Escape cancela.

El interruptor **Detalles técnicos** (apagado por defecto) muestra los datos de
matemática discreta: combinaciones, probabilidad, binario, el texto de
inclusión–exclusión al generar y el estado de la máquina de estados en el login.
Se enciende solo en la presentación.

## Pruebas automáticas

```bash
python -m unittest -v
```

## Temas de Matemática Discreta aplicados

| Archivo | Qué hace | Tema |
| --- | --- | --- |
| `reglas.py` | Valida largo y tipos de caracteres con intersección de conjuntos y AND lógico | Lógica, conjuntos |
| `fortaleza.py` | Combinaciones (n^L), probabilidad de adivinar, tiempo de fuerza bruta | Conteo, probabilidades |
| `generador.py` | Genera claves aleatorias y cuenta las que cumplen las 4 reglas | Conteo (inclusión–exclusión) |
| `login_mef.py` | Estados INICIO, FALLO_1, FALLO_2, BLOQUEADO, ACCESO (con estado guardable) | Máquina de estados |
| `codificacion.py` | Conversión a binario y hash de 32 bits | Codificación, funciones |
| `cifrado.py` | Suma y resta módulo 109 (más RSA demostrativo) | Estructuras algebraicas |
| `red_neuronal.py` | Perceptrón con activación escalón: clave débil o fuerte | Redes neuronales, funciones |
| `gestor.py` | Cuentas, cambio de clave maestra y bloqueo persistente (sin interfaz) | Integración |
| `almacen.py` | Guarda (atómico, con copia .bak) y lee la bóveda en JSON | Apoyo |
| `interfaz.py` | Ventanas Tkinter que integran todos los módulos | Integración |
| `index.html` | Versión web de demostración (GitHub Pages) | Demostración |
| `test_modulos.py` | Pruebas automáticas de cada módulo | Verificación |

## Diagrama de la máquina de estados

```
INICIO --mal--> FALLO_1 --mal--> FALLO_2 --mal--> BLOQUEADO
  |ok              |ok             |ok
  v                v               v
ACCESO           ACCESO          ACCESO
```

## Conteo por inclusión–exclusión

La cantidad de claves de largo L que usan las cuatro clases (minúscula,
mayúscula, dígito y símbolo) es

```
N(L) = Σ (−1)^|S| · (n − Σ tamaños de las clases en S)^L     sobre los subconjuntos S de las 4 clases
```

con n = 108 caracteres generables (109 menos el espacio). Para L = 8 resulta el
42,8 % de las 108^8 claves posibles; para L = 12, el 65,6 %. `test_modulos.py`
comprueba la fórmula contra un conteo por fuerza bruta en un alfabeto reducido.

## Limitaciones

- Vigenère modular y hash de 32 bits son didácticos, no seguros.
- El perceptrón usa 3 características y pocos ejemplos; algunas claves
  intermedias (p. ej. `Perro2024`) pueden salir como fuertes.
- El tiempo de fuerza bruta supone 10^9 intentos por segundo.
- El bloqueo persistente vive en `boveda.json`, que se puede editar a mano:
  disuade, pero no reemplaza a un cifrado fuerte.
- Con el hash de 32 bits sin sal, una clave maestra incorrecta podría coincidir
  por casualidad (colisión) y descifrar basura.
- No hay interfaz para RSA: el código de `cifrado.py` es solo demostrativo.
