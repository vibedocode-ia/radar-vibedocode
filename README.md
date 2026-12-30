# Radar VibeDoCode — radar.vibedocode.pro

Site estático do Radar Diário VibeDoCode. Gerado a partir das edições em
`~/workspace/radar-diario/edicoes/AAAA-MM-DD.md`.

## Fluxo (decisão do Vanderson em 29/12/2026)

Edição nova entra direto no site, **sem aprovação**. A edição é entregue às
20h da noite anterior organizada por notícia; ele aprova o lote para a
programação dos stories, mas o site não espera esse sim.

1. Salvar a edição em um dos formatos aceitos pelo `build.py`:
   - atual: `## N. título`, `### Mensagem WhatsApp`, `### Threads`,
     `### Capa`, `## Legenda Instagram (principal)`,
     `## Ficha de verificação` com `### N. ...`, `## Autocrítica das capas`;
   - antigo: `## Mensagem N — título`, `### Texto de Threads N` ou
     `## Threads N`, `## Legenda Instagram (principal)`,
     `## Ficha de verificação` com `### N. ...`.
   Capas `story-AAAA-MM-DD-N.webp` (1080x1920) na mesma pasta.
2. Rodar `python3 build.py` (gera `public/`).
3. Publicar: sincronizar `build.py`, `README.md`, `Dockerfile`, `nginx.conf` e `public/`
   para o clone do repo `vibedocode-ia/radar-vibedocode` no VPS
   (`/root/radar-vibedocode`), commit + push; o Coolify redeploya
   (app `radar-vibedocode`, fqdn https://radar.vibedocode.pro,
   Dockerfile nginx servindo `public/`). Se o push não disparar o deploy,
   disparar pelo Coolify e conferir a URL pública.

Home = edição mais recente em destaque + grade; página por notícia com
texto completo, versão Threads, legenda da principal, fontes e botões de
copiar WhatsApp/Threads/legenda e baixar a capa original 1080x1920
(`public/capas/originais/`); arquivo por edição; busca no cliente.

## Pendente: área administrativa + botão postar

O site público é estático e não tem autenticação: botão que posta em
Instagram/Threads a partir dele exigiria backend autenticado com
credenciais Meta, o que não deve ficar exposto em página pública.
Rota recomendada: superfície privada do Muse (espaço) listando
edições/notícias, com edição de texto e botão postar acionando o agente
pelos conectores existentes, respeitando o plano de limite do Threads.
Até lá, os botões de copiar/baixar da página da notícia são o caminho
manual rápido.
