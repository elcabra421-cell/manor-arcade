# Guía de instalación en Hostgator
## torrescustommanor.com — Sistema de Licencias Manor Arcade

---

## PASO 1 — Crear base de datos en cPanel

1. Entra a cPanel → **MySQL Databases**
2. En "Create New Database", escribe: `manor`  
   → Se crea como `USUARIO_manor` (donde USUARIO es tu prefijo de cPanel)
3. En "MySQL Users → Add New User":
   - Usuario: `manor`  → se crea como `USUARIO_manor`
   - Contraseña: escoge una segura (guárdala)
4. En "Add User To Database": selecciona ambos, marca **All Privileges** → Go
5. Anota el nombre final de la BD y el usuario (ej: `tcm123_manor`)

---

## PASO 2 — Crear las tablas

1. En cPanel → **phpMyAdmin**
2. Haz clic en tu base de datos (`tcm123_manor`)
3. Clic en la pestaña **SQL**
4. Pega el contenido del archivo `setup.sql` y haz clic en **Go**

---

## PASO 3 — Editar config.php

Abre `manor/api/config.php` y rellena:

```php
define('DB_NAME', 'tcm123_manor');   // nombre real de tu BD
define('DB_USER', 'tcm123_manor');   // nombre real de tu usuario
define('DB_PASS', 'tu_contraseña');  // contraseña que pusiste en el paso 1

define('API_SECRET', 'TCM_MANOR_2025_SECRET_XK9');  // NO cambies esto
                                                     // (debe coincidir con license_manager.py)
```

---

## PASO 4 — Cambiar contraseña del panel admin

En `manor/admin/index.php`, línea 8:
```php
define('ADMIN_PASSWORD', 'Torres2025Admin!'); // CAMBIA ESTO por algo seguro
```

---

## PASO 5 — Subir archivos al servidor

Con el **Administrador de Archivos** de cPanel (o FileZilla):

```
public_html/
└── manor/
    ├── api/
    │   ├── config.php
    │   ├── activate.php
    │   └── validate.php
    └── admin/
        └── index.php
```

Sube la carpeta `manor/` dentro de `public_html/`.

---

## PASO 6 — Verificar que funciona

Abre en el navegador:
- `https://torrescustommanor.com/manor/admin/` → debe pedir contraseña
- Si ves la pantalla de login, ¡todo está bien!

---

## USO DIARIO

### Dar una licencia a un cliente:
1. Ve a `https://torrescustommanor.com/manor/admin/`
2. Escribe el nombre del cliente (opcional) y clic en **Generar clave**
3. Te aparece la clave generada tipo `ABCDE-FGHJ2-KLMNP-QRSTU`
4. Envíasela al cliente

### El cliente activa Manor Arcade:
- Al abrir el exe, ve la pantalla de activación
- Escribe la clave → clic Activar
- La clave queda vinculada a esa PC para siempre

### Si un cliente cambia de PC o reinstala:
1. En el panel admin, clic en **Reset PC** en esa licencia
2. El cliente puede volver a activar en la nueva máquina

### Bloquear a un cliente (piratería, etc.):
1. Clic en **Bloquear** → la próxima vez que abra Manor Arcade, saldrá error

---

## NOTAS TÉCNICAS

- **Modo sin internet**: Si el cliente no tiene internet, Manor Arcade funciona **7 días** sin verificar.  
  Pasado ese tiempo, aparece la pantalla de activación hasta que se conecte.
- **1 PC por licencia**: Cada clave solo funciona en la PC donde se activó.  
  Puedes hacer Reset PC desde el admin para reasignar.
- **El exe no incluye el código fuente**: Compilado con PyInstaller, el cliente no puede ver el Python.
