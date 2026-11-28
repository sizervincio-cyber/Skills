# Lastro: vídeo conceito (56 s, 16:9)

Vídeo editorial em estilo colagem, com foco em humanização do produto.

- `out/lastro-vox-60s.mp4`: vídeo final (1920x1080, 30 fps)
- `assets/img/`: 8 ilustrações (GPT Image, geradas via Flora)
- `assets/audio/`: narração em PT-BR (ElevenLabs v3, voz George, via Flora)
- `render.py`: animação, letterings, trilha sintetizada e mixagem (Pillow + ffmpeg)

Para refazer: `python3 render.py`. Para conferir um instante: `python3 render.py --still 30`.
Textos, tempos e enquadramentos ficam nas listas `SCENES`, `CAPS` e `CHIPS` do script.
