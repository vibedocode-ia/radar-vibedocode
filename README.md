# Radar VibeDoCode — radar.vibedocode.pro

Site estático do Radar Diário VibeDoCode. Gerado a partir das edições em
`~/workspace/radar-diario/edicoes/AAAA-MM-DD.md`.

## Adicionar edição nova

1. Salvar a edição no padrão das anteriores (`## Mensagem N — título`,
   `### Texto de Threads N`, `## Ficha de verificação` com `### N. ...`)
   e as capas `story-AAAA-MM-DD-N.webp` na mesma pasta.
2. Rodar `python3 build.py` (gera `public/`).
3. Commit + push neste repo; o Coolify redeploya (app `radar-vibedocode`,
   fqdn https://radar.vibedocode.pro, Dockerfile nginx servindo `public/`).

Home = edição mais recente em destaque + grade; página por notícia com
texto completo, versão Threads e fontes; arquivo por edição; busca no cliente.
