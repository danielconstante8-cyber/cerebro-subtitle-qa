# Cerebro Subtitle QA

[English README](README.md) · Licencia MIT.

Valida archivos de subtítulos SRT o WebVTT en tu computador antes de exportarlos o publicarlos. No instala paquetes, no necesita claves ni Internet y no modifica el archivo. El informe ayuda a detectar problemas técnicos y a identificar puntos que requieren revisar la voz original.

## Uso

Requiere Python 3.10 o posterior. Desde la carpeta descomprimida:

```sh
python3 scripts/subtitle_qa.py "mis subtitulos.srt"
python3 scripts/subtitle_qa.py "subtitulos.vtt" --json
python3 scripts/subtitle_qa.py fixtures/clean.srt fixtures/clean.vtt
python3 scripts/subtitle_qa.py fixtures/review.srt --json
python3 scripts/subtitle_qa.py "mi archivo.srt" --min-ms 500 --max-ms 8000 --max-chars 45 --max-lines 2 --repeat-window-ms 2500
```

En Windows puedes sustituir `python3` por `py -3` si es el comando disponible. La salida del CLI está en inglés y el JSON utiliza códigos estables. Los archivos deben estar codificados en UTF-8 (incluido BOM), con extensión `.srt` o `.vtt`; `--format srt` o `--format vtt` permite indicar otro nombre de archivo. Límite local de seguridad: 20 MiB por archivo.

| Resultado | Significado |
|---|---|
| Error | Marcador inválido, duración no positiva, separador perdido, índice SRT ausente/incorrecto, cabecera VTT incorrecta, problema de entrada o archivo sin cues. |
| Aviso | Solape, orden temporal inusual, cue vacío, duración sugerida fuera de rango, demasiadas líneas, línea larga o posible repetición. |

Los límites sugeridos son 600–7000 ms, 42 caracteres visibles por línea, dos líneas y una ventana de 2000 ms para encontrar texto repetido consecutivo. **No son reglas universales** de YouTube/Netflix ni garantía de legibilidad. Un solape o repetición puede tener sentido; escucha el audio antes de corregirlo. El análisis quita algunas marcas habituales del texto para calcular longitud y repetición; no mide píxeles ni revisa el audio. No comprueba todas las reglas de los estándares ni traduce ni transcribe.

El JSON contiene límites, archivo, cantidades, códigos de diagnóstico y líneas/cues implicados. No incluye el texto completo de los subtítulos; las rutas del archivo sí aparecen. Si guardas o compartes informes, revisa que no expongan nombres de archivos sensibles. Ejemplo de redirección: `python3 scripts/subtitle_qa.py mi.srt --json > informe.json`.

Códigos de salida: 0 sin errores (puede haber avisos), 1 si hay errores, 2 si se solicita `--strict-warnings` y hay avisos sin errores. El parser también usa 2 cuando los argumentos son inválidos.

## Para agentes

El archivo [SKILL.md](SKILL.md) explica cómo usar el validador sin modificar subtítulos ni decidir automáticamente qué repeticiones borrar. Instalación opcional para agentes compatibles: `npx skills add danielconstante8-cyber/cerebro-subtitle-qa --skill cerebro-subtitle-qa`. Lee las instrucciones y comprueba los permisos antes de instalar.

## Editar después de revisar

Puedes ajustar tiempos y textos en una copia usando el [editor de subtítulos SRT y VTT gratuito de Cerebro Híbrido](https://cerebrohibrido.com/utilidades/editor-de-subtitulos-srt-vtt/), y volver a ejecutar QA sobre el nuevo archivo.

## Pruebas

```sh
python3 -m unittest discover -s tests -v
```

Los tres fixtures son inventados para el proyecto: no contienen material de usuarios, películas, canales ajenos ni datos reales. No se utiliza ni requiere ninguna API.

Licencia: [MIT](LICENSE).

## Herramientas de código abierto relacionadas

- [Cerebro Video Preflight](https://github.com/danielconstante8-cyber/cerebro-video-preflight) — Revisa encuadre, códec, audio y decodificación opcional de video local.
- [Cerebro SEO Audit](https://github.com/danielconstante8-cyber/cerebro-seo-audit) — Revisa canonical, hreflang y metadatos de un directorio estático o sitemap autorizado.
- [Cerebro PDF Check](https://github.com/danielconstante8-cyber/cerebro-pdf-check) — Revisa texto extraíble y posibles escaneos de PDF local; no realiza OCR.

Más recursos para creadores: [Cerebro Híbrido](https://cerebrohibrido.com/recursos/creadores/).
