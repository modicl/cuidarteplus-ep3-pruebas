-- CP-24: "nueva version" de prueba. Solo cambia el esquema, el codigo de la aplicacion no se modifica.
-- Agrega la columna para eliminacion logica de examenes. No inserta, borra ni modifica filas.
-- Se aplica con: psql -v ON_ERROR_STOP=1 --single-transaction -f migracion.sql

ALTER TABLE examen_medico ADD COLUMN eliminado_en TIMESTAMPTZ;

-- REVERSO (documentado; este archivo NO lo ejecuta):
--   ALTER TABLE examen_medico DROP COLUMN eliminado_en;
-- El reverso elimina los valores que se hayan guardado en la columna.
--
-- En CP-24 el "volver atras" no usa esta sentencia: restaura con pg_restore el respaldo tomado justo
-- antes de actualizar y vuelve a las imagenes de la version anterior. Eso descarta tambien cualquier
-- dato escrito despues del respaldo.
