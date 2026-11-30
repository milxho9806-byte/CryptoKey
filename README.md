# Gestor de contraseñas seguro

Proyecto final de **Matemática Discreta** (Ingeniería de Software).
Programa de escritorio en Python con interfaz gráfica (Tkinter) que guarda
credenciales cifradas, evalúa la fortaleza de cada contraseña y bloquea el
acceso tras tres intentos fallidos.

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
(se crea solo y está en `.gitignore`). Si lo borras, el programa vuelve a pedir
una clave maestra nueva.

## Versión web de demostración

La página `index.html` reproduce en JavaScript la lógica de los módulos
(fortaleza, cifrado modular, máquina de estados y perceptrón) para probarla
desde el navegador, sin instalar nada:
https://milxho9806-byte.github.io/CryptoKey/

El programa completo, con bóveda cifrada e interfaz Tkinter, se ejecuta con
`python interfaz.py`.

## Pruebas automáticas

```bash
python -m unittest -v
```

## Temas de Matemática Discreta aplicados

| Archivo | Qué hace | Tema |
| --- | --- | --- |
| `reglas.py` | Valida largo y tipos de caracteres con intersección de conjuntos y AND lógico | Lógica, conjuntos |
| `fortaleza.py` | Combinaciones (n^L), probabilidad de adivinar, tiempo de fuerza bruta | Conteo, probabilidades |
| `login_mef.py` | Estados INICIO, FALLO_1, FALLO_2, BLOQUEADO, ACCESO | Máquina de estados |
| `codificacion.py` | Conversión a binario y hash de 32 bits | Codificación, funciones |
| `cifrado.py` | Suma y resta módulo 84 (más RSA demostrativo) | Estructuras algebraicas |
| `red_neuronal.py` | Perceptrón con activación escalón: clave débil o fuerte | Redes neuronales, funciones |
| `almacen.py` | Guarda y lee la bóveda en JSON | Apoyo |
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

## Limitaciones

- Vigenère modular y hash de 32 bits son didácticos, no seguros.
- El perceptrón usa 3 características y pocos ejemplos; algunas claves
  intermedias (p. ej. `Perro2024`) pueden salir como fuertes.
- El tiempo de fuerza bruta supone 10^9 intentos por segundo.
- La contraseña se muestra en claro en el formulario para poder ver el medidor.
