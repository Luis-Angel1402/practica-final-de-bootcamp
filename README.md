# 🌌 THE QUEST

**The Quest** es un videojuego desarrollado en **Python** con **Pygame**
.  
El juego combina agilidad, reflejos y exploración espacial, con guardado automático y tabla de récords usando archivos **JSON**.

---

## 🎯 Objetivo del juego

La Tierra está moribunda.  
Tu misión es pilotar una nave espacial y esquivar los asteroides para llegar a un nuevo planeta habitable.  
Cada nivel presenta una cantidad **aleatoria de obstáculos** y velocidades distintas.  
Al final de cada nivel, la nave **gira y aterriza en un planeta** (la Tierra u otro), completando la misión.

---

## 🧠 Características principales

✅ Cumple con **todas las condiciones del documento** del proyecto:  
- Movimiento de la nave con **flechas ↑ y ↓**.  
- Obstáculos que aparecen desde la derecha con trayectorias aleatorias.  
- **Tres vidas** por partida.  
- Animación de **explosión** al chocar.  
- **Progreso automático** (nivel, vidas, puntuación).  
- **Top 5 récords** con iniciales de 3 letras guardados en `records.json`.  
- **Aterrizaje animado** con giro de 180° y planeta que entra desde la derecha.  
- **Niveles con dificultad aleatoria** (10 a 30 obstáculos).  
- Soporte para **imágenes externas** (`assets/`) o dibujos generados si no existen.  

---

## 🧩 Requisitos

- Python 3.8 o superior  
- Librería: `pygame`

Instálala en tu entorno virtual con:

```bash
pip install pygame


## ⚙️ Instalación y ejecución

Sigue estos pasos para ejecutar el juego correctamente:

---

### 🧩 1. Clonar o descargar el proyecto

Si usas Git:
```bash
git clone https://github.com/tuusuario/the-quest.git
cd the-quest

## Crear y activar el entorno virtual

- Windows (CMD o PowerShell):

python -m venv venv
venv\Scripts\activate

- macOS / Linux:

python3 -m venv venv
source venv/bin/activate

## instalar dependencias

pip install -r requirements.txt

## ejecutar el juego 

python main.py
