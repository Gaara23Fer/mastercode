============================================================
  CodeMaster - Plataforma de Gamificacion educativa
  Instrucciones de instalacion y ejecucion
============================================================

REQUISITOS:
  - Python 3.x
  - MySQL / XAMPP corriendo
  - pip

------------------------------------------------------------
1. CREAR LA BASE DE DATOS
------------------------------------------------------------
   Abre phpMyAdmin o MySQL Workbench y ejecuta el archivo:
   
       setup.sql

   Esto crea la base de datos "mastercode" con las tablas
   usuarios y ranking, y un docente de prueba.

   Credenciales docente de prueba:
     Correo:      docente@codemaster.com
     Contrasena:  admin123

------------------------------------------------------------
2. INSTALAR DEPENDENCIAS
------------------------------------------------------------
   Abre una terminal en la carpeta del proyecto y ejecuta:

       pip install flask pymysql

------------------------------------------------------------
3. CONFIGURAR LA BASE DE DATOS
------------------------------------------------------------
   Si tu MySQL tiene usuario/contrasena diferente, edita
   las primeras lineas de app.py:

       DB_CONFIG = {
           'host':     'localhost',
           'user':     'root',
           'password': '',       <- cambia si tienes contrasena
           'db':       'mastercode',
           ...
       }

------------------------------------------------------------
4. EJECUTAR LA APLICACION
------------------------------------------------------------
   En la terminal, desde la carpeta del proyecto:

       python app.py

   Luego abre en tu navegador:  http://localhost:5000

------------------------------------------------------------
FLUJO DE USO:
  1. Registro de estudiante en /registro
  2. Login en /login
  3. Dashboard con acceso a Niveles y Ranking
  4. Jugar niveles 1, 2 y 3 (3 preguntas cada uno)
  5. Al terminar nivel 3 se guarda el puntaje en BD
  6. Docente entra con credenciales docente y ve /admin

============================================================
