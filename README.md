# Generador de vídeos 1080p

## Cómo generar un vídeo
1. Abre Actions → Crear vídeo 1080p → Run workflow.
2. Escribe el título y el guion en castellano (hasta 1600 caracteres). Separa escenas mediante una línea en blanco.
3. Ejecuta el flujo y espera a que termine. En Artifacts descarga video-1080p.zip: incluye video.mp4 y subtitulos.srt.

## Material visual opcional
Sube imágenes o vídeos propios o autorizados a assets/ con nombres 01.jpg, 02.png, 03.mp4, etc. Cada número corresponde al párrafo del guion. Sin material, se generan láminas de texto. No genera imágenes realistas ni redacta el guion automáticamente. El audio original de los clips se silencia.

## Coste y seguridad
- Repositorio público: evita material y guiones privados; el código, ejecuciones y artefactos pueden ser públicos.
- GitHub Actions en runner Linux estándar, únicamente en repositorio público, sin APIs de pago. 15 minutos por ejecución, 120 segundos de vídeo, 45 MB como máximo, retención de artefactos de un día.
- Descarga los resultados pronto. Comprueba el [presupuesto de Actions](https://github.com/settings/billing/budgets) y establece 0 con bloqueo de gasto si está disponible. [Cuotas de GitHub](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
- Piper TTS (voz es_ES-davefx-medium, castellano). [Ficha de voz](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/davefx/medium/MODEL_CARD).
- MoviePy + FFmpeg, MP4 1920 × 1080 H.264/AAC y subtítulos visibles. Sin música ni marcas de agua.
