# Changelog

🇺🇸 English · 🇧🇷 [Português](#-português)

All notable changes to Subhound. Versions follow [Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-11-26

First release under the name **Subhound** (the program was called *Legendas* while it only searched
OpenSubtitles).

### Added
- **Five providers** in a single search: OpenSubtitles, SubDL, SubSource *(not tested with a live key yet)*,
  Legendas.net and Gestdown.
- **Match marks** on every result: made for this file (hash), same name as the video, or a similarity
  percentage.
- **Progressive search**: providers are queried in parallel and their results appear as each one answers.
- **Provider tabs** with counts; a provider with no results stays in the bar with 0 and explains why.
- **Batch mode**: search for every video and download the best subtitle for each one without a subtitle,
  skipping a provider once its daily quota runs out.
- **Archives**: `.zip` and `.rar` season packs are unpacked and the right episode is picked.
- **Settings** window: providers (with a connection test), search, download and appearance.
- **Dark and light themes**, eight accent colors, posters and titles.
- **Visual identity**: name, logo, icon and a `--atalho` option that creates the Desktop shortcut.

### Changed
- Settings moved to `%APPDATA%\Subhound`; the ones saved under the old name are copied on first run.

---

## 🇧🇷 Português

Todas as mudanças relevantes do Subhound. As versões seguem o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [1.0.0] — 26/11/2026

Primeira versão com o nome **Subhound** (o programa se chamava *Legendas* enquanto só buscava no
OpenSubtitles).

### Adicionado
- **Cinco provedores** numa busca só: OpenSubtitles, SubDL, SubSource *(ainda não testado com uma chave
  real)*, Legendas.net e Gestdown.
- **Marcas de correspondência** em cada resultado: feita para este arquivo (hash), nome igual ao do vídeo ou
  porcentagem de semelhança.
- **Busca progressiva**: os provedores são consultados em paralelo e os resultados aparecem conforme cada um
  responde.
- **Abas por provedor** com contagem; o provedor sem resultados continua na barra com 0 e explica o motivo.
- **Lote**: buscar para todos os vídeos e baixar a melhor legenda de cada um sem legenda, pulando o provedor
  cuja cota diária acabou.
- **Pacotes**: temporadas em `.zip` e `.rar` são extraídas e o episódio certo é escolhido.
- Janela de **configurações**: provedores (com teste de conexão), busca, download e aparência.
- **Temas escuro e claro**, oito cores de destaque, pôsteres e títulos.
- **Identidade visual**: nome, logotipo, ícone e a opção `--atalho`, que cria o atalho na Área de Trabalho.

### Alterado
- As configurações passaram para `%APPDATA%\Subhound`; as salvas com o nome antigo são copiadas na primeira
  abertura.
